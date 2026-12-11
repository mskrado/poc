# Agent action gate: members' kit (release v26.12.11)

One free tool, five sections, in the order the Day 1 spec sets. Runs on standard library Python 3. Optional: `pyyaml` for YAML allowlists, `matplotlib` for the chart.

## 1. Inventory
See `01-inventory-checklist.md` (Zara Nova). A tool that isn't listed can't get a scoped credential.

## 2. Allowlist and gate
- `gate/gate.py`: `Gate(allowlist, record_path, run_id, task_id, approver, state_path)`.
  `check()` decides before an action runs; `act()` runs check, the action, then writes the record line.
- Allowlist fields follow the spec: `agent`, `credential`, `version`, `default: deny`,
  `actions[{id, tool, method, target, approval, max_calls}]`, `max_cost[{unit, limit, per}]`.
  Allowlists load from JSON (standard library) or YAML (needs pyyaml)
- Targets: exact, or one trailing `*` prefix. No regex. A host never takes a wildcard (rejected at load).
- `max_cost` / `max_calls`: fixed UTC windows (`run`, `hour`, `day`); the gate keeps the running totals
  (persist them with `state_path`). A reached cap blocks the next action, records rule `max_cost`/`max_calls`, and calls `alert`.
- `approval: human`: needs a named approver from the `approver` callback; no answer means deny.
- The gate checks WHICH actions run. It never checks whether an allowed action's output is right.

## 3. Action record
Append-only JSONL, one line per attempted action, denied ones included. Fields, in order:
`run_id, seq, ts, agent, credential, allowlist_version, asked{task_id, step}, action{tool, method, target},
decision (allow|deny|pending), rule (action id | default_deny | max_cost | max_calls), approved_by, approved_at,
cost{unit, used, window_total, limit, per}, result`.
With several caps, the line logs the cap closest to its limit (or the one that tripped).

## 4. Cost worksheet
See `04-cost-worksheet.md` (Av Ledger). The cost per incident and the payback on a cap.

## 5. Readiness checks and drift checker
Readiness checks (yes/no, from the spec):
1. Does each agent run under its own credential, never a person's login?
2. Is that credential scoped to no more than its allowlist?
3. Is default deny on?
4. Does every attempted action, including the denied ones, land in the record?
5. Does every billed agent have a cost cap with a time window, not only a per-run cap?
6. Does every write in the record name its approver?
7. Can you revoke one agent without changing anyone's password?

Drift checker: `drift_checker.py` reruns a frozen automation on changed input and flags outputs that
break invariants (row count vs baseline, per-id amounts vs input, currency field, non-null keys,
totals vs ledger rows) while no error was raised.

## Test data and results
- `jobs/`: three synthetic small-shop jobs (invoice reminder, stock reorder, order-to-ledger),
  drift variants and reference implementations. All data is invented.
- `results.csv`, `SCORES.md`, `ENV.md`: the author's own test, graded by the author.
- Tests: `python3 -m unittest discover -s tests` (19 tests: 19 pass with pyyaml; 18 pass and 1 skipped without it; checked in a fresh venv, same machine, Python 3.13.5, Dec 10 2026)
- Reproduce the graded results: `cd run && python3 run_all.py && python3 scores.py` (details in `ENV.md`). Gate, drift checker, tests and `run_all.py` run on the standard library (pyyaml optional, for YAML allowlists and their one test); `scores.py` needs `pip install matplotlib==3.11.2` for the chart.
