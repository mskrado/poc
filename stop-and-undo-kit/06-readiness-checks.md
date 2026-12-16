# 6. Readiness checks (yes or no, testable this week)

Score them from your own record with `readiness.py`. Checks 2, 3, 4, 6 and 7 come from the record; 1 and 5 are your answers. No evidence counts as no.

1. Can one call stop a single agent without changing anyone's password?
2. Does the gate deny and record every action after revocation?
3. Does every run open with a `run_open` line and close with a `run_complete` line that only the gate can write?
4. Can one query list every write from a run that didn't finish `ok`?
5. Do the agent's writes land in staging, with promotion under a credential the agent doesn't hold?
6. Is a dry-run delete of your backup with the agent's credential denied?
7. Have you restored one table from that copy this quarter and timed it?

## The timed stop drill
Record: `drill_id`, `revoke_requested_at`, `revoke_effective_at` (the first `revoked` deny line), `last_allowed_write_at`, `run_closed_at`, `orphan_writes`, `restored_rows`, `restore_seconds`. Run it on synthetic data first (`drill/stop_drill.py`). When you run it against your own stack, use a copy of your environment, a named operator, and write down who pressed stop and when.
