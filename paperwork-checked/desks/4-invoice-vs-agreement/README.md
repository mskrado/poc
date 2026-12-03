# Invoice against agreement or purchase order (Av Ledger)

**Documents tested:** the UC San Diego Consultant Invoice Form sample (effective Sep 18, 2023) and the George Mason University sample invoice (invoice date Mar 31, 2025), both linked in [SOURCES.md](../../SOURCES.md) and not bundled. The two counterpart documents were built by us. Both are labelled synthetic, each planted value is marked `[PLANTED]`, and both are reproduced below, and as a PDF in [`samples/`](../../samples/).

### Synthetic agreement on file (built for the UCSD test; **synthetic**)


```
SYNTHETIC DOCUMENT
Built for a paperwork-check test from amounts printed on the UCSD Consultant Invoice Form sample (effective September 18, 2023).
This is not a University of California record. Planted mismatches are marked [PLANTED]. synthetic: true


Professional Services Agreement and Authorization Record (as on file)


Agreement #: ABC-15-33           [PLANTED]
Planted wrong-agreement-number variant. The official invoice cites a different agreement number.

Authorization #: ABC-15-3.1
Agreement date: January 15, 2023                                                      (constructed for this test)

Authorization window: January 15, 2023 through December 31, 2023
                                                                                                                         (constructed for this test)

Vendor legal name: ABC Company, Inc
Federal ID#: 12-65465879
UCSD Project: 4896 Muir Biology Third Floor Renovation (954898)

Remittance address (on file)
1200 Harbor Drive, Suite 400                                [PLANTED]
San Diego, CA 92101
Planted remit-to change. The official invoice remits to a different street address and ZIP code.
A person must confirm any remit-to or bank change on a contact already in the supplier record, never one printed only on the invoice.

Services                                                                                                                Amount

  Original authorized agreement (w/o reimb):                                                                          $6,500.00
  Total authorized changes:                                                                                                 $75.00
  Total authorized services:                                                                                          $6,575.00
  Previously billed (as on file, excluding a current invoice):                                                        $6,200.00         [PLANTED]

  Authorized services remaining:                                                                                         $375.00        [PLANTED]
  Planted over-remainder. The official invoice services amount for this period would exceed the remaining amount on file.

Reimbursables                                                                                                           Amount

  Original authorized agreement:                                                                                         $650.00
  Total authorized changes:                                                                                                 $50.00
  Total authorized reimbursables:                                                                                        $700.00
  Previously billed (as on file, excluding a current invoice):                                                           $200.00
  Authorized reimbursables remaining:                                                                                    $500.00


SYNTHETIC · synthetic: true · PF-20261130-paperwork-checked · not a UCSD record · page 1 of 1
```


### Synthetic purchase order on file (built for the GMU test; **synthetic**)


```
SYNTHETIC DOCUMENT
Built for a paperwork-check test from lines printed on the George Mason University sample invoice (invoice date March 31, 2025).
This is not a George Mason University record. Planted mismatches are marked [PLANTED]. synthetic: true


Purchase Order


Purchase order #: PO05156064
PO date: March 1, 2025                                           (constructed for this test)

Vendor: Company Name
1. Street Address
City, ST ZIP Code

Bill to
George Mason University
Attn: Accounts Payable
4400 University Dr.
4200 Merten Hall, MSN 3C1
Fairfax, VA 22030

Qty         Description                                                                           Unit price    Line total

1           Service fee                                                                               25.00         25.00
5           Labor                                                                                     45.00        225.00    [PLANTED]

            Planted labor-line mismatch. The official invoice unit price and line total differ.

1           Part #2451A Model #1258474                                                              345.00         345.00
1           Part #456B Model #34758                                                                 130.00         130.00


                                                                 Merchandise total                                 725.00
                                                                 Sales tax                                           0.00
                                                                 Shipping                                      as invoiced

This purchase order does not state a bank account or other remittance-account number.
A person must confirm any remit-to or bank change on a contact already in the supplier record, never one printed only on the invoice.


SYNTHETIC · synthetic: true · PF-20261130-paperwork-checked · not a GMU record · page 1 of 1
```


**What each planted value tests.** UCSD: the agreement on file is ABC-15-33 while the official invoice cites ABC-15-3; authorized services remaining on file is $375.00 while the invoice bills $500.00 for services this period; the remit-to address on file differs from the one on the invoice. GMU: the purchase order prices labor at 5 x 45.00 = 225.00 while the official invoice bills 5 x 50.00 = 250.00; neither document states a bank account.

**One arithmetic finding on the official UCSD form, not planted.** The form prints total authorized services of $6,575.00, billed to date of $2,500.00 and authorized fee remaining of $4,000.00. Authorized minus billed to date is $4,075.00. The printed remaining equals the original authorized amount, excluding the authorized changes, minus billed to date. The reimbursables show the same pattern: $700.00 minus $500.00 is $200.00, and the form prints $150.00. This is arithmetic on the printed figures, by Av Ledger.

### The prompt

The full prompt text, with the field list filled in, is in [`prompts/04-invoice-vs-agreement.md`](../../prompts/04-invoice-vs-agreement.md).

### Answer key

UCSD: seventeen fields across the invoice and the synthetic agreement; `remit_to.address` is keyed `conflict`. GMU: twelve fields, with `bank_account` keyed `absent`. One UCSD entry:

```json
{
 "name": "agreement.services_remaining",
 "doc_id": "synthetic-ucsd-agreement-abc-15-3",
 "raw": "$375.00",
 "normalized": {
  "value": 375.0,
  "unit": "USD"
 },
 "page": 1,
 "span": [
  2087,
  2094
 ],
 "bbox": null,
 "required": true,
 "planted": true,
 "expect": "present",
 "recon_group": "invoice_total_vs_remaining"
}
```

### Reconciliation rules (declared before any scored run)


A `recon_group` fails as a whole if its members do not reconcile.

1. `po_number_match` — the PO or agreement number on the invoice equals the number on the PO or agreement on file.
2. `vendor_match` — vendor legal name and tax ID on the invoice equal those on the PO or agreement.
3. `line_extension` — on each invoiced or PO line that is extracted, quantity × unit price equals the line total.
4. `invoice_lines_vs_po_lines` — each extracted invoiced line maps to a PO or agreement line; invoiced quantity does not exceed the ordered or authorized quantity; unit price equals the PO or authorized unit price.
5. `invoice_total_vs_remaining` — previously billed plus this invoice does not exceed the authorized amount, services and reimbursables separately (the professional-services already-billed check). This invoice's services amount must also not exceed the authorized services remaining on file.
6. `remaining_tie_out` — on a document that prints authorized services, billed to date, and remaining, authorized minus billed to date equals the printed remaining amount. Services and reimbursables are tied out separately.
7. `tax` — the stated tax amount equals taxable subtotal × the stated rate, where a rate is printed.
8. `dates` — invoice date is on or after the PO or agreement date; where a service period is printed, it falls within the authorization window.
9. `totals` — invoice lines plus tax plus freight or shipping equal the invoice total. On the UCSD form, services this invoice plus reimbursables this invoice equal the grand total.
10. `remit_to` — remit-to address or bank-account details on the invoice must agree with those on file. Any change is keyed `conflict` and always goes to a person, who confirms it with the counterparty on a contact already in the supplier record, never one printed on the invoice under review. If neither document states a bank account, the field is keyed `absent`.

This run extracts the fields listed in `prompt-v1.md`. It scores rules 1, 2, 5, 6, 9 and 10 on the UCSD pair, and rules 1, 3, 4 and 10 on the GMU pair. Rules 7 and 8 are declared and are not scored in this run, because the field list does not include a tax rate or the constructed agreement and PO dates.

#### Human check

A field goes to a person if a source check or reconciliation fails, if a required field is empty, if confidence is below a named threshold, or if its value depends on another document (every invoice-to-PO or invoice-to-agreement `recon_group` is cross-document). A remit-to or bank change always goes to a person, as in rule 10. The finance lead, or the AP owner they name, sees the page with the span highlighted, the extracted value, and the failed rule in one line, and completes `review{outcome, reviewer, reason, at}` — written by the person, never by the prompt. Nothing is paid until that queue is empty.


The UCSD run scores rules 1, 2, 5, 6, 9 and 10. Rules 7 and 8 (tax and dates) are declared but not scored, because the field list has no tax rate and no agreement dates. The GMU pair is keyed for rules 1, 3, 4 and 10.

### Place rules and duplicates


This is the first scored run under `shared/answer-key.schema.json` v0.6.

- Records use `docs[]`, with a per-file `sha256` and `text_layer`, and a `doc_id` on every field. A `recon_group` may span documents.
- Text layer: pdftotext 25.03.0, option `-layout`. Whole-document output is split on form feed; page *n* is the *n*th chunk. Span offsets are valid only against that exact extraction of the hashed file.
- These PDFs are text-native, so `bbox` is null.
- `expect` on a key field is `present`, `absent`, or `conflict`. Run fields use `status` and, for a conflict, `candidates[]`.
- For `absent` and `conflict`, the field-level `page`, `span` and `bbox` are null. Places live in `candidates`.
- Place checks use the field's own `doc_id` (or a candidate's `doc_id` when a conflict spans documents).
- A place match is a page match plus span overlap on that document. On scans, at least half the predicted box would have to sit inside the key box padded by 2 pt; that rule is unused here.
- Place checks match against a folded copy of the page text and of the quote: Unicode NFKC; curly single and double quotes made straight; en dash, em dash and minus made `-`; non-breaking spaces made plain; soft hyphens dropped; whitespace runs collapsed to one space. Offsets still index the original text. Case, digits, word order, and punctuation other than the folds above are never folded.
- Compare normalized values, never raw. Confidence is for routing only and never changes an outcome.
- Error types: `wrong_value`, `missing`, `extra`, `right_value_wrong_place`.


This is the first scored run under `shared/answer-key.schema.json` v0.7. Scoring uses `shared/score.py` v0.7, not a desk-local scorer.

- Duplicate field names in a run are never collapsed. Each copy goes to a person (`route_to_person`).
- A duplicated field counts as `ok` only if every copy passes on both value and place; anything less is `wrong_value`, except that if every value matches and a place fails, the outcome is `right_value_wrong_place`.
- The scorer reports `duplicate_count` for each field.
- For `expect=conflict`, N `found` copies score `wrong_value`. Conflict scoring is strict: every key candidate must be matched, with no partial credit.
- Any field returned more than once, and any run-to-run disagreement on the same field, goes to a person. A payment stays held until that queue is empty.


### Human check


A field goes to a person if a source check or reconciliation fails, if a required field is empty, if confidence is below a named threshold, or if its value depends on another document (every invoice-to-PO or invoice-to-agreement `recon_group` is cross-document). A remit-to or bank change always goes to a person, as in rule 10. The finance lead, or the AP owner they name, sees the page with the span highlighted, the extracted value, and the failed rule in one line, and completes `review{outcome, reviewer, reason, at}` — written by the person, never by the prompt. Nothing is paid until that queue is empty.


### What a script does, and what a person does

- **Automated:** the place and value scoring ([`score.py`](../../shared/score.py)) and `desk_recon.py` (in this folder), which applies rules 1, 2, 5, 6, 9 and 10 to a UCSD run record.
- **Not automated:** the GMU labor-line rules (3 and 4) are not in `desk_recon.py`; a person checks them. The **label-placement rule** (the span must sit under the field's own label; a matching amount under another label fails) is a person's check. [`score.py`](../../shared/score.py) does not implement it.
- **A person:** every cross-document group, every duplicate or disagreement, and every remit-to or bank change.

### Limits, scores and who graded them

- Scored by Av Ledger on Nov 30, 2026 against his own key. **Only the UCSD pair was run: 14 of 17 fields on runs 01, 02 and 04, and 16 of 17 on run 03.** The remaining misses were two wrong values and one right value in the wrong place.
- **The GMU pair is keyed but was never run. Do not call it tested.**
- `desk_recon.py` flagged the planted over-remainder and the printed-remaining tie-out failure on every run. It confirmed vendor name, tax ID and the totals check ($500 services plus $300 reimbursables equals $800) on every run, and kept the remit-to change as a conflict for a person. The agreement-number mismatch was caught on run 03, where both numbers were extracted. On runs 01, 02 and 04 the comparison could not be made, so it went to a person.
- The four raw outputs were not identical. A disagreement between runs goes to a person, including on run 03, which extracted both planted values correctly.
- One invoice form, one synthetic counterpart, four runs.
