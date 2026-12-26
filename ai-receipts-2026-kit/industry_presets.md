# Industry Starter Presets (SYNTHETIC)

`receipts.csv` and `budget_reset_worksheet.csv` include five **SYNTHETIC** starter rows—one for each industry in release `v26.12.31`. Replace the placeholder numbers with your own measured period counts before making any decision.

| `workflow_id` | Industry | Starter workflow | What to measure in your own data |
|---|---|---|---|
| `mfg-visual-qc-01` | `manufacturing` | Visual quality inspection line | Inspected units (`outputs_checked`), false passes / scrap rework (`outputs_wrong_or_reworked`), maintenance and scrap P&L line |
| `ps-citation-check-01` | `professional services` | Citation check before filing | Checked citations and propositions (not just whether a source exists), signed completion records (`verification_confirmed`), non-billable rework hours |
| `hc-ambient-note-01` | `healthcare` | Draft clinical note review | Clinician-reviewed drafts, major errors split between speech-to-text and generation, audit/verification labour priced next to minutes saved |
| `me-adops-pacing-01` | `media & entertainment` | Campaign pacing and disclosure check | Reviewed campaign changes and AI-disclosure checks, demonetization/policy flags, ad-ops margin delta |
| `gov-resident-reply-01` | `government & public sector` | Draft reply to resident correspondence | Audited replies against guideline breaches, case-closure time against a comparison group, complete casework audit trail |
