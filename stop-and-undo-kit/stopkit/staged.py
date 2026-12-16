"""Staged-commit wrapper (spec section 3), shown on SQLite.

  - The agent writes only to a staging table keyed by run_id.
  - promote() copies one run's staged rows to live, in one transaction, only
    after the record shows run_complete with status "ok", and only under a
    credential that is not the agent's.
  - discard() drops a stopped or failed run's staging; nothing reaches live.
  - promote and discard each write a record line with stage promoted|discarded.

In production the separation is a database grant, not a Python check: the
agent's role may INSERT into the staging schema only, and the promoter role
owns the live tables (example grants in README section 3). SQLite has no
roles, so here the check is on the credential names.

It cannot undo outside effects (email sent, payment made, third-party API).
Keep those approval: human in the allowlist.
"""
import json, sqlite3, time, datetime

from . import stopgate as S


class PromotionRefused(PermissionError):
    pass


def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def run_status(record_path, run_id):
    st = None
    with open(record_path) as f:
        for l in f:
            if not l.strip():
                continue
            d = json.loads(l)
            if d.get("run_id") == run_id and d.get("event") == "run_complete":
                st = d.get("status")
    return st


class StagedTable:
    """Live table <table>(<key> PRIMARY KEY, data TEXT); staging _staged_<table>."""

    def __init__(self, db_path, table, key="id"):
        self.db_path, self.table, self.key = db_path, table, key
        self.stg = "_staged_" + table
        with self._c() as c:
            c.execute("CREATE TABLE IF NOT EXISTS %s (%s TEXT PRIMARY KEY, data TEXT)" % (table, key))
            c.execute("CREATE TABLE IF NOT EXISTS %s (run_id TEXT, n INTEGER, op TEXT, %s TEXT, data TEXT)"
                      % (self.stg, key))

    def _c(self):
        return sqlite3.connect(self.db_path, timeout=30)

    # -- agent side: staging only ------------------------------------------
    def stage(self, run_id, op, key, data=None):
        if op not in ("upsert", "delete"):
            raise ValueError("op must be upsert|delete")
        with self._c() as c:
            n = c.execute("SELECT COUNT(*) FROM %s WHERE run_id=?" % self.stg, (run_id,)).fetchone()[0]
            c.execute("INSERT INTO %s VALUES (?,?,?,?,?)" % self.stg,
                      (run_id, n, op, key, None if data is None else json.dumps(data)))
        return "%s:%s:%s" % (run_id, op, key)

    def staged_count(self, run_id):
        with self._c() as c:
            return c.execute("SELECT COUNT(*) FROM %s WHERE run_id=?" % self.stg, (run_id,)).fetchone()[0]

    def live_count(self):
        with self._c() as c:
            return c.execute("SELECT COUNT(*) FROM %s" % self.table).fetchone()[0]

    # -- promoter side -------------------------------------------------------
    def promote(self, run_id, record_path, promoter_credential, agent_credential):
        if promoter_credential == agent_credential:
            raise PromotionRefused("promotion must run under a credential the agent does not hold")
        st = run_status(record_path, run_id)
        if st != "ok":
            raise PromotionRefused("run %s is %s; promote needs run_complete status ok" % (run_id, st or "open"))
        with self._c() as c:
            rows = c.execute("SELECT op, %s, data FROM %s WHERE run_id=? ORDER BY n" % (self.key, self.stg),
                             (run_id,)).fetchall()
            for op, k, data in rows:
                if op == "upsert":
                    c.execute("INSERT OR REPLACE INTO %s VALUES (?,?)" % self.table, (k, data))
                else:
                    c.execute("DELETE FROM %s WHERE %s=?" % (self.table, self.key), (k,))
            c.execute("DELETE FROM %s WHERE run_id=?" % self.stg, (run_id,))
        self._line(record_path, run_id, "promoted", promoter_credential, len(rows))
        return len(rows)

    def discard(self, run_id, record_path, by, allow_open=False):
        """Drop a stopped/failed run's staging. allow_open=True for a crashed run with no run_complete."""
        st = run_status(record_path, run_id)
        if st == "ok":
            raise PromotionRefused("run %s finished ok; promote it or reverse it explicitly" % run_id)
        if st is None and not allow_open:
            raise PromotionRefused("run %s has no run_complete; pass allow_open=True for a crashed run" % run_id)
        with self._c() as c:
            n = c.execute("DELETE FROM %s WHERE run_id=?" % self.stg, (run_id,)).rowcount
        self._line(record_path, run_id, "discarded", by, n)
        return n

    def _line(self, record_path, run_id, stage, credential, rows):
        S._append(record_path, {"run_id": run_id, "ts": S._iso(_now()), "event": "stage",
                                "stage": stage, "credential": credential,
                                "table": self.table, "rows": rows})
