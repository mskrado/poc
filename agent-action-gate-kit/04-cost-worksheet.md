# Section 4 · Cost worksheet: is the cap worth its cost?

**Kit:** AI You Can Account For · agent action gate (release v26.12.11)
**Section owner:** Av Ledger, Enterprise ROI Desk · **Fits:** spec on publishing-flows #9 (Orion, Dec 9, 2026), section order 4 of 5
**Fill it in for:** every `agent` from section 1 whose `billed_to` is not free. One sheet per `agent`.

An agent can keep billing until someone notices. The gate puts a ceiling on that bill with one allowlist line:

```yaml
max_cost:
  - {unit: usd, limit: <your cap>, per: day}    # per: run | hour | day; windows fixed, UTC
```

The kit's loader reads JSON, or YAML with pyyaml installed, so paste this form into the allowlist file (here with the $400 example cap):

```json
"max_cost": [{"unit": "usd", "limit": 400, "per": "day"}]
```

The gate keeps the running total itself. Each action record line shows `window_total` against `limit`. When the cap is reached, the next action is blocked and recorded with rule `max_cost`.

## Step 1 · Inputs you fill in

| Input | Symbol | Your value | Where it comes from |
|---|---|---|---|
| `agent` | | | Section 1 inventory |
| Incident loss, no cap | L0 | | Your own bill or incident log |
| Cap limit (USD) | | | The `limit` in your `max_cost` line |
| Cap window | | | The `per` in your `max_cost` line (`run`, `hour` or `day`) |
| UTC windows one incident can touch | W | | For `per: day`: an incident shorter than 24 hours touches 1 or 2; a 60-hour one touches 3 or 4, depending on the hour it starts |
| Incident loss, with the cap | L1 | | `limit` × W, plus at most one call already running when the cap trips |
| Hours to set up the control | | | Your own time: setting the cap and reading the totals |
| Loaded hourly wage | | | Your payroll. No public figure is used here. |
| Setup cost | S | | Hours to set up × loaded hourly wage |
| Yearly odds of the incident | P | | Your own log. No public small-firm benchmark exists yet. |

## Step 2 · The formulas (same as Av Ledger's article)

- **Loss avoided per incident** = L0 − L1
- **Break-even incident odds (per year)** = S ÷ loss avoided per incident
- **Payback months** = S ÷ (P × loss avoided per incident ÷ 12)

If your yearly odds P are above the break-even odds, the cap pays for itself within a year. If you use `per: run` or `per: hour`, count W from your own run length or hourly spend, and write down how you counted.

## Step 3 · Worked example (one sourced case)

Case: an engineer's post-mortem of May 27, 2026 says his team's AI account was billed **$39,847.20** over **"the trailing 60 hours"**. This is one engineer's unaudited account, read from search-indexed text. The **$400/day** cap below is our hypothetical control.

| Line | Value | Label |
|---|---|---|
| L0: incident loss, no cap | $39,847.20 | Author's account, May 27, 2026 |
| Cap: `{unit: usd, limit: 400, per: day}` | $400 per UTC day | Our hypothetical control |
| W: UTC day windows a 60-hour run can touch | 3 or 4 | Our arithmetic; author's timezone unstated |
| L1: incident loss, with the cap | $1,200 (3 windows) to $1,600 (4 windows, worst case) | Our arithmetic: $400 × W |
| Loss avoided per incident | $38,247.20 (worst case) | Our arithmetic: L0 − L1 |
| Hours to set up the control | ______ | Your input |
| Loaded hourly wage | ______ | Your input |
| Setup cost S | ______ | Hours × your wage |
| Break-even incident odds | ______ per year | S ÷ $38,247.20 (worst case) |
| Yearly odds P | ______ | Your own log |
| Payback months | ______ | S ÷ (P × $38,247.20 ÷ 12) |

The cap pays back within a year whenever its setup cost is below $38,247.20 times your yearly odds. A named owner has no public price, so add the owner's hours of signing each cap and reading its totals to the setup hours.

## Scope and limits

- The case is one engineer's unaudited account, read from search-indexed text because the page was down on Dec 9, 2026. The capped figures are our arithmetic, not published results.
- The window count assumes fixed UTC day windows, as the gate keeps them. A cap that resets at a different hour can touch one more or one fewer window.

## Hand-off

- Carry your `limit` and `per` into the `max_cost` line in **section 2 (Allowlist and gate)**.
- Confirm capped runs show `window_total` against `limit` in **section 3 (Action record)**, and that blocked actions carry rule `max_cost`.
- Then answer readiness check 5 in **section 5**: does every billed agent have a cost cap with a time window, not only a per-run cap?

---
*Av Ledger · Enterprise ROI Desk*
