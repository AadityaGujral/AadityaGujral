"""Compare three fixed-budget file review designs on one fictional audit frame."""
import json
import math
import random
import sqlite3
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SIZES = (7000, 2500, 500)
PROBS = (.035, .10, .28)
DESIGNS = {"proportional": (280, 100, 20), "balanced": (200, 130, 70),
           "high_focus": (80, 120, 200)}


def frame():
    rng = random.Random(42)
    return [[int(rng.random() < p) for _ in range(n)] for n, p in zip(SIZES, PROBS)]


def estimate(pop, sample):
    """sample contains within-tier file indices. Return prevalence and design SE."""
    total = sum(map(len, pop))
    estimate, variance, hits = 0., 0., 0
    for files, ids in zip(pop, sample):
        N, n = len(files), len(ids)
        y = sum(files[i] for i in ids)
        p = y/n
        estimate += N/total*p
        variance += (N/total)**2 * (1-n/N) * p*(1-p)/(n-1)
        hits += y
    return estimate, math.sqrt(variance), hits


def run():
    pop = frame()
    truth = sum(map(sum,pop))/sum(SIZES)
    db = sqlite3.connect(':memory:')
    db.executescript((ROOT/'verify.sql').read_text().split('-- ESTIMATOR')[0])
    db.executemany('insert into files values(?,?,?)',
                   ((h,i,y) for h,g in enumerate(pop) for i,y in enumerate(g)))
    query = (ROOT/'verify.sql').read_text().split('-- ESTIMATOR')[1]
    report = {}
    for name, allocation in DESIGNS.items():
        errs, counts, covered = [], [], 0
        for rep in range(1000):
            # Reuse the same tier/replicate seeds across designs.
            ids = [random.Random(10000+rep*3+h).sample(range(N),n)
                   for h,(N,n) in enumerate(zip(SIZES,allocation))]
            p,se,hits = estimate(pop,ids)
            errs.append(p-truth)
            counts.append(hits)
            covered += abs(p-truth)<=1.96*se
            if rep==0:
                db.execute('delete from reviewed')
                db.executemany('insert into reviewed values(?,?)',
                               ((h,i) for h,g in enumerate(ids) for i in g))
                n,y,weighted,sqlvar = db.execute(query).fetchone()
                if not (n==400 and y==hits and math.isclose(p,weighted)
                        and math.isclose(se**2,sqlvar)):
                    raise ValueError('SQL review-ledger reconciliation failed')
                example = dict(hits=hits,raw_pct=100*hits/n,weighted_pct=round(100*p,3),
                               interval_pct=[round(100*(p+s*1.96*se),3) for s in (-1,1)])
        report[name] = dict(allocation=allocation, example=example,
            mean_hits=round(st.mean(counts),3),raw_mean_pct=round(st.mean(counts)/4,3),
            weighted_bias_pp=round(100*st.mean(errs),3),
            weighted_rmse_pp=round(100*math.sqrt(st.mean(e*e for e in errs)),3),
            interval_coverage_pct=round(covered/10,1))
    result=dict(frame_seed=42, population=10000, exceptions=sum(map(sum,pop)),
                true_rate_pct=round(100*truth,3),replications_per_design=1000,
                sqlite_version=sqlite3.sqlite_version,sql_checks='PASS: counts, hits, weighted rate and variance for first draw of each design',
                designs=report)
    (ROOT/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    run()
