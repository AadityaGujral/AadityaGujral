"""Retail pickup experiment. Run with Python 3.10+; no dependencies."""
from pathlib import Path
from collections import deque
from random import Random
from heapq import heappop, heappush
from statistics import mean, stdev
from math import ceil, sqrt
import json
import sys

ROOT = Path(__file__).resolve().parent
DAYS, SEED, TARGET = 200, 2601102, 300
RATES = (12, 16, 20, 30, 34, 23, 18, 14)  # arrivals per hour
PENALTIES = (0, 5, 10, 15, 20, 30, 40)


def demand(day):
    rng = Random(SEED + day)
    jobs = []
    for hour, rate in enumerate(RATES):
        t = 0.0
        while True:
            t += rng.expovariate(rate / 3600)
            if t >= 3600:
                break
            lane = int(rng.random() < (0.75 if 3 <= hour <= 4 else 0.45))
            duration = rng.randint(90, 225) if lane else rng.randint(105, 255)
            jobs.append((hour*3600 + int(t), lane, duration))
    return jobs


def dispatch(jobs, pooled, penalty=0):
    """Return (start second, worker id, completion second) in arrival order."""
    free = [(0, 0), (0, 1)]
    dedicated = [0, 0]
    rows = []
    for arrival, lane, duration in jobs:
        if pooled:
            available, worker = heappop(free)
        else:
            worker, available = lane, dedicated[lane]
        start = max(arrival, available)
        end = start + (duration*(100 + penalty) + 99)//100
        if pooled:
            heappush(free, (end, worker))
        else:
            dedicated[worker] = end
        rows.append((start, worker, end))
    return rows


def replay(jobs, pooled, penalty):
    """Independent event-clock implementation: enqueue arrivals, release idle staff."""
    ends = [0, 0]
    queues = [deque(), deque()]
    rows = [None]*len(jobs)
    i = 0
    while i < len(jobs) or any(queues):
        times = [jobs[i][0]] if i < len(jobs) else []
        if pooled and queues[0]:
            times.append(min(ends))
        if not pooled:
            times.extend(ends[k] for k in range(2) if queues[k])
        now = min(times)
        while i < len(jobs) and jobs[i][0] <= now:
            queues[0 if pooled else jobs[i][1]].append(i)
            i += 1
        for worker in sorted(range(2), key=lambda k:(ends[k], k)):
            queue = queues[0 if pooled else worker]
            if queue and ends[worker] <= now:
                j = queue.popleft()
                end = now + ceil(jobs[j][2]*(100 + penalty)/100)
                ends[worker] = end
                rows[j] = (now, worker, end)
    return rows


def run():
    policies = [('dedicated', False, 0)]+[(f'pool_{p}', True, p) for p in PENALTIES]
    daily = {k:[] for k,_,_ in policies}
    waits = {k:[] for k,_,_ in policies}
    completed = 0
    for day in range(DAYS):
        jobs = demand(day)
        completed += len(jobs)
        for k, pooled, p in policies:
            rows = dispatch(jobs, pooled, p)
            if rows != replay(jobs, pooled, p):
                raise ValueError(f'Dispatch mismatch: day {day}, {k}')
            w = [row[0]-job[0] for row,job in zip(rows,jobs)]
            waits[k].extend(w)
            daily[k].append(100*sum(x<=TARGET for x in w)/len(w))
    base = daily['dedicated']
    results = {}
    for k,_,_ in policies:
        w = sorted(waits[k])
        diffs = [x-y for x,y in zip(daily[k],base)]
        gap = mean(diffs)
        half_width = 1.96*stdev(diffs)/sqrt(DAYS)
        results[k] = dict(daily_mean_sla_pct=round(mean(daily[k]),3),
                          paired_gain_pp=round(gap,3),
                          approx_95_mc_interval_pp=[round(gap-half_width,3),round(gap+half_width,3)],
                          customer_p90_wait_seconds=w[ceil(.9*len(w))-1])
    return dict(seed=SEED, days=DAYS, arrivals=completed, results=results,
                validation=dict(policy_day_replays=DAYS*len(policies),
                                customer_schedules_matched=completed*len(policies),
                                compared=['start', 'worker', 'completion']),
                python=sys.version.split()[0])


if __name__ == '__main__':
    result = run()
    (ROOT/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
