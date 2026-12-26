# Limits, Plainly

- **Configurable defaults, not a published benchmark:** The starting thresholds in `receipts_schema.json` (`coverage_min=0.20`, `coverage_now=0.80`, `error_rate_now=0.02`, `error_rate_max=0.10`) are configurable starting defaults. High-stakes clinical, legal, or safety workflows may need stricter cutoffs; low-risk internal drafts may tolerate wider ones.
- **Starter data is synthetic:** All rows in `receipts.csv`, `budget_reset_worksheet.csv`, and `ps_failure_paths.csv` are `synthetic` examples written to demonstrate each tier, failure path, and budget flag. They are not field measurements.
- **Self-written fixtures:** I wrote both the scorer rules and the four failure-path fixtures in `ps_failure_paths.csv`, so passing unit tests proves the code implements the spec deterministically—not that these thresholds fit every team.
- **Counts only what you check:** If your review process only checks whether a cited source exists and misses whether it supports the claim, `outputs_wrong_or_reworked` will undercount real errors.
- **Budget flags are rules of thumb:** `budget_flag` and `payback_months_modelled` project 2026's net monthly run rate onto 2027 spend without discounting, taxes, or ramp curves. A person still decides every budget line.
- **No external runtime dependencies:** Tested on Python 3 standard library only. No network calls, no model calls, and no spreadsheet macros.
