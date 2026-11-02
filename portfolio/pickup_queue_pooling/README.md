# Two employees, one pickup queue?

**Aditya Gujral · Retail operations research · Python and SQLite**

A fictional store has two pickup lanes: in-store and curbside. Each has a dedicated employee, but the curbside share rises at lunch. Would sharing a line improve the chance a customer starts service within five minutes? How much extra handling time could the store absorb before the change stops helping?

**Decision:** Trial a shared pickup queue if staff can cover both lanes. With unchanged handling times it improved the average daily five-minute service level by **20.86 percentage points**. Even with 30% longer service, pooling beat dedicated staffing in the simulation; at 40% it lost. The experiment brackets a crossover rather than identifying its exact value. For a pilot, log arrivals, service starts and completions separately by lane; check walking time, lane-specific results and peak-hour waits before changing staffing.

| Two-worker policy | Average daily starts within 5 min | Change vs. dedicated | Customer p90 wait |
|---|---:|---:|---:|
| Dedicated lanes | 75.62% | baseline | 13m 42s |
| Shared queue, same service time | 96.49% | +20.86 pp | 2m 51s |
| Shared queue, 10% longer service | 92.31% | +16.68 pp | 4m 17s |
| Shared queue, 30% longer service | 78.28% | +2.65 pp | 9m 52s |
| Shared queue, 40% longer service | 68.42% | −7.21 pp | 15m 04s |

The same **33,347 fictional arrivals across 200 days** are replayed under all eight policies. The approximate 95% Monte Carlo interval for the base improvement is **19.61–22.11 points**. This measures uncertainty from random simulated days under fixed assumptions; it does not estimate how a real store would respond. [All scenarios, intervals and execution evidence](results.json).

### Reproduce

From this folder, with Python 3.10+ and its standard SQLite module:

```sh
python simulate.py
python check.py
```

The first command regenerates demand, runs the experiment, checks both dispatch implementations, and writes the small results file. The second checks that file. Tested on Python 3.12.14; other Python versions and external engines were not tested. No installation, download or credentials are required.

### Experiment design and provenance

All inputs are invented for this case; there are no customer records, employer records or external data files. Day seeds start at 2601102. One record represents one arrival, in stable arrival order: integer seconds since opening, lane (0 in-store, 1 curbside), and base service seconds. Replay outputs are service start, assigned employee and service end. Individual records are regenerated in memory.

- Eight one-hour arrival windows have rates of 12, 16, 20, 30, 34, 23, 18 and 14 per hour. Within each window, independent exponential gaps produce Poisson arrivals; arrival times are rounded down to seconds. Curbside probability is 75% in hours four and five and 45% otherwise.
- Base service duration is uniformly sampled in whole seconds: 90–225 curbside and 105–255 in-store. Dedicated employees take only their lane. Shared employees take the oldest waiting arrival; ties in availability favor the lower employee ID. A scenario penalty increases **every** shared service duration, rounded up to whole seconds.
- Each day starts empty and drains after closing. Everyone waits until served. No balking, breaks, equipment constraints, physical travel paths, overtime cost or carryover. The synthetic peak imbalance favors pooling. A single slowdown factor approximates cross-training costs and does not measure them.
- The five-minute clock ends at service **start**; exactly 300 seconds counts as on time. The primary measure weights each day's percentage equally. P90 instead weights customers equally and uses nearest rank. Paired gains compare policies within each day; intervals use mean daily difference ± 1.96 × sample standard error across days.

### Validation

The main implementation assigns the next eligible worker with availability timestamps and a min-heap. A second implementation advances an event clock, queues arrivals and dispatches idle workers. They matched on worker, start and finish for **266,776 customer-policy schedules**. A hand-worked burst covers simultaneous arrivals, an exactly five-minute wait and an idle dedicated worker. SQLite independently recomputed arrival counts, daily-average service levels and customer p90 from the second implementation for **all eight policies**; all checks passed. Both implementations intentionally use the same generated demand.

### Method references

[Python: heap queue algorithms](https://docs.python.org/3/library/heapq.html) documents the earliest-available-worker primitive. [Python: statistics](https://docs.python.org/3/library/statistics.html) documents the sample standard deviation used for the paired Monte Carlo intervals. The scenario parameters and numerical findings are original to this project.
