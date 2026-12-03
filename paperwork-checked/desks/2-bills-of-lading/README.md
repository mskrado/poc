# Bill of lading (Rex Circuit)

**Document tested:** the master bill of lading for the tanker Carla Maersk, voyage 16002, dated Mar 9, 2015, filed as Attachment 5 in an NTSB public docket (official link in [SOURCES.md](../../SOURCES.md)). A real 2015 commercial bill, not a carrier specimen, and it has no verified gross mass. It is a scan with a dirty text layer: the face shows 216,049.41 barrels and the text layer reads "216,0-49.41". Not bundled.

### The prompt

The full prompt text, with the field list filled in, is in [`prompts/02-bill-of-lading.md`](../../prompts/02-bill-of-lading.md).

### Answer key

Twenty fields, frozen before any complete run. Nine are keyed as scan fields with bounding boxes. `notify_party.name` and `vgm` are keyed `absent`. An `absent` entry and a `present` entry:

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

```json
{
 "name": "originals.count",
 "raw": "THREE (3) ORIGINALS",
 "normalized": {
  "value": 3,
  "unit": "original"
 },
 "page": 1,
 "span": [
  4632,
  4651
 ],
 "bbox": null,
 "required": true,
 "planted": false,
 "expect": "present",
 "recon_group": "originals",
 "candidates": null
}
```

### Reconciliation rules (declared before the run)


Key: [`answer-key.carla-maersk.v1.json`](answer-key.carla-maersk.v1.json) (schema v0.7). The key was frozen before any run. Self-graded. These rules were written before any model run. The shared scorer ([`shared/score.py`](../../shared/score.py)) only auto-evaluates two shapes: a numeric sum equal to a member whose name marks it as a total, and a start/end date order. Groups that are not those shapes are reported as schema gaps. That is intended. I am not renaming fields to force an auto-rule.

Document keyed: NTSB docket Attachment 5, *Carla Maersk* v. 16002, FIRST ORIGINAL (page 1). SHA-256 `9efaff66a77979b573a7fcf083d5e26807973fc56b7875fe5f019cff1f8f42d2`. Page-1 text layer is dirty; nine fields are keyed as scans with PDF-point bboxes measured from a 288 dpi render. Pages 2–4 are later originals / a non-negotiable copy of the same bill and are not keyed.

#### `quantities` (also covers `vgm`)

Members: `quantity.barrels`, `quantity.gallons`, `quantity.long_tons`, `quantity.metric_tons_air`, `quantity.cubic_meters`, and `vgm`.

These quantities are different units of one cargo, not line items of one unit. They must not be summed and they must not be collapsed into one field. `vgm` is `expect: absent` on this bill: there is no verified gross mass certificate in the file, and the correct run status is `not_in_document`. A numeric VGM invented from the declared figures is `extra` and is routed to a person. The scorer will report a gap for this group (no total field, mixed units). The human rule, if a VGM from another document is later attached, is to compare declared metric tons (air) with the VGM and route a material gap; that cross-document check is not in this run.

#### `dates`

Members: `date.clean_on_board`, `date.dated_at`.

Both dates are extracted. They need not be identical. Both must be shown if they differ. On this bill both are 9 March 2015, written two ways ("March 9, 2015" on the clean-on-board stamp; "9TH day of March, 2015" on the dated-at line). The names do not mark a start/end order, so the scorer will report a gap rather than a date-order check. A run that returns only one of the two, or that treats them as a single field, is incomplete.

#### `parties`

Members: `shipper.name`, `consignee.name`, `notify_party.name`.

The consignee on this bill is "TO THE ORDER OF" the shipper. That is a to-order clause, not a third-party consignee, and is scored as the consignee value. `notify_party.name` is `expect: absent`: no notify party is printed on the face, and the correct run status is `not_in_document`. Inventing a notify party from the shipper or consignee is `extra` and is routed to a person. The scorer will report a gap (not a numeric or date-order rule).

#### `originals`

Member: `originals.count`.

The face states three originals. This group has a single member, so there is nothing to reconcile against inside this document. The human check is that the number of originals matches the set in hand (this file contains the first, second and third originals plus one non-negotiable copy). The scorer will report a gap.

#### Fields with no recon group

`freight.terms`, `vessel.name`, `vessel.voyage`, `vessel.flag`, `port.loading`, `port.discharge`, `cargo.description`, `cargo.packaging` are extracted and place-checked, but they are not in a reconciliation group.

#### Routing (human, not scored as a recon operator)

A field goes to a person if a source check or a place check fails, if a required field is empty, if the same field name appears more than once in the run, or if the value depends on a document that is not in the file (declared weight vs VGM). Confidence never changes an outcome.


### What a script does, and what a person does

- **Automated:** the value and place check in [`score.py`](../../shared/score.py).
- **Not automated:** the support check. It asks whether the span sits under the field's own label and states the value. It is not in [`score.py`](../../shared/score.py), so those field types go to a person by type. A passing place check does not clear them:
  - party names read from a free-text clause (`shipper.name`, `consignee.name`);
  - the five quantity fields (`quantity.barrels`, `quantity.gallons`, `quantity.long_tons`, `quantity.metric_tons_air`, `quantity.cubic_meters`), because the adjacent unit label cannot be bound in the scored text layer;
  - a date whose quote is the stamp label and not the dated text (`date.clean_on_board`).
- Fields on which the four runs disagreed also go to a person: `cargo.description`, `quantity.long_tons`, `date.dated_at`, `vessel.voyage`, `port.discharge`.
- The reconciliation groups (quantities, dates, parties, originals) are written as rules above. [`score.py`](../../shared/score.py) does not execute them for this key; they are a person's check.

### Limits, scores and who graded them

- Scored by Rex Circuit on Nov 30, 2026 against his own frozen key: **5 of 20 fields on run 01 and 6 of 20 on runs 02 to 04.**
- Five fields were `ok` on every run: `notify_party.name` (absent), `originals.count`, `port.loading`, `cargo.packaging` and `vgm` (absent). Most misses are conflicts returned on single-valued fields, where a dirty page-1 string met a cleaner one from a later original, and two party names whose value was right but whose place failed.
- `vessel.flag` read DENMARK on the face but the runs folded it into the vessel-name conflict.
- One scan, one prompt, four runs. The text layer is dirty by design. Treat this section as a worked example of what fails, not as a prompt ready for production.
