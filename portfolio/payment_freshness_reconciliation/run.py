"""Generate synthetic payment versions and reconcile point-in-time snapshots."""
import hashlib
import json
import random
import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEED = 20261130
CUTS = [24,48,72,96]


def generate():
    rng=random.Random(SEED)
    source=[]; target=[]
    for account in range(1,2001):
        balance=rng.randint(100_000,2_000_000)
        records=[(account,0,0,0,balance)]
        for version,hour in enumerate(sorted(rng.sample(range(1,97),4)),1):
            balance=max(0,balance-rng.randint(1000,25000))
            records.append((account,version,hour,hour+rng.choice([0,0,1,2,8]),balance))
        source.extend(records)
        for cut in CUTS:
            if account%101==0: continue  # missing account configuration
            lag=30 if account%7==0 else 6
            available=[r for r in records if r[3]<=max(0,cut-lag)]
            chosen=max(available,key=lambda r:r[1])
            target.append((cut,account,chosen[1],chosen[4]+(500 if account%53==0 else 0)))
    return source,target


def execute(source,target,cuts=CUTS):
    db=sqlite3.connect(':memory:')
    db.executescript((ROOT/'schema.sql').read_text())
    db.executemany('INSERT INTO accounts VALUES (?)',[(x,) for x in sorted({r[0] for r in source})])
    db.executemany('INSERT INTO cuts VALUES (?)',[(x,) for x in cuts])
    db.executemany('INSERT INTO source_versions VALUES (?,?,?,?,?)',source)
    db.executemany('INSERT INTO target_snapshots VALUES (?,?,?,?)',target)
    db.row_factory=sqlite3.Row
    result=[dict(r) for r in db.execute((ROOT/'reconcile.sql').read_text())]
    assert not list(db.execute('PRAGMA foreign_key_check'))
    return result


def reference(source,target,cuts=CUTS):
    """Independent dictionary scan; no SQL or window ranking."""
    targets={(r[0],r[1]):r for r in target}; result=[]
    for cut in cuts:
        state={}
        for r in source:
            if r[3]<=cut and (r[0] not in state or r[1]>state[r[0]][1]): state[r[0]]=r
        for account,r in sorted(state.items()):
            t=targets.get((cut,account))
            if t is None: status='missing'
            elif t[2]<r[1]: status='stale'
            elif t[2]>r[1]: status='unexpected_version'
            elif t[3]!=r[4]: status='value_mismatch'
            else: status='matched'
            result.append(dict(cut_hour=cut,account_id=account,expected_version=r[1],
                target_version=t[2] if t else None,expected_cents=r[4],
                target_cents=t[3] if t else None,status=status,
                stale_age_hours=cut-r[3] if status=='stale' else None,
                gap_cents=t[3]-r[4] if t else None))
    return result


def run():
    source,target=generate()
    rows=execute(source,target)
    independent=reference(source,target)
    assert rows==independent, 'SQL differs from independent reference'
    assert len(rows)==8000 and len({(r['cut_hour'],r['account_id']) for r in rows})==8000
    summaries=[]
    for cut in CUTS:
        group=[r for r in rows if r['cut_hour']==cut]
        counts=dict(sorted(Counter(r['status'] for r in group).items()))
        assert sum(counts.values())==2000
        summaries.append(dict(cut_hour=cut,accounts=2000,status_counts=counts,
            present_balance_gap_cents=sum(r['gap_cents'] or 0 for r in group),
            missing_expected_cents=sum(r['expected_cents'] for r in group if r['status']=='missing'),
            stale_over_24h=sum(r['status']=='stale' and r['stale_age_hours']>24 for r in group)))
    output=ROOT/'outputs'; output.mkdir(exist_ok=True)
    raw=ROOT/'generated'; raw.mkdir(exist_ok=True)
    (raw/'inputs.json').write_text(json.dumps(dict(source=source,target=target)))
    (raw/'reconciliation.json').write_text(json.dumps(rows))
    report=dict(seed=SEED,source_versions=len(source),target_snapshots=len(target),snapshots=summaries)
    receipt=dict(status='PASS',row_comparisons=len(rows),columns_compared=list(rows[0]),
        checks=['SQL/reference equality','unique account-cut grain','complete expected population',
                'status partition totals','foreign key integrity'],
        input_sha256=hashlib.sha256(json.dumps([source,target]).encode()).hexdigest(),
        python=sys.version.split()[0],sqlite=sqlite3.sqlite_version)
    for name,data in [('summary',report),('validation',receipt)]:
        (output/f'{name}.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__': run()
