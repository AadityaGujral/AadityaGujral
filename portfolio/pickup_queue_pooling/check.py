"""Verify the published evidence against SQL aggregations of replay schedules."""
import json
import sqlite3
from simulate import ROOT, DAYS, PENALTIES, demand, replay, dispatch


def verify():
    fixture = [(0,0,300),(0,0,700),(300,1,90),(600,0,60)]
    assert dispatch(fixture,False)==[(0,0,300),(300,0,1000),(300,1,390),(1000,0,1060)]
    assert dispatch(fixture,True)==[(0,0,300),(0,1,700),(300,0,390),(600,0,660)]
    evidence=json.loads((ROOT/'results.json').read_text())
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE visits(day INTEGER, wait_s INTEGER CHECK(wait_s>=0))')
    for pooled,p in [(False,0)]+[(True,p) for p in PENALTIES]:
        db.execute('DELETE FROM visits')
        for d in range(DAYS):
            jobs=demand(d)
            rows=replay(jobs,pooled,p)
            db.executemany('INSERT INTO visits VALUES (?,?)',
                           ((d,s-j[0]) for (s,_,_),j in zip(rows,jobs)))
        n, = db.execute('SELECT count(*) FROM visits').fetchone()
        sla, = db.execute('SELECT avg(sla) FROM (SELECT avg(CASE WHEN wait_s>300 THEN 0.0 ELSE 100.0 END) sla FROM visits GROUP BY day)').fetchone()
        tail, = db.execute('SELECT wait_s FROM visits ORDER BY wait_s LIMIT 1 OFFSET ?',((9*n+9)//10-1,)).fetchone()
        r=evidence['results'][f'pool_{p}' if pooled else 'dedicated']
        assert (n,round(sla,3),tail)==(evidence['arrivals'],r['daily_mean_sla_pct'],r['customer_p90_wait_seconds'])
    print('PASS: 2 hand-worked schedules; 8 independent SQL count, SLA and p90 reconciliations.')

if __name__=='__main__':
    verify()
