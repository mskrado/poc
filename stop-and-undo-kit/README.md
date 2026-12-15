# Stop-and-undo kit: members' kit (release v26.12.17)

One free tool for publishing flow #10 ("AI you can stop and undo"). It sits on top of the #9 Agent Action Gate Kit and keeps that kit's allowlist and action record as they are (`gate/gate.py` is an unchanged copy, and a test checks that). It adds three controls and a drill:

- **Stop:** one call revokes one agent at the gate. Every action after that is denied with rule `revoked` and leaves a line, and the agent's open runs are closed as `stopped`. Nobody's password, session or other agents are touched.
- **See what it changed:** every run opens with `run_open` and closes with `run_complete`, and one query lists every write from a run that didn't finish `ok`.
- **Undo:** the agent writes to staging and a separate credential promotes, and a restore copy sits where the agent's credential has no role.

Runs on Python 3 standard library (checked on Python 3.13.5). `jq` is optional (for the jq form of the orphan query). `pyyaml` is optional; the kit reads the revocation file's YAML shape without it.

## Step by step

**Step 1. Get the files.** Clone the repo and `cd stop-and-undo-kit`.

**Step 2. Run the tests.**
```bash
python3 -m unittest discover -s tests
```
Expected: 26 tests, all passing (the jq test skips if jq isn't installed, and the gate-copy test skips if the kit is copied away from `agent-action-gate-kit/`).

**Step 3. Run the timed stop drill on synthetic data.**
```bash
python3 drill/stop_drill.py --out /tmp/stop-drill
```
It builds an invented course database (5,000 submissions, all marked SYNTHETIC), keeps a copy in a separate `restore-account/` folder, starts an agent that archives last term's submissions into staging, revokes it after 25 writes, lists the orphans, discards the staging, checks the copy is out of reach and restores one table. It writes `drill.json` with the spec fields: `drill_id`, `revoke_requested_at`, `revoke_effective_at`, `last_allowed_write_at`, `run_closed_at`, `orphan_writes`, `restored_rows`, `restore_seconds`.

**Step 4. Read the readiness checks against the drill's record.**
```bash
echo '{"1": true, "5": true}' > /tmp/answers.json   # your honest answers to checks 1 and 5
python3 readiness.py --record /tmp/stop-drill/actions.jsonl --revocations /tmp/stop-drill/revocations.yaml --answers /tmp/answers.json
```

**Step 5. Wire it into your own agent.** Replace `Gate` with `StopGate` (section 1), call `open_run()` and `close_run()` (section 2), point writes at a staging table (section 3), and run the restore check with the agent's real credential (section 4).

**Step 6. A person decides.** The checks tell you what your record shows. Whether a stopped run is undone, and whether staging is promoted, stays with a named person.

## 1. Revoke at the gate
`stopkit/stopgate.py`: `StopGate(allowlist, record_path, revocations_path, staged=False, run_id=..., task_id=...)`.
- The gate reads the revocation list before every action, with no cache. A revoked agent's actions get `decision: deny`, `rule: revoked`, one line each.
- `revoke(agent, by, reason, revocations_path, record_paths)` appends to the list, then writes `run_complete` with `status: stopped` for each open run of that agent. It touches no person's password or session and no other agent.
- The list (`examples/revocations.yaml`) must live where the agent's credential can't write: a file owned by the operator, or a table the agent's role can only read.
- The gate can't recall an action already in flight. Its result line is written when it returns, after the `run_complete` line, and the orphan query lists it.

## 2. Run open and close lines, and the orphan query
Lines added to #9's append-only JSONL (format examples, not data):
```json
{"run_id":"r-0193","seq":0,"ts":"2026-12-15T19:38:02Z","event":"run_open","agent":"course-sync","credential":"svc-course-sync","allowlist_version":4,"asked":{"task_id":"t-91","step":"archive last term's submissions"}}
{"run_id":"r-0193","seq":57,"ts":"2026-12-15T19:40:00Z","event":"run_complete","status":"stopped","last_seq":56,"stopped_by":"j.doe"}
```
- `status` is `ok`, `failed` or `stopped`. Only the gate writes `run_complete`, once per run. A later `close_run("ok")` after a stop returns `stopped` and writes nothing.
- A run is orphaned when it has `run_open` and no `run_complete` with `status: ok`.
- Orphan query, jq: `jq -c -s -f orphans.jq actions.jsonl`. Python: `python3 -m stopkit.orphans actions.jsonl`. Both return every allowed, non-GET action in an orphaned run whose result was `ok`, 2xx, or never came back.
- One change from the spec's one-liner: #9's gate records `result.status` as `"ok"`, and jq sorts strings above numbers, so `< 300` alone would miss every #9 write. The kit's query accepts `"ok"` and 200–299.
- Seqs come from a locked sidecar file (`<record>.runs.json`), so a revoke from another process never reuses a seq the live gate already handed out.

## 3. Staged-commit wrapper
`stopkit/staged.py`, `StagedTable(db_path, table)` (SQLite, for the drill and tests).
- The agent writes only to `_staged_<table>`, keyed by `run_id`. Allowed lines carry `stage: staged`.
- `promote(run_id, record, promoter_credential, agent_credential)` runs only after `run_complete` with `status: ok`, only under a different credential, in one transaction, and writes a `stage: promoted` line.
- `discard(run_id, record, by)` drops a stopped or failed run's staging and writes `stage: discarded`. A crashed run with no `run_complete` needs `allow_open=True`.
- On a real database the separation is a grant. Example for PostgreSQL, adapt it to yours:
```sql
GRANT USAGE ON SCHEMA staging TO svc_course_sync;
GRANT INSERT, SELECT ON ALL TABLES IN SCHEMA staging TO svc_course_sync;
-- no grant on schema live to svc_course_sync; svc_promoter owns live
```
- It can't undo outside effects (an email sent, a payment made, a third-party API call). Keep those `approval: human` in the allowlist.

## 4. Restore copy out of the agent's reach
`stopkit/restore.py`.
- Keep at least one copy in a separate account or project where the agent's credential has no role.
- `check_backup_unreachable(cmd, record, agent, credential, target, env=...)` runs a delete, dry-run or policy-simulation command **with the agent's credential** and passes only on an explicit denial. `DryRunOperation` or an `allowed` simulator verdict fails, and so does any other error (a typo is not a denial). The verdict goes into the record as a `restore_check` line.
- `restore_table_sqlite()` / `time_restore(fn, ...)` restore one table on its own and record `restored_rows` and `restore_seconds` as a `restore_drill` line.
- Provider command examples, not run by the author against a real account: `examples/restore-check-examples.md`.

## 5. Rollback cost worksheet (Av Ledger)
See `05-rollback-cost-worksheet.md` (Av Ledger), with the spreadsheet `05-rollback-cost-worksheet.xlsx` and the CSV template `05-rollback-cost-worksheet.csv`.

## 6. Timed stop drill and readiness checks
- Drill: `drill/stop_drill.py` (Step 3). Synthetic data only.
- Checklist: `06-readiness-checks.md`; scored from your record by `readiness.py` (Step 4).

## Worked example (from one drill run on the author's box, synthetic data)
The drill stopped the agent after 25 staged writes. The orphan query listed those 25 writes, the stopped run's 25 staged rows were discarded, and the live submissions table was unchanged. The restore check used a synthetic stand-in command that returns AccessDenied, and the one-table restore brought back all 5,000 synthetic rows. The timings in `drill.json` are milliseconds because everything runs in one process on one machine; they say nothing about how long a revoke takes in your stack.

See `LIMITS.md` and `SOURCES.md`.
