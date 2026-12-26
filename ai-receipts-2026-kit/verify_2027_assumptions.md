# Checklist: Separate 2026 Receipts from 2027 Assumptions

Run through these six checks before sharing a scored table or 2027 budget plan:

1. **Every 2026 figure has a dated source or a measurement window.** Record the exact period (e.g. `2026-Q3`, `2026-FY`) in `period` / `baseline_period`.
2. **Every 2027 figure names its source, date, and condition.** Fill in `assumption_2027`, `assumption_condition`, and `source` on every worksheet row.
3. **Claimed savings and verified savings sit in separate columns.** Self-reported time goes in `hours_saved_claimed`; only baseline- or comparison-group-measured numbers go in `hours_saved_verified`, `cost_delta_verified`, and `verified_savings_2026`.
4. **A workflow with zero checked outputs cannot score above `Not yet`.** If nobody checked the denominator, the error rate is unknown, not zero.
5. **Modelled payback is labelled `modelled`.** Never present `payback_months_modelled` as a measured 2026 payback.
6. **No 2027 assumption is reported as a 2026 result.** Keep `proposed_2027_ai_spend` and `assumption_2027` visually separated from 2026 receipts.
