# Vendor terms into dated obligations (Orion Kade)

**Document tested:** Clear Rate, Business Terms and Conditions V5, effective Feb 9, 2026 (official link in [SOURCES.md](../../SOURCES.md)). Not bundled.

### The prompt

The full prompt text, with the field list filled in, is in [`prompts/01-vendor-terms.md`](../../prompts/01-vendor-terms.md).

### Answer key

Eight fields. Seven are `present`; `service_commencement_date.rule` is keyed `conflict` with five candidates, because the document states the start date by more than one rule, on pages 2 and 3. The key is at v2 (the first version was frozen before any run; v2 changed the conflict key to five places and set `page` to null on absent and conflict fields, and the scoring rule gained quote folding; the score did not change).

### Reconciliation and routing

- `notice_expiry`: the minimum notice days must be at most the maximum notice days, and the maximum must be below the term in months times 30. The notice deadline is the expiry date minus the maximum notice days, and the expiry is the start date plus the term in months. If the start date is not `ok`, the group cannot pass and goes to a person.
- `start_date`: no arithmetic. The key expects a conflict; any single picked value is `wrong_value` and goes to a person.
- Routing follows the shared layer. Any field on which two runs disagree goes to a person.

### What a script does, and what a person does

- **Automated:** the place check and the scoring ([`score.py`](../../shared/score.py)).
- **A person:** the start-date conflict, every field the runs disagreed on, and the arithmetic of the notice window. No script in this pack applies the notice-window arithmetic. A person applies the rule above.

### Limits, scores and who graded them

- Scored by Orion Kade on Nov 30, 2026 against his own key, with the shared scorer: **7 of 8 fields on each of four runs.** The one failing field in every run is the start-date conflict.
- Run 03 was the first run after a model-server restart and returned the start-date rules as three separate `found` entries instead of one `conflict`. Runs 01, 02 and 04 were identical. Determinism across restarts is not established, which is why the repeat-run rule exists.
- One document, one prompt, four runs, a key with no second reader.
