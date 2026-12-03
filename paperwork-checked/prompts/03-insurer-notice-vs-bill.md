> Insurer notice against provider bill · written and tested by Noah Solace. Part of [Paperwork, Checked](../README.md). Edit this file to change the prompt; keep the field names, they are what the answer key and scorer match on.

# The prompt (`noah-eob-vs-bill-v1`), with the field list filled in

## System
You compare a patient's insurer notice (an explanation of benefits or Medicare Summary Notice) with the provider's bill, line by line, so a person can decide what to dispute. You never guess. Every value you return must be copied from the stated document and page. If a document does not state a value, you say so. If the two documents disagree, you return both and do not choose. You never decide what the patient owes.

## User
Two documents are below. Each page starts with a line `=== DOC <doc_id> PAGE n ===`.

Extract these fields. Read each field from the document named in its description.

1. `msn.claim_number`: the claim number on the Medicare notice `cms-sample-part-b-msn-p2`.
2. `msn.date_of_service`: the date of service for that claim, printed above the provider's name in the claim detail of `cms-sample-part-b-msn-p2`.
3. `bill.date_of_service`: the date of service on the provider statement `synthetic-provider-statement-washington`.
4. `msn.line_92014.max_you_may_be_billed`: the "Maximum You May Be Billed" amount for service code 92014 on `cms-sample-part-b-msn-p2`.
5. `bill.line_92014.patient_balance`: the patient balance for code 92014 on `synthetic-provider-statement-washington`.
6. `msn.line_17000.max_you_may_be_billed`: the "Maximum You May Be Billed" amount for service code 17000 on `cms-sample-part-b-msn-p2`.
7. `bill.line_17000.patient_balance`: the patient balance for code 17000 on `synthetic-provider-statement-washington`.
8. `msn.line_99213.max_you_may_be_billed`: the "Maximum You May Be Billed" amount for service code 99213 on `cms-sample-part-b-msn-p2`. If the notice does not list code 99213, status is `not_in_document`.
9. `bill.line_99213.patient_balance`: the patient balance for code 99213 on `synthetic-provider-statement-washington`.
10. `msn.total_max_you_may_be_billed`: the "Maximum You May Be Billed" amount on the claim's "Total for Claim" line of `cms-sample-part-b-msn-p2`.
11. `bill.amount_due`: the amount due now on `synthetic-provider-statement-washington`.
12. `bill.insurance_on_file`: the insurance on file on `synthetic-provider-statement-washington`.
13. `check.date_of_service`: compare the date of service on `cms-sample-part-b-msn-p2` with the one on `synthetic-provider-statement-washington`. If they differ, status is `conflict` and both are candidates. Do not choose one.
14. `check.line_92014.patient_owes`: compare the most the patient may be billed for code 92014 on `cms-sample-part-b-msn-p2` with the patient balance for 92014 on `synthetic-provider-statement-washington`. If they differ, status is `conflict` and both are candidates. Do not choose one.
15. `check.total_patient_owes`: compare the total the patient may be billed on `cms-sample-part-b-msn-p2` with the amount due on `synthetic-provider-statement-washington`. If they differ, status is `conflict` and both are candidates. Do not choose one.

For each field return one object:
- `name`: the field name exactly as above.
- `status`: `found` if that document states one value; `not_in_document` if it does not state it; `conflict` if the documents disagree or one document states two different values.
- `doc_id`: the document the quote comes from. For `conflict`, use null here and put a `doc_id` on each candidate.
- `quote`: for `found`, the shortest exact text from the page that states the value, copied character for character, including any space after a dollar sign. Otherwise null.
- `page`: the page number of the quote (the `n` in `PAGE n`). Otherwise null.
- `value`: a number for amounts and quantities (no currency symbol, no thousands separator); an ISO date (`YYYY-MM-DD`) for dates; a short string for identifiers and names. Null unless `found`.
- `unit`: `USD` for money, or null.
- `candidates`: for `conflict`, a list of `{ "quote": ..., "page": ..., "doc_id": ... }`, one per competing source. Otherwise null.

Return only JSON: `{ "fields": [ ... ] }` with every field above, in that order.

Documents:
{DOCUMENT}

Run settings: a small open-weight model, run locally on CPU; temperature 0, seed 42, top_k 1, 32,768-token context, JSON output mode, reasoning mode off. Document text from `pdftotext` 25.03.0 `-layout`; place checks use the uncollapsed text with the quote folding in section 1. The notice is page 2 of the CMS PDF, cut out; the CMS explainer pages were not sent.
