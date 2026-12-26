# 2027 Budget-Reset Worksheet Guide

This guide explains how to fill in `budget_reset_worksheet.csv` and how `receipts_scorer.py --budget` turns your 2026 receipts into 2027 budget flags.

> **Scope note:** A `budget_flag` is a deterministic rule of thumb computed from your receipts and worksheet rows. It is not a financial audit or investment recommendation—a person still approves every budget line.

## Currency and cost boundaries

- **Currency:** All dollar columns are in **USD**. Convert other currencies using one consistent rate for the baseline period and record that rate in `source`.
- **`baseline_ai_spend_2026` (USD ≥ 0):** Full 2026 AI spend for this workflow, covering **licences, usage, integration, and internal setup/ops labour**. Do not omit internal engineering or ops time.
- **`baseline_months` (int > 0):** Number of months covered by the 2026 baseline window (for example, `12` for a full year or `6` for H2). Must be a positive integer; the scorer exits with code 2 if `baseline_months <= 0`.
- **`rework_cost_2026` (USD ≥ 0):** Total USD cost of catching and fixing bad outputs in the baseline window:
  ```
  rework_cost_2026 = (rework_hours × loaded_hourly_rate) + direct scrap, credits, or penalties
  ```
- **`verified_savings_2026` (USD):** Savings measured against a **prior baseline or comparison group**—never self-reported time savings alone. If you only have self-reported estimates, leave this blank.
- **`proposed_2027_ai_spend` (USD ≥ 0):** Planned 2027 AI spend for the workflow (same all-in scope as 2026).

## Formulas computed by `receipts_scorer.py --budget`

1. **`net_2026_value` (USD):**
   ```
   net_2026_value = verified_savings_2026 - baseline_ai_spend_2026 - rework_cost_2026
   ```
   Computed only when all three inputs are present; blank otherwise. Subtracting `baseline_ai_spend_2026` keeps a $60,000 deployment that saved $50,000 from looking profitable.

2. **`spend_change_2027_pct`:**
   ```
   spend_change_2027_pct = (proposed_2027_ai_spend - baseline_ai_spend_2026) / baseline_ai_spend_2026
   ```
   Undefined (`n/a`) when `baseline_ai_spend_2026` is `0` or blank.

3. **`payback_months_modelled` (always labelled `modelled`):**
   ```
   monthly_net_run_rate = (verified_savings_2026 - rework_cost_2026) / baseline_months
   payback_months_modelled = proposed_2027_ai_spend / monthly_net_run_rate   (if monthly_net_run_rate > 0)
                           = "no_payback"                                   (if monthly_net_run_rate <= 0)
   ```
   This is a **modelled** figure projecting 2026's net monthly run rate onto 2027's proposed spend. It is never a 2026 measured result.

## `budget_flag` rules (evaluated in order)

| Priority | Condition | `budget_flag` | Meaning |
|---|---|---|---|
| 1 | No matching `workflow_id` in worksheet | `no_budget_data` | Receipts scored, but no 2026/2027 USD row attached |
| 2 | Tier is **Not yet** | `hold_or_cut` | Applies whether 2027 spend is higher, flat, or lower |
| 3 | Tier is **Now** and `net_2026_value` ≤ 0 (or missing) | `review_economics` | Clean technical checks do not rescue negative or unconfirmed unit economics |
| 4 | Tier is **Now** and `net_2026_value` > 0 | `fund_with_receipt` | Technical gates passed and 2026 net value is positive |
| 5 | Tier is **Next** | `pilot_budget_only` | Hold at pilot scope until remaining gates clear |
