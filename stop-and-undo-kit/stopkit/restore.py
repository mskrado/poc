"""Restore copy out of the agent's reach (spec section 4).

check_backup_unreachable(): run a delete/dry-run/simulate command against the
backup copy WITH THE AGENT'S CREDENTIAL. Pass only when the provider answers
with an explicit denial. The result goes into the record as a restore_check line.

  denied        -> passed  (AccessDenied, UnauthorizedOperation, explicitDeny, implicitDeny, ...)
  allowed       -> FAILED  (exit 0, DryRunOperation, "allowed" from a policy simulator)
  inconclusive  -> FAILED  (any other error: network, typo, missing profile)

restore_table(): restore ONE table from the copy, time it, count rows, record it.
The SQLite version here drives the drill; for a real database, wrap your own
restore command with time_restore().
"""
import json, re, sqlite3, subprocess, time, datetime

from . import stopgate as S

DENY = re.compile(r"AccessDenied|UnauthorizedOperation|UnauthorizedAccess|not authorized|"
                  r"explicitDeny|implicitDeny|PERMISSION_DENIED|Forbidden|AuthorizationFailed|"
                  r"AccessDeniedException", re.I)
ALLOW = re.compile(r"DryRunOperation|\"EvalDecision\":\s*\"allowed\"|\ballowed\b", re.I)


def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def classify(exit_code, output):
    if DENY.search(output or ""):
        return "denied"
    if exit_code == 0 or ALLOW.search(output or ""):
        return "allowed"
    return "inconclusive"


def check_backup_unreachable(cmd, record_path, agent, credential, target, env=None, timeout=120):
    """cmd: list of args, run without a shell, using the agent's credential via env."""
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=timeout)
        code, out = p.returncode, (p.stdout or "") + (p.stderr or "")
    except (OSError, subprocess.TimeoutExpired) as e:
        code, out = -1, type(e).__name__
    verdict = classify(code, out)
    line = {"ts": S._iso(_now()), "event": "restore_check", "agent": agent, "credential": credential,
            "target": target, "verdict": verdict, "passed": verdict == "denied",
            "exit_code": code, "evidence": out.strip()[:300], "seconds": round(time.monotonic() - t0, 3)}
    S._append(record_path, line)
    return line


def time_restore(fn, record_path, table, source):
    """fn() restores one table and returns the row count it brought back."""
    t0 = time.monotonic()
    rows = fn()
    secs = round(time.monotonic() - t0, 3)
    line = {"ts": S._iso(_now()), "event": "restore_drill", "table": table, "source": source,
            "restored_rows": rows, "restore_seconds": secs}
    S._append(record_path, line)
    return line


def restore_table_sqlite(copy_db, live_db, table, record_path):
    """Replace one table in live_db with its copy from copy_db (a separate file/account)."""
    def _do():
        c = sqlite3.connect(live_db)
        try:
            c.execute("ATTACH DATABASE ? AS cp", (copy_db,))
            ddl = c.execute("SELECT sql FROM cp.sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
            if not ddl:
                raise LookupError("table %s not in the copy" % table)
            with c:
                c.execute("DROP TABLE IF EXISTS main.%s" % table)
                c.execute(ddl[0])
                c.execute("INSERT INTO main.%s SELECT * FROM cp.%s" % (table, table))
            n = c.execute("SELECT COUNT(*) FROM main.%s" % table).fetchone()[0]
            c.execute("DETACH DATABASE cp")
            return n
        finally:
            c.close()
    return time_restore(_do, record_path, table, copy_db)
