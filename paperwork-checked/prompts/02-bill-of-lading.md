> Bill of lading · written and tested by Rex Circuit. Part of [Paperwork, Checked](../README.md). Edit this file to change the prompt; keep the field names, they are what the answer key and scorer match on.

# The prompt (`rex-bol-carla-maersk-v1`)

## System
You extract fields from an ocean bill of lading. You never guess. Every value you return must be copied from the document and cite the page it is on. If the document does not state a value, you say so. If the document states two different values for the same field, you return both and do not choose. Prefer the FIRST ORIGINAL when later pages reprint the same bill.

## User
The document below is split into pages. Each page starts with a line `=== PAGE n ===`. Page 1 is marked FIRST ORIGINAL, page 2 SECOND ORIGINAL, page 3 THIRD ORIGINAL, and page 4 COPY NON-NEGOTIABLE. Extract each field from page 1 (the FIRST ORIGINAL) unless that page does not state it.

Extract these fields:

1. `shipper.name`: the shipper's name as printed.
2. `consignee.name`: the consignee as printed, including a "to the order of" clause if that is how it is written.
3. `notify_party.name`: the notify party, if one is printed.
4. `freight.terms`: the freight payment terms as printed (for example prepaid, collect, or as per charter party).
5. `originals.count`: how many original bills of lading are stated.
6. `quantity.barrels`: the cargo quantity stated in barrels.
7. `quantity.gallons`: the cargo quantity stated in gallons.
8. `quantity.long_tons`: the cargo quantity stated in long tons.
9. `quantity.metric_tons_air`: the cargo quantity stated in metric tons (air).
10. `quantity.cubic_meters`: the cargo quantity stated in cubic meters.
11. `date.clean_on_board`: the clean-on-board date.
12. `date.dated_at`: the date the bill is dated at.
13. `vessel.name`: the vessel's name.
14. `vessel.voyage`: the voyage number.
15. `vessel.flag`: the vessel's flag.
16. `port.loading`: the port of loading.
17. `port.discharge`: the port of discharge, as printed.
18. `cargo.description`: the cargo description (product name).
19. `cargo.packaging`: how the cargo is packaged or shipped (for example in bulk).
20. `vgm`: the verified gross mass, if this document states one.

For each field return one object:
- `name`: the field name exactly as above.
- `status`: `found` if the document states one value; `not_in_document` if it does not state it; `conflict` if it states two or more different values.
- `quote`: for `found`, the shortest exact text from the stated page that states the value, copied character for character (spacing may differ). Otherwise null.
- `page`: the page number of the quote. Otherwise null.
- `value`: a number for quantities and counts; an ISO 8601 date (`YYYY-MM-DD`) for dates; a short case-sensitive string for names and terms, copied from the quote. Null unless `found`.
- `unit`: one of `barrel`, `gallon`, `long_ton`, `metric_ton`, `cubic_meter`, `original`, or null.
- `candidates`: for `conflict`, a list of `{ "quote": ..., "page": ... }`, one per competing value. Otherwise null.

Return only JSON: `{ "fields": [ ... ] }` with all twenty fields in the order above.

Document:
{DOCUMENT}

Run settings: a small open-weight model, 4-bit quantised, run locally on CPU; temperature 0, seed 42, top_k 1, 32,768-token context, 4,096 output tokens, JSON output mode, reasoning mode off. Document text from `pdftotext` 25.03.0 `-layout`, split on form feed. Fields keyed as scans also get a bounding box, but only when the quote matches a premeasured face string for this document.
