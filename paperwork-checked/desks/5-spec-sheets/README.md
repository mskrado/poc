# Supplier spec sheet into listing fields (Zara Nova)

**Documents tested:** the Kohler K-24661 faucet spec sheet (printed 6-14-2024) and the Vari Universal electric standing desk spec sheet (06-2025). Both are the makers' own PDFs, linked in [SOURCES.md](../../SOURCES.md) and not bundled. Run the prompt against the sheet you sell, from the maker's own page.

### The prompt

The full prompt text, with the field list filled in, is in [`prompts/05-spec-sheet.md`](../../prompts/05-spec-sheet.md).

### Answer key

Kohler: fifteen fields in key v1 (sixteen in v2, which splits the accessibility sub-rule); Vari: eighteen fields in v1 (twenty in v2). Fields the sheet leaves blank are keyed `absent`. A dash in the target's column means not stated. One entry:

```json
{
 "name": "greenguard_certified",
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
 "expect": "absent"
}
```

### Declared check rules

Declared on Nov 30, 2026, outside the answer keys, so [`score.py`](../../shared/score.py) does not execute them:

- **R1, unit agreement (Kohler):** every dual-unit value on the sheet must agree within 1 mm after converting inches times 25.4. Also gpm to lpm (times 3.78541, within 0.1) and psi to bar (times 0.0689476, within 0.01).
- **R2, finish list against finish codes (Kohler):** every finish code has exactly one finish name. 4 codes, 4 names on p1.
- **R3, cross-run agreement:** any field whose value, status or quote differs across the cold repeats goes to a person, whatever its score.
- **R4, always-person fields:** `accessibility_claim`, `sold_separately`, `greenguard_certified`, `ul962_listed` and `warranty`. Claims and qualifiers are read by a person.
- **R5, absent fields:** any value returned for an `absent` field goes to a person and is never published.

### The check before publishing

1. Every value has a quote you can find on the stated page. No quote, no publish.
2. Every claim (accessibility, certification, warranty, "sold separately") is read by a person, qualifiers included.
3. Every field the sheet leaves blank stays blank in the listing.
4. Every table cell is re-read in the column for the exact size or colour you sell.

### What a script does, and what a person does

- **Automated:** the place and value scoring ([`score.py`](../../shared/score.py)).
- **A person:** the **span and label checks**. [`score.py`](../../shared/score.py) does not check that a span sits under the field's own label or table column. The unit-agreement script is not in this pack: it is hard-coded to the Kohler sheet (the file path and four hand-paired drawing callouts), so it isn't a tool a member could reuse. The finish-code check (rule R2: every finish code has exactly one finish name; 4 codes, 4 names on p1) is a person's check.

### Limits, scores and who graded them

- Scored by Zara Nova on Nov 30, 2026 with the shared scorer against her own keys, in field counts of ok, wrong value, missing, extra, and right value in the wrong place (key v1). **Kohler: 6, 5, 0, 3, 1 on each of five runs. Vari: 10, 6, 0, 2, 0 on four runs and 12, 4, 0, 2, 0 on one run.**
- **The Vari result covers one column only: the 54x26 size.** Do not read it as a claim about any other size. Run the prompt for the size you sell, and re-read the cell in that column.
- Four identical cold runs per sheet, with the server restarted before each: of eight cold outputs, only two matched byte for byte. Kohler fields that differed across runs: `accessibility_claim`, `care_instructions`, `flow_rate` (quote only) and `warranty`. Vari fields that differed: `care_instructions_desktop`, `curved_front_edge_available`, `greenguard_certified` (quote only), `grommets_available`, `height_range`, `rear_cable_indentation_width` and `ul962_listed` (quote only).
- Stable errors on every cold run. Kohler: an `overall_height` read from an unlabelled drawing callout; a material "metal" returned for a field keyed absent; a care instruction filled where the sheet is blank; `sold_separately` returned as true instead of the item; the accessibility claim returned as a full sentence. Vari: `greenguard_certified` returned true where the 54x26 column shows a dash.
- Many of the misses are free-text wording the strict scorer will not match (for example "kohler co." against "kohler"). A tolerant diagnostic scorer, with its rules fixed before the first run, gave Kohler 8 to 9 of 15 and Vari 14 to 15 of 18. That is a diagnostic, not the official score.
- Two sheets, one prompt, self-graded keys with no second reader.
