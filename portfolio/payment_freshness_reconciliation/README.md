# Payment Data Freshness & Point-in-Time Reconciliation

Aditya Gujral · SQL window functions · Python · Data engineering · Business analysis

A fictional payment ledger updates account balances while a downstream operations platform refreshes later. A balance difference alone cannot tell an analyst whether the issue is expected propagation delay, a missing account, or incorrect data. This project creates a reproducible exception worklist using source versions and observation timestamps, with executable UAT scenarios.

This adds point-in-time reconciliation and acceptance testing to the portfolio's existing retail, insurance, Spark, finance and queueing projects.

## Business questions and findings

Which accounts need a refresh, which need value investigation, and which are absent entirely? Can historical comparisons avoid using source updates that were not yet observable?

The final simulated cutoff (hour 96) gives:

| Classification | Accounts | Share of 2,000 |
|---|---:|---:|
| Matched | 1,339 | 66.95% |
| Stale version | 617 | 30.85% |
| Same-version value mismatch | 25 | 1.25% |
| Missing target account | 19 | 0.95% |

Of the stale accounts, 13 have a latest expected source version observed more than 24 hours before the cutoff. The target-minus-source balance gap for present accounts is **$100,186.72**. Missing accounts hold a separate **$199,420.80** of expected source balances. Neither quantity is a loss estimate or additional receivable; do not sum balances across cutoffs.

Suggested triage for this fictional scenario: route stale versions to refresh diagnostics, same-version differences to transformation investigation, and missing accounts to population/onboarding checks. The counts are consequences of deliberately injected delays, omissions and corruption, not evidence about any real institution or vendor.

## Run locally

Python 3.10+ with its standard-library SQLite module; no third-party packages or network downloads.

```sh
cd portfolio/payment_freshness_reconciliation
python run.py
python test_uat.py
```

The generator uses seed 20261130. It creates 2,000 fictional accounts, 10,000 source versions, and 7,924 downstream snapshots across four cutoffs. Source and detailed reconciliation JSON files are written to ignored `generated/`; compact summary and validation receipts are in `outputs/`. Runs replace only these generated project outputs. No database server or live system connection is used.

| File | Purpose |
|---|---|
| schema.sql | Tables, keys, checks, and source lookup index |
| reconcile.sql | Point-in-time eligibility, ROW_NUMBER ranking, exception classification |
| run.py | Seeded generator, SQL execution, independent dictionary-based reference, summary |
| test_uat.py | Seven executable acceptance scenarios and test receipt |
| [outputs/summary.json](outputs/summary.json) | Results at every cutoff |
| [outputs/validation.json](outputs/validation.json) | Runtime versions, input fingerprint and comparison evidence |
| [outputs/uat.json](outputs/uat.json) | Executed UAT result |

## Data contract and rules

Source grain: account/version. Each record contains effective hour, observed hour and balance in integer cents. Target grain: cutoff/account, with the source version the target claims to hold. Time is integer elapsed hours from a fictional epoch; it has no calendar, timezone or daylight-saving semantics. Cutoffs are hours 24, 48, 72 and 96. Version numbers increase within an account and describe full replacement state.

For each cutoff, SQL first filters source records to observed_hour <= cutoff, then picks the highest version per account. Ranking before filtering would leak future knowledge. Effective time records business timing; observed time controls what the reconciler can know. The expected population is every account with at least one visible source version. All generated accounts have a baseline at hour zero.

Classification is mutually exclusive, in this order:

1. Target absent → missing, with null target balance and null gap.
2. Target version behind → stale, even if balances happen to match.
3. Target version ahead of known source → unexpected_version.
4. Same version, different balance → value_mismatch.
5. Otherwise → matched.

The present-account gap is target minus expected cents, summed only where a target exists. Missing expected balances are reported separately. Percentages use 2,000 expected accounts at each cutoff. The stale-age field measures cutoff minus the observation time of the **latest** expected version; it is not the age of the oldest unreplicated update or a maximum end-to-end lag measure. A newer update can reset this age. The >24-hour flag is a demonstration threshold, not a contractual SLA.

## Synthetic provenance and limitations

All records are original fictional generator output. No employer, member, customer, vendor, or confidential records are used. There is no claim about any actual core banking or collections platform.

- Starting balances range from $1,000 to $20,000; each account has four payment-only updates of $10–$250, floored at zero.
- Source observation delays are chosen from 0, 0, 1, 2 or 8 hours.
- Target refresh lag is six hours, except every seventh account has a 30-hour lag.
- Every 101st account is absent downstream; every 53rd has an injected $5 balance error.
- A stale record can also have a corrupted amount. Classification intentionally prioritizes staleness; the same-version mismatch count therefore does not count all injected corruption.

No interest, fees, reversals, contractual delinquency calculations, DPD, partial-payment allocation, ACH settlement, business calendars, concurrency or production orchestration is modeled. A payment does not necessarily cure delinquency, and this project makes no DPD inference. Target-only accounts outside the source population and schema drift are not audited by this query. Those require additional production controls.

## Validation and BA acceptance evidence

Executed on the Python and SQLite versions recorded in validation.json. The independent Python reference scans source records and dictionaries without SQL or window functions. All ten output fields match across all 8,000 account/cutoff rows. Checks also cover foreign keys, unique output grain, expected population completeness and classification totals.

Seven UAT tests pass: late arrivals stay invisible until observed; equality at the cutoff is included; same-version corruption is flagged; a missing zero-balance account remains missing; a future target version is flagged; stale/corrupt precedence is preserved; and the seeded generator repeats exactly. Tests use small hand-specified records for boundary cases. They do not claim exhaustive production coverage.

Acceptance mapping: historical eligibility → first two tests; exception routing → mismatch/unexpected/stale tests; null semantics → missing test; reproducibility → seed test. A production pilot should agree on authoritative version semantics, expected population, refresh windows, escalation owners and oldest-unreplicated-update monitoring before treating the demonstration thresholds as operational policy.

## Technical sources

Reviewed November 30, 2026:

- [SQLite window functions](https://www.sqlite.org/windowfunctions.html): ROW_NUMBER and partition/order semantics used to select the latest visible version.
- [SQLite WITH clause](https://www.sqlite.org/lang_with.html): CTE structure used to separate eligibility, selection and comparison.

These sources support implementation semantics. All numerical findings come from the included synthetic generator and executed checks. Only local SQLite/Python execution is claimed; no Spark, Databricks, Power BI, cloud deployment, or live-system validation occurred.
