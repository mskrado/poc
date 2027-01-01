# Limits, Plainly

- **Starting defaults, not a benchmark:** The picker cutoffs (Ship in Jan at total 20 or more with reversibility and handoff clarity of at least 4; Skip for now at reversibility 2 or less or total 12 or less), the payback override cutoffs (Keep at 0.10 or less, Stop at 0.25 or more) and the 0.80 low-confidence threshold are configurable starting defaults. They are not published benchmarks.
- **Example data only:** Every row in `candidates.csv`, `sample_week.csv`, the seeded handoff cases and the five profiles is labelled `example`. The numbers are illustrative and were written to show each verdict. They are not measured results from any team.
- **Projections are scaled:** The 30-day figures multiply a 5-day log by 6. They assume the logged week is typical and ignore ramp-up, seasonality and holidays.
- **Hours and money stay apart:** Hours saved and `net_contribution` are reported separately and never added into one payback number. The labour value of hours saved is shown for context only.
- **Tool spend alone does not block Keep:** When a workflow records no incremental revenue, a negative `net_contribution` comes only from tool spend. It is shown, but the verdict then rests on hours saved, override rate and rework. When a workflow records incremental revenue and `net_contribution` is negative, the verdict is Tune at best.
- **Self-written fixtures:** I wrote the scoring rules and the seeded cases, so 40 of 40 passing tests show the code follows this spec deterministically. They do not show the thresholds fit your team.
- **The checker routes, people decide:** `check_handoff.py` checks the fields it is given. It cannot tell whether a confidence value or a "live record found" flag is right.
- **Offline and stdlib only:** No network calls, no API keys, no third-party packages.
