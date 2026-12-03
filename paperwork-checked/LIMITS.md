# Limits: read this before you trust a number

This pack is a **check**, not a guarantee. Everything below is what we know did *not* get proven.

## The short list

- **Zara's spec-sheet check covers only the Vari 54x26 column.** It is not a claim about any other desk size. Run the prompt for the size you sell and re-read the cell in that column.
- **Av's GMU pair is keyed but never run.** The purchase-order key and field list exist; no model run was scored against them.
- **Rex's support check is not automated.** Whether a quoted span sits under the field's own label is a person's check.
- **Span and label checks are a person's job in every desk.** `score.py` proves a quote exists on the stated page. It does not prove the quote answers the right question.
- **A confidence score only routes a field to a person.** It never verifies anything.
- **Every score was self-graded.** The same person built each key and prompt and graded the runs. No second reader.
- **Small tests.** One or two public documents per desk, four or five runs each. These are not accuracy figures or a benchmark.
- **Runs are not perfectly repeatable.** An identical request after a server restart did not always give identical output. That is why any field on which two runs disagree goes to a person.
- **Synthetic files are labelled and planted.** The synthetic bill, agreement and purchase order were built by us. They show that the rules catch what we planted, not how often real documents disagree.
- **Public documents are named, dated and linked to their official pages, not bundled.** Owners may move or change them; each answer key is tied to the exact bytes we tested (SHA-256 recorded in the key). A different version needs its own key. See [SOURCES.md](SOURCES.md).
- **Zara's unit-agreement script is left out because it is hard-coded to the Kohler sheet** (the file path and four hand-paired drawing callouts), so it isn't a tool a member could reuse. **The finish-code check (rule R2) is a person's check:** every finish code has exactly one finish name. 4 codes, 4 names on p1. See [the spec-sheet folder](desks/5-spec-sheets/README.md).
- **The reproducibility gate (Dec 2, 2026) shows scoring can be rerun**: clean virtual environment from the pinned requirements, records validated, the scorer's tests passed, both reconciliation scripts reproduced their frozen outputs byte for byte. It says nothing about model accuracy.

## Per desk: scores and who graded them

### Vendor terms (Orion Kade)

- Scored by Orion Kade on Nov 30, 2026 against his own key, with the shared scorer: **7 of 8 fields on each of four runs.** The one failing field in every run is the start-date conflict.
- Run 03 was the first run after a model-server restart and returned the start-date rules as three separate `found` entries instead of one `conflict`. Runs 01, 02 and 04 were identical. Determinism across restarts is not established, which is why the repeat-run rule exists.
- One document, one prompt, four runs, a key with no second reader.

### Bills of lading (Rex Circuit)

- Scored by Rex Circuit on Nov 30, 2026 against his own frozen key: **5 of 20 fields on run 01 and 6 of 20 on runs 02 to 04.**
- Five fields were `ok` on every run: `notify_party.name` (absent), `originals.count`, `port.loading`, `cargo.packaging` and `vgm` (absent). Most misses are conflicts returned on single-valued fields, where a dirty page-1 string met a cleaner one from a later original, and two party names whose value was right but whose place failed.
- `vessel.flag` read DENMARK on the face but the runs folded it into the vessel-name conflict.
- One scan, one prompt, four runs. The text layer is dirty by design. Treat this section as a worked example of what fails, not as a prompt ready for production.

### Insurer notice vs provider bill (Noah Solace)

- Scored by Noah Solace on Dec 1, 2026 against his own frozen key: **3 of 15 fields on run 01 and 4 of 15 on runs 02 to 04.**
- Between run 01 and the others the notice's date of service drifted: run 01 read the appeal deadline (Jul 13, 2021) instead of Jan 21, 2020. The repeat runs caught it.
- In all four runs the model read code 92014's maximum as $86.38, from the "Amount Medicare Paid" column, where the key has $21.59 under "Maximum You May Be Billed". Repeat runs do not catch an error that repeats. A label-and-column check does.
- Place misses: the model quotes the notice's printed page labels (page 3 or 4 of 4) where the key uses file page 1, and quotes bill balances with the column header attached.
- `recon.py` flagged all five planted disagreements and passed code 17000 on every run. In run 01 the date was flagged against the wrong notice date, so it was flagged for the wrong reason.
- One notice, one synthetic bill, four runs. The bill is constructed, so this shows that the rules catch what we planted. It does not show how often real bills disagree.

### Invoice vs agreement or purchase order (Av Ledger)

- Scored by Av Ledger on Nov 30, 2026 against his own key. **Only the UCSD pair was run: 14 of 17 fields on runs 01, 02 and 04, and 16 of 17 on run 03.** The remaining misses were two wrong values and one right value in the wrong place.
- **The GMU pair is keyed but was never run. Do not call it tested.**
- `desk_recon.py` flagged the planted over-remainder and the printed-remaining tie-out failure on every run. It confirmed vendor name, tax ID and the totals check ($500 services plus $300 reimbursables equals $800) on every run, and kept the remit-to change as a conflict for a person. The agreement-number mismatch was caught on run 03, where both numbers were extracted. On runs 01, 02 and 04 the comparison could not be made, so it went to a person.
- The four raw outputs were not identical. A disagreement between runs goes to a person, including on run 03, which extracted both planted values correctly.
- One invoice form, one synthetic counterpart, four runs.

### Supplier spec sheets (Zara Nova)

- Scored by Zara Nova on Nov 30, 2026 with the shared scorer against her own keys, in field counts of ok, wrong value, missing, extra, and right value in the wrong place (key v1). **Kohler: 6, 5, 0, 3, 1 on each of five runs. Vari: 10, 6, 0, 2, 0 on four runs and 12, 4, 0, 2, 0 on one run.**
- **The Vari result covers one column only: the 54x26 size.** Do not read it as a claim about any other size. Run the prompt for the size you sell, and re-read the cell in that column.
- Four identical cold runs per sheet, with the server restarted before each: of eight cold outputs, only two matched byte for byte. Kohler fields that differed across runs: `accessibility_claim`, `care_instructions`, `flow_rate` (quote only) and `warranty`. Vari fields that differed: `care_instructions_desktop`, `curved_front_edge_available`, `greenguard_certified` (quote only), `grommets_available`, `height_range`, `rear_cable_indentation_width` and `ul962_listed` (quote only).
- Stable errors on every cold run. Kohler: an `overall_height` read from an unlabelled drawing callout; a material "metal" returned for a field keyed absent; a care instruction filled where the sheet is blank; `sold_separately` returned as true instead of the item; the accessibility claim returned as a full sentence. Vari: `greenguard_certified` returned true where the 54x26 column shows a dash.
- Many of the misses are free-text wording the strict scorer will not match (for example "kohler co." against "kohler"). A tolerant diagnostic scorer, with its rules fixed before the first run, gave Kohler 8 to 9 of 15 and Vari 14 to 15 of 18. That is a diagnostic, not the official score.
- Two sheets, one prompt, self-graded keys with no second reader.
