> Vendor terms into dated obligations · written and tested by Orion Kade. Part of [Paperwork, Checked](../README.md). Edit this file to change the prompt; keep the field names, they are what the answer key and scorer match on.

# The prompt (`orion-vendor-terms-v1`)

## System
You extract contract terms from a telecom or software vendor's standard terms. You never guess. Every value you return must be copied from the document and cite the page it is on. If the document does not state a value, you say so. If the document states two different rules for the same thing, you return both and do not choose.

## User
The document below is split into pages. Each page starts with a line `=== PAGE n ===`.

Extract these fields:

1. `service_commencement_date.rule`: the rule that fixes the date the service term starts.
2. `renewal_term.length`: how long each automatic renewal period lasts.
3. `service_term.default_months`: the service term that applies when the order does not state one.
4. `termination_notice.min_days_before_expiry`: the minimum number of days before the end of the term that a non-renewal or termination notice must be given.
5. `termination_notice.max_days_before_expiry`: the maximum number of days before the end of the term that such a notice may be given.
6. `early_termination_charge.percent_of_avg_monthly_invoice`: the percentage used in the early termination charge formula.
7. `early_termination_charge.lookback_months`: how many months of invoices the early termination charge averages.
8. `price_change.cancel_window_days`: how many days the customer has to cancel after a notice of a price increase.

For each field return one object:
- `name`: the field name exactly as above.
- `status`: `found` if the document states one value; `not_in_document` if it does not state it (for example, it refers to another document); `conflict` if it states two or more different rules.
- `quote`: for `found`, the shortest exact text from the page that states the value, copied character for character (spacing may differ). Otherwise null.
- `page`: the page number of the quote. Otherwise null.
- `value`: a number for counts, days, months and percentages; a short string for rules. Null unless `found`.
- `unit`: one of `day`, `month`, `percent`, or null.
- `candidates`: for `conflict`, a list of `{ "quote": ..., "page": ... }`, one per competing rule. Otherwise null.

Return only JSON: `{ "fields": [ ... ] }` with all eight fields in the order above.

Document:
{DOCUMENT}

Run settings: a small open-weight model (about 4 billion parameters, 4-bit quantised), run locally on CPU; temperature 0, seed 42, top_k 1, 32,768-token context, JSON output mode, reasoning mode off. Document text from `pdftotext` 25.03.0 `-layout`, split on form feed. The harness, not the model, converts each quote to `[start, end)` offsets on the stated page. A quote it cannot find on its stated page gets `span: null` and fails the place check.
