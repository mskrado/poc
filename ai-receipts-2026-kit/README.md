# AI Receipts 2026-to-2027 Readiness & Budget-Reset Kit

A deterministic, standard-library Python 3 kit for scoring 2026 AI workflow receipts into **Now / Next / Not yet** tiers and joining them to a 2027 USD budget-reset worksheet.

> **Threshold disclaimer:** The `0.20 / 0.80` check-coverage and `0.02 / 0.10` error-rate cutoffs in `receipts_schema.json` are **configurable starting defaults (not a published benchmark)**. Change them in `receipts_schema.json` to fit your own workflow risk before acting on a tier.

## Get started in 4 steps

### Step 1 — Get the files
Clone or download this folder (`ai-receipts-2026-kit/`). You need Python 3.11+ and zero third-party packages.

### Step 2 — Run the test suite
```bash
cd ai-receipts-2026-kit
python3 -m unittest discover -v
```

### Step 3 — Run the scorer on the synthetic starter data
Score the 5 synthetic industry presets joined with the 2027 budget-reset worksheet:
```bash
python3 receipts_scorer.py receipts.csv --budget budget_reset_worksheet.csv --format table
```
Run the 4 synthetic professional-services failure-path fixtures:
```bash
python3 receipts_scorer.py ps_failure_paths.csv --format markdown
```
Export machine-readable JSON or CSV:
```bash
python3 receipts_scorer.py receipts.csv --budget budget_reset_worksheet.csv --format json --out /tmp/scores.json
python3 receipts_scorer.py receipts.csv --budget budget_reset_worksheet.csv --out /tmp/scores.csv
```

### Step 4 — Replace synthetic rows with your own receipts, then a person decides
Copy `receipts.csv` and `budget_reset_worksheet.csv`, swap in your own measured 2026 counts and USD lines, run the checklist in `verify_2027_assumptions.md`, and review every `Not yet`, `review_economics`, and `hold_or_cut` row with the workflow owner.

## Worked example (synthetic starter run)

Running `python3 receipts_scorer.py receipts.csv --budget budget_reset_worksheet.csv --format table` produces:
- `mfg-visual-qc-01` (`manufacturing`): 90.0% checked, 1.3% error -> **Now**, net 2026 value `+$42,000`, modelled payback `6.90 mo` -> `fund_with_receipt`.
- `hc-ambient-note-01` (`healthcare`): 90.0% checked, 1.7% error -> **Now**, net 2026 value `-$12,000` (spend $60k + rework $4k > savings $52k) -> `review_economics`.
- `me-adops-pacing-01` (`media & entertainment`): 60.0% checked, 5.0% error -> **Next** -> `pilot_budget_only`.
- `ps-citation-check-01` (`professional services`): 15.0% error and `verification_confirmed=unknown` -> **Not yet** -> `hold_or_cut` (even with flat 2027 spend).
- `gov-resident-reply-01` (`government & public sector`): 12.0% checked, `verification_confirmed=no`, `audit_trail=no` -> **Not yet** -> `hold_or_cut` (even with lower 2027 spend).

## Files in this kit

| File | What it does |
|---|---|
| `receipts_scorer.py` | CLI and importable Python module (validates schema, scores tiers, joins budget worksheet) |
| `receipts_schema.json` | Column definitions, allowed enums, and configurable starting default thresholds |
| `receipts.csv` | 5 **SYNTHETIC** starter rows (one per industry in `v26.12.31`) |
| `ps_failure_paths.csv` | 4 **SYNTHETIC** professional-services failure-path fixtures |
| `budget_reset_worksheet.csv` | 5 matching **SYNTHETIC** USD budget rows |
| `budget_reset_guide.md` | USD scope, rework-cost formula, `net_2026_value`, modelled payback, and `budget_flag` rules |
| `industry_presets.md` | What to measure in each of the 5 industries |
| `verify_2027_assumptions.md` | 6-point checklist separating 2026 baselines from 2027 assumptions |
| `test_scorer.py` | Standard-library `unittest` suite |
| `LIMITS.md` | Honest scope and limits |
| `SOURCES.md` | Provenance notes |
| `requirements.txt` | Confirms stdlib-only requirement |

## Schema & tier summary

- **Not yet** if any hold: `outputs_checked == 0`, `check_coverage < 0.20`, `error_rate > 0.10`, `verification_required == "yes"` and `verification_confirmed != "yes"` (`"unknown"` counts as not done), or `audit_trail == "no"`.
- **Now** only if all hold: `check_coverage >= 0.80`, `error_rate <= 0.02`, verification confirmed (or not required), `rollback_or_stop == "tested"`, `audit_trail == "yes"`, and `verified_saving == "yes"` (`hours_saved_verified > 0` or `cost_delta_verified < 0`).
- **Next**: everything else.
- Exit code `0` on success, `2` on schema errors (with row number and column name printed to stderr).
