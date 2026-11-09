# Analytics Skills Practice
Weekly learning archive through 2026-11-09. Synthetic educational examples, not production financial reporting.

## Coverage and provenance
| Date | Topic | Coverage |
|---|---|---|
| 2026-10-05 | SQL recovery dashboard: accounts/payments, stage totals, ranking, contribution | Summary recovered; original dataset/code unavailable |
| 2026-10-12 | Python/pandas: messy payments, cleaning, reconciliation, Pre-suit/Judgment KPIs | Summary recovered; original dataset/code unavailable |
| 2026-10-19 | Spark/Databricks: latest-version Delta MERGE, replay idempotency, conflict checks | Summary recovered; original dataset/code unavailable |
| 2026-10-26 | Power BI: model relationships, DAX recovery/targets, visible share | Summary recovered; original dataset/code unavailable |
| 2026-11-02 | SQL: month-end reserves and late corrections | Full worked example: [SQL](reserve_history.sql) |
| 2026-11-09 | Python: reliable collections recovery KPIs | Full worked example: [Python](collections_kpi.py) |

The first four entries are summaries, not reconstructed original lessons. No claim is made that these exercises were independently completed by the learner.

## Run
Python 3.11+, tested with pandas 2.2.3:
```sh
python -m pip install -r requirements.txt
python collections_kpi.py
```
PostgreSQL (original lesson targeted version 18), in a fresh session:
```sh
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f reserve_history.sql
```
The SQL uses temporary objects and rolls back its transaction; no persistent tables are changed.
Python was executed during packaging. SQL includes checks but was not executed against PostgreSQL during packaging.

## November 2: SQL reserve reporting (18 minutes)
Business question: what reserve was known at October close, and what changes if October is restated with November 1 receipts?
Each row replaces a claim's reserve balance; rows are not additive transactions. effective_on controls applicability; received_on controls when information was known. Larger revision_id wins ties on effective date.
1. (6 min) Select latest eligible balance per claim at October 31 using only receipts before November 1.
2. (6 min) Restate with receipts before November 2 but keep the effective cutoff unchanged.
3. (4 min stretch) Reconcile changed claims, preserving missing-versus-zero distinction.
Allow 2 minutes for setup.

Expected original: A=7000, B=4000, total=11000 USD.
Restated: A=6500, B=4000, C=2000, total=12500 USD.
Bridge: A=-500; C=+2000; total change=+1500.
Filter eligibility before selecting latest versions. Carry forward B's September balance; its November closure does not apply to October. DISTINCT ON needs deterministic ORDER BY, including the revision tie-breaker. Full joins retain newly appearing claims.

## November 9: Python collections KPI (18 minutes)
Business question: which segment recovered more of its opening balance, and does every dollar reconcile?
All payments are in the reporting week. Integer cents avoid floating-point money arithmetic. Negative payments are reversals. Exact retries can be dropped, conflicting payment IDs must fail. Account table is the complete opening population.
1. (6 min) Remove exact retries, reject conflicts, quarantine unknown accounts and validate many-to-one matches.
2. (6 min) Aggregate payments to account grain, retain nonpayers, and report segment recovery as sum(net)/sum(opening).
3. (4 min stretch) Assert account preservation and cash reconciliation, then compute portfolio recovery.
Allow 2 minutes for setup.

Expected: one retry removed; p5/X/$50 quarantined; eligible cash $580.
Early: 2 accounts, $4000 opening, $380 net, 9.50%.
Late: 2 accounts, $6000 opening, $200 net, 3.33%.
Portfolio: $580/$10000 = 5.80%. Reconciliation: $630 = $580 + $50.
Do not join raw transactions then sum balances: multiple transactions repeat account balances. Do not use an inner join that drops account D. Higher segment recovery alone does not prove superior collector performance.

## Concepts consolidated
- Grain and cardinality: distinguish transactions, account snapshots and versioned balances.
- Data quality: reject conflicting keys, surface unmatched records, retain reversals.
- Time: distinguish effective dates from knowledge/receipt dates.
- Idempotency: replaying a delivery should not double count it; version-aware updates require explicit conflict rules.
- KPI semantics: ratios of totals differ from averages of ratios; retain the full eligible denominator.
- Power BI: relationships and filter context determine which population a measure evaluates.
- Evidence: expected outputs and checks are part of a lesson, not optional decoration.

## Existing portfolio projects (unchanged)
- [SQL collections](../sql_collections/)
- [Python credit risk](../python_credit_risk/)
- [Collections medallion pipeline](../collections_medallion_pipeline/)
- [Power BI collections](../power_bi_collections/)
- [Insurance claims reserving](../insurance_claims_reserving/)
- [Finance variance model](../finance_variance_model/)
- [Target retail SQL](../target_retail_sql/)

## Official references
- [PostgreSQL SELECT / DISTINCT ON](https://www.postgresql.org/docs/current/sql-select.html#SQL-DISTINCT)
- [pandas merge: validation, indicator and null-key matching](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html)
- [pandas drop_duplicates](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.drop_duplicates.html)
- [Databricks Delta MERGE](https://docs.databricks.com/aws/en/delta/merge)
- [Microsoft DAX CALCULATE](https://learn.microsoft.com/en-us/dax/calculate-function-dax)

Python best practice: explicitly validate join cardinality and reject missing join keys; pandas can match null keys to each other. Treat unmatched payments as exceptions, not silently discarded cash.
