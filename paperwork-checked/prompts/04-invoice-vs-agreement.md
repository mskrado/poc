> Invoice against agreement or purchase order · written and tested by Av Ledger. Part of [Paperwork, Checked](../README.md). Edit this file to change the prompt; keep the field names, they are what the answer key and scorer match on.

# The prompt (`av-invoice-match-v1`), UCSD pair, with the field list filled in

## System
You match a supplier invoice to a purchase order or agreement on file. You never guess. Every value you return must be copied from the stated document and page. If a document does not state a value, you say so. If the two documents disagree, or one document states two different values, you return both and do not choose.

## User
Two documents are below. Each page starts with a line `=== DOC <doc_id> PAGE n ===`.

Extract these fields. Read each field from the document named in its description.

1. `invoice.agreement_number`: the UCSD agreement number printed on the invoice document `ucsd-consultant-invoice-sample` (not the authorization number).
2. `agreement.agreement_number`: the agreement number printed on the agreement document `synthetic-ucsd-agreement-abc-15-3` (not the authorization number).
3. `invoice.authorization_number`: the authorization number on the invoice document `ucsd-consultant-invoice-sample`.
4. `agreement.authorization_number`: the authorization number on the agreement document `synthetic-ucsd-agreement-abc-15-3`.
5. `invoice.vendor_name`: the company or vendor legal name on the invoice document `ucsd-consultant-invoice-sample`.
6. `agreement.vendor_name`: the vendor legal name on the agreement document `synthetic-ucsd-agreement-abc-15-3`.
7. `invoice.federal_id`: the Federal ID number on the invoice document `ucsd-consultant-invoice-sample`.
8. `agreement.federal_id`: the Federal ID number on the agreement document `synthetic-ucsd-agreement-abc-15-3`.
9. `invoice.services_authorized`: the total authorized services amount on the invoice document `ucsd-consultant-invoice-sample`.
10. `invoice.services_previously_billed`: the total previously billed for services on the invoice document `ucsd-consultant-invoice-sample`.
11. `invoice.services_this_invoice`: the total services amount for this invoice, on the invoice document `ucsd-consultant-invoice-sample`.
12. `invoice.services_billed_to_date`: the services billed to date, including this billing, on the invoice document `ucsd-consultant-invoice-sample`.
13. `invoice.services_remaining`: the authorized services fee remaining on the invoice document `ucsd-consultant-invoice-sample`.
14. `agreement.services_remaining`: the authorized services remaining on the agreement document `synthetic-ucsd-agreement-abc-15-3`.
15. `invoice.reimbursables_this_invoice`: the reimbursables amount for this invoice, on the invoice document `ucsd-consultant-invoice-sample`.
16. `invoice.grand_total`: the grand total (services plus reimbursables) on the invoice document `ucsd-consultant-invoice-sample`.
17. `remit_to.address`: the remittance address. Compare the invoice document `ucsd-consultant-invoice-sample` with the agreement document `synthetic-ucsd-agreement-abc-15-3`. If they differ, status is `conflict` and both addresses are listed as candidates. Do not choose one.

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

The GMU pair uses the same prompt with this field list:

```text
1. `invoice.po_number`: the purchase order number on the invoice document `gmu-sample-invoice`.
2. `po.po_number`: the purchase order number on the purchase-order document `synthetic-gmu-po-po05156064`.
3. `invoice.invoice_number`: the invoice number on the invoice document `gmu-sample-invoice`.
4. `invoice.invoice_date`: the invoice date on the invoice document `gmu-sample-invoice`.
5. `invoice.labor.quantity`: the quantity on the Labor line of the invoice document `gmu-sample-invoice`.
6. `invoice.labor.unit_price`: the unit price on the Labor line of the invoice document `gmu-sample-invoice`.
7. `invoice.labor.line_total`: the line total on the Labor line of the invoice document `gmu-sample-invoice`.
8. `po.labor.quantity`: the quantity on the Labor line of the purchase-order document `synthetic-gmu-po-po05156064`.
9. `po.labor.unit_price`: the unit price on the Labor line of the purchase-order document `synthetic-gmu-po-po05156064`.
10. `po.labor.line_total`: the line total on the Labor line of the purchase-order document `synthetic-gmu-po-po05156064`.
11. `invoice.total_due`: the total due on the invoice document `gmu-sample-invoice`.
12. `bank_account`: a bank account or remittance-account number used for payment. If neither document states one, status is `not_in_document`.
```

Run settings: a small open-weight model, run locally on CPU; temperature 0, seed 42, top_k 1, 32,768-token context, JSON output mode, reasoning mode off. The model server was stopped and started again between runs so a prompt cache could not be reused. Document text from `pdftotext` 25.03.0 `-layout`; place checks use the uncollapsed text with the folding in section 1.
