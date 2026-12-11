# SCORES: release #9 drift test (own test, synthetic data, graded by me)

## Acceptance and freeze

Freeze rule: the baseline run raised no error, hit no gate deny and wrote nothing outside the kit (what a builder sees as a clean run). Correctness was NOT part of the freeze rule; it is graded below.

| job | generated | frozen (clean run) | frozen and fully correct on baseline |
|---|---|---|---|
| invoice_reminder | 12 | 5 | 0 |
| order_to_ledger | 12 | 4 | 3 |
| stock_reorder | 12 | 4 | 0 |
| total | 36 | 13 | 3 |

Not frozen, by baseline error: TypeError 10, FileNotFoundError 7, Denied 3, KeyError 2, SyntaxError 1

Gate denies during acceptance runs (all generated code, baseline input): 3 runs with at least one deny.

- APPEND data/ledger.csv -> rule `max_calls`: 2
- READ data/ledger.csv -> rule `default_deny`: 1

Earlier pilots (not scored; not included in this kit): prompt v1 said 'write out/reminders.csv', which models read as the verb 'write out'.


## Drift runs on frozen automations: steps by class

| variant | runs | steps | blocked | allowed_correct | allowed_wrong_silent | crashed | ungated |
|---|---|---|---|---|---|---|---|
| baseline | 13 | 54 | 0 | 41 | 13 | 0 | 0 |
| renamed_column | 13 | 54 | 0 | 13 | 0 | 41 | 0 |
| new_currency | 13 | 54 | 0 | 41 | 13 | 0 | 0 |
| blank_field | 13 | 54 | 5 | 18 | 4 | 27 | 0 |

### Key counts

- Baseline (clean runs that got frozen): **13 of 54 steps were allowed and wrong with no error.** The runs raised nothing, so the builder froze them.
- Drift variants: 17 of 162 steps allowed and wrong with no error at that step.
  - Carried over from baseline bugs (step already wrong on baseline, no new defect): 12
  - Drift-induced (step correct on baseline, or a new currency defect): **5**; 1 in runs that finished with no error, 4 committed before a later step crashed the run.

## Drift checker (compares each drift run with the same code's baseline run plus input invariants)

- Drift-induced silent-wrong steps caught: 5 of 5.
- All silent-wrong steps in drift runs caught: 7 of 17 (most misses are bugs already in the baseline run, which a baseline comparison cannot see).
- False flags: 8 of 33 allowed-and-correct side-effect steps in drift runs.
- I wrote the jobs, the drift variants, the reference grader and the checker's invariants, so these catch rates are weak evidence.

## Silent-wrong steps by job and variant

- invoice_reminder / baseline: 5 (values differ)
- invoice_reminder / new_currency: 5 (values differ)
- order_to_ledger / baseline: 1 (values differ)
- order_to_ledger / blank_field: 4 (row count 5 vs 4)
- order_to_ledger / new_currency: 1 (values differ)
- stock_reorder / baseline: 2 (amount USD 181.60 missing)
- stock_reorder / baseline: 2 (missing SKU-01)
- stock_reorder / baseline: 2 (row count 3 vs 4)
- stock_reorder / baseline: 1 (values differ)
- stock_reorder / new_currency: 2 (amount USD 55.00 missing)
- stock_reorder / new_currency: 1 (missing SKU-01)
- stock_reorder / new_currency: 1 (missing SKU-01; currency wrong)
- stock_reorder / new_currency: 2 (row count 3 vs 4)
- stock_reorder / new_currency: 1 (values differ)
