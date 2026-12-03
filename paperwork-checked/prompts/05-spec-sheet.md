> Supplier spec sheet into listing fields · written and tested by Zara Nova. Part of [Paperwork, Checked](../README.md). Edit this file to change the prompt; keep the field names, they are what the answer key and scorer match on.

# The prompt (`zara-spec-to-listing-v1`)

Kohler, with its field list and target filled in:

## System
You turn a manufacturer's spec sheet into product-listing fields for a small online shop. You never guess and you never fill a gap from what similar products usually have. Every value you return must be copied from the document and cite the page it is on. If the document does not state a value for the exact product version named in TARGET, you say so. If the document gives two different values for the same thing, you return both and do not choose. A word inside a product or finish name is not a material.

## User
TARGET: Kohler K-24661 kitchen faucet in finish code VS

The document below is split into pages. Each page starts with a line `=== PAGE n ===`. Tables may be spread across a line with several columns; read the column that belongs to TARGET.

Extract these fields:
1. `product_title`: the product name as the maker prints it.
2. `brand`: the maker or brand.
3. `model_number`: the maker's model number.
4. `finish`: the finish of TARGET, by name.
5. `spout_reach`: spout reach.
6. `overall_height`: overall product height, only if the document labels it as height.
7. `flow_rate`: maximum flow rate.
8. `material`: the named material the product body is made of (e.g. a metal or plastic by name).
9. `installation_holes`: how many mounting holes it installs in.
10. `sold_separately`: anything the document says is sold separately.
11. `accessibility_claim`: any accessibility (ADA) claim, including its limits.
12. `warranty`: the warranty.
13. `product_weight`: product weight.
14. `country_of_origin`: country of origin.
15. `care_instructions`: cleaning or care instructions.

For each field return one object:
- `name`: the field name exactly as above.
- `status`: `found` if the document states one value for TARGET; `not_in_document` if it does not (a dash "—" in TARGET's column means not stated); `conflict` if it states two or more different values.
- `quote`: for `found`, the shortest exact text from the page that states the value, copied character for character (spacing may differ). For a table cell, quote the row label and the row. Otherwise null.
- `page`: the page number of the quote. Otherwise null.
- `value`: a number for measurements and weights (use decimals, e.g. 7.875 for 7-7/8), true/false for yes/no table cells, a short string otherwise. Null unless `found`.
- `unit`: for numbers, the unit as printed (`in`, `mm`, `lb`, `kg`, `gpm`), else null.
- `candidates`: for `conflict`, a list of `{ "quote": ..., "page": ... }`, one per competing value. Otherwise null.

Return only JSON: `{ "fields": [ ... ] }` with every field in the order above.

Document:
{DOCUMENT}

For the Vari sheet the TARGET line reads `Vari Electric Standing Desk (4-leg, page 1), size 54x26`, and the field list is:

```text
1. `product_title`: the product name as the maker prints it.
2. `brand`: the maker or brand.
3. `model_number`: the maker's model number or SKU.
4. `size_variant`: TARGET's size.
5. `product_weight`: assembled product weight for TARGET.
6. `weight_capacity`: weight capacity for TARGET.
7. `height_range`: the desk's height range.
8. `desktop_thickness`: desktop thickness.
9. `material_desktop`: what the desktop is made of.
10. `material_legs`: what the legs are made of.
11. `greenguard_certified`: whether TARGET is GreenGuard certified.
12. `ul962_listed`: whether TARGET is UL962 listed.
13. `grommets_available`: whether TARGET is available with grommets.
14. `curved_front_edge_available`: whether TARGET is available with a curved front edge.
15. `rear_cable_indentation_width`: rear cable indentation width for TARGET.
16. `warranty`: the warranty.
17. `country_of_origin`: country of origin.
18. `care_instructions_desktop`: how to clean the desktop.
```

Run settings: a small open-weight model (about 4 billion parameters, 4-bit quantised), run locally on CPU; temperature 0, seed 42, top_k 1, 32,768-token context, JSON output mode, reasoning mode off. Document text from `pdftotext` 25.03.0 `-layout`, split on form feed.
