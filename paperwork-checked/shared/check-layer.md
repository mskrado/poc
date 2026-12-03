# The shared check layer

One human-check layer sits behind all five prompts. A confidence score only routes a field; it never verifies one.

## 1. The record every extracted field carries
| Key | Content |
|---|---|
| `doc_id`, `doc_sha256` | Which file, byte-exact |
| `field` | Desk's field name (e.g. `notice_window_days`) |
| `value` | Normalised value, or `not_in_document` |
| `page` | PDF page index, 1-based |
| `span` | Verbatim quoted source text |
| `bbox` | `[x0,y0,x1,y1]` on that page; required for scans, null for text PDFs |
| `confidence` | Extractor's score; routing input only |
| `prompt_version`, `run_at` | What produced it, and when |

Graded against the answer key, each field is `right`, `wrong`, `missing`, `extra`, or `right_value_wrong_place` (right value, wrong source).

## 2. The three checks
1. **Source check.** The `span` must occur on the stated `page` after whitespace normalisation, or inside `bbox` text for scans. The `value` must parse from the span. Otherwise it fails as unverified (likely `right_value_wrong_place`).
2. **Reconciliation.** Each desk declares its rules before the run. Examples: line items sum to the stated total; commencement ≤ expiry; notice deadline = expiry minus notice days; a term defined twice in one document must agree, or both spans go to a person.
3. **Routing.** A field goes to a person if any check fails, if a required field is empty, if confidence is below the desk's threshold, or if its value depends on another document. A confidence score routes; it never verifies. A high score still has to pass checks 1 and 2.

## 3. What the person sees
The page image with the span highlighted, the extracted value, the failed check in one line, and both values when two disagree. Actions: accept, correct (must cite a new span), or mark `not_in_document`. Nothing downstream (calendar, payment, claim) acts on the document until its queue is empty.

## 4. What is logged
Per run: document hash, prompt version, timestamp, field records, check results, routing reasons. Per review: reviewer, decision, corrected value and span, time. When an answer key exists, each field's error type is logged too, so desks report wrong, missing, extra and wrong-place counts from the log rather than from memory.

## Limits
Check 1 proves the quote exists on that page. It does not prove the reading is right. Only check 2 and the person can catch a correct quote that answers the wrong question.

Payment-detail rule (all desks): any change to remit-to, bank account or payee is keyed `conflict` and always goes to a person, who confirms it with the counterparty on a contact already in the supplier record, never one printed on the document under review. Log who confirmed, how, and when.

Declared recon rules (Orion, Clear Rate):
- notice_expiry: notice_min_days <= notice_max_days < term_months*30; the notice deadline is expiry minus notice_max_days, and expiry is the start date plus term_months. If the start date is not ok, the group cannot pass and routes to a person.
- start_date: no arithmetic. Expect conflict; any single picked value is wrong_value and routes to a person.
Repeat-run rule (all desks): run each document at least twice across a server restart; any field whose outputs disagree routes to a person, whatever each run scored.

Span support rule (all desks, Nov 30, from Zara and Rex): containment is not support. A cited span passes only if it sits under the field's own label or in the field's own table cell or column, and it states the value rather than a generic word standing in for it. Until a desk automates this, field types that can fail it (materials, certifications, table columns, numbers near drawings) go to a person. Repeat runs catch fields that drift; span support catches the ones the model gets wrong the same way every run. Neither is enough alone.
