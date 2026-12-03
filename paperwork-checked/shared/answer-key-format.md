# The answer-key format

Every desk's key follows one JSON shape. Each field in the key carries the value the document states, the place it states it, and one of three expectations:

- `expect: present`: the document states one value. The key holds the normalised value, the page, and the character span (or a bounding box for a scan).
- `expect: absent`: the document does not state it. Any value the model returns is `extra`.
- `expect: conflict`: the document states two or more values, or two documents disagree. The key lists every candidate and its place. The model must return all of them and choose none.

A run returns the same fields with a `status` (`found`, `not_in_document`, `conflict`), a quote, a page and, for a conflict, `candidates`. The scorer reports one of `ok`, `wrong_value`, `missing`, `extra` or `right_value_wrong_place` per field. Rules of the format:

- **Text layer.** `pdftotext` 25.03.0 with `-layout`. The whole-document output is split on form feed, and page n is the nth chunk. Spans are `[start, end)` offsets valid only against that exact extraction of the hashed file.
- **Place** = the page matches and the span overlaps the key span (for a scan, at least half of the predicted box sits inside the key box padded by 2 pt).
- **Quote folding** before the place check: Unicode NFKC; curly quotes straight; en dash, em dash and minus made `-`; non-breaking spaces plain; soft hyphens dropped; whitespace runs collapsed to one space. Case, digits and word order are never folded.
- **Compare normalised values, never raw text.** Confidence never changes an outcome.
- **Duplicates are never collapsed.** If a field name comes back twice, it counts as `ok` only if every copy passes on value and place, and each copy goes to a person.
- **Multi-document records** carry a `doc_id` on every field.

Three real entries from our keys (abbreviated where marked):

```json
{
 "name": "service_term.default_months",
 "raw": "twelve (12) months",
 "normalized": {
  "value": 12,
  "unit": "month"
 },
 "page": 8,
 "span": [
  3436,
  3454
 ],
 "bbox": null,
 "required": true,
 "planted": false,
 "expect": "present",
 "recon_group": "notice_expiry"
}
```

A `conflict` key (Clear Rate's start-date rule, abbreviated to two of its five candidates):

```json
{
 "name": "service_commencement_date.rule",
 "raw": null,
 "normalized": {
  "value": null,
  "unit": null
 },
 "page": null,
 "span": null,
 "bbox": null,
 "required": true,
 "planted": false,
 "expect": "conflict",
 "recon_group": "start_date",
 "candidates": [
  {
   "raw": "Service Commencement Date: The date(s) on which Clear Rate first makes Service available for use by\nCustomer.",
   "page": 2,
   "span": [
    2764,
    2873
   ],
   "bbox": null
  },
  {
   "raw": "Accordingly, a single Service Order containing multiple Service Locations or Services may have\nmultiple Service Commencement Dates.",
   "page": 2,
   "span": [
    2874,
    3005
   ],
   "bbox": null
  },
  "... (3 more candidates in the full key)"
 ]
}
```

An `absent` key (Rex, notify party):

```json
{
 "name": "notify_party.name",
 "raw": null,
 "normalized": {
  "value": null,
  "unit": null
 },
 "page": null,
 "span": null,
 "bbox": null,
 "required": true,
 "planted": false,
 "expect": "absent",
 "recon_group": "parties",
 "candidates": []
}
```
