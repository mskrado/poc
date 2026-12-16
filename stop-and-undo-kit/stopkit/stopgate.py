"""Revoke at the gate, plus run_open / run_complete lines (spec sections 1 and 2).

StopGate extends the #9 Gate (gate/gate.py, an unchanged copy) without
changing its allowlist or its action-record fields. It adds:
  - a revocation check before every action: rule "revoked", one deny line each
  - run_open (seq 0) and run_complete lines; only the gate writes run_complete
  - revoke(): appends to the revocation list and closes every open run of that
    agent with status "stopped". It never touches a person's password,
    session, or any other agent.
  - an optional stage field ("staged") on allowed lines, for the staged-commit wrapper

Sequence numbers come from a small sidecar file (<record>.runs.json) under a
file lock, so a revoke issued from another process never reuses a seq that a
live gate has already handed to an in-flight action.
The gate cannot recall an action that is already in flight; its result line
is written when it comes back, after the run_complete line.
"""
import datetime, fcntl, json, os, sys
from contextlib import contextmanager

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gate"))
import gate as G  # noqa: E402  (the #9 gate, unchanged)
from . import revocations as R  # noqa: E402

STATUSES = ("ok", "failed", "stopped")


def _utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


_iso = G._iso  # same second-precision UTC format as the #9 record


@contextmanager
def _runs(record_path):
    """Locked read-modify-write of the run sidecar."""
    path = record_path + ".runs.json"
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o640)
    with os.fdopen(fd, "r+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        txt = f.read()
        runs = json.loads(txt) if txt.strip() else {}
        yield runs
        f.seek(0)
        f.truncate()
        json.dump(runs, f)
        f.flush()
        fcntl.flock(f, fcntl.LOCK_UN)


def _append(record_path, line):
    with open(record_path, "a") as f:
        f.write(json.dumps(line) + "\n")


class _Seq:
    def __init__(self, gate):
        self.g = gate

    def __iter__(self):
        return self

    def __next__(self):
        with _runs(self.g.record_path) as runs:
            r = runs.setdefault(self.g.run_id, {"agent": self.g.al["agent"], "last": 0, "status": None})
            r["last"] += 1
            return r["last"]


class StopGate(G.Gate):
    def __init__(self, allowlist, record_path, revocations_path, staged=False, **kw):
        super().__init__(allowlist, record_path, **kw)
        self.revocations_path = revocations_path
        self.staged = staged
        self._seq = _Seq(self)

    # -- run lines ------------------------------------------------------
    def open_run(self, step=None):
        """Write run_open (seq 0). Refuses, with a deny line, if the agent is revoked."""
        rev = R.find(self.revocations_path, self.al["agent"])
        if rev:
            line = self._base_line("gate", "run_open", self.run_id, step)
            self._deny(line, "revoked")
            raise G.Denied(line)
        with _runs(self.record_path) as runs:
            if self.run_id in runs:
                raise ValueError("run already opened: %s" % self.run_id)
            runs[self.run_id] = {"agent": self.al["agent"], "last": 0, "status": None}
        _append(self.record_path, {
            "run_id": self.run_id, "seq": 0, "ts": _iso(self.clock()), "event": "run_open",
            "agent": self.al["agent"], "credential": self.al["credential"],
            "allowlist_version": self.al["version"],
            "asked": {"task_id": self.task_id, "step": step}})

    def close_run(self, status, stopped_by=None):
        """Write run_complete once. Returns the status actually recorded
        (a revoke may already have closed the run as stopped)."""
        if status not in STATUSES:
            raise ValueError("status must be one of %s" % (STATUSES,))
        with _runs(self.record_path) as runs:
            r = runs.get(self.run_id)
            if r is None:
                raise ValueError("run was never opened: %s" % self.run_id)
            if r["status"]:
                return r["status"]
            seq = r["last"] + 1
            r["last"], r["status"] = seq, status
            line = {"run_id": self.run_id, "seq": seq, "ts": _iso(self.clock()),
                    "event": "run_complete", "status": status, "last_seq": seq - 1}
            if status == "stopped":
                line["stopped_by"] = stopped_by
            _append(self.record_path, line)
        return status

    # -- the check ------------------------------------------------------
    def _base_line(self, tool, method, target, step):
        now = self.clock()
        return {
            "run_id": self.run_id, "seq": next(self._seq), "ts": G._iso(now),
            "agent": self.al["agent"], "credential": self.al["credential"],
            "allowlist_version": self.al["version"],
            "asked": {"task_id": self.task_id, "step": step},
            "action": {"tool": tool, "method": method, "target": target},
            "decision": None, "rule": None, "approved_by": None, "approved_at": None,
            "cost": self._cost_view(None, now), "result": None,
        }

    def check(self, tool, method, target, step=None, approver=None):
        rev = R.find(self.revocations_path, self.al["agent"])   # read fresh, every action
        if rev:
            line = self._base_line(tool, method, target, step)
            return self._deny(line, "revoked")
        line = super().check(tool, method, target, step=step, approver=approver)
        # Second read, after this line's seq was taken. revoke() writes the list
        # before it takes the seq lock, so an action whose seq comes after the
        # stop always sees the revocation here and is denied.
        if line["decision"] == "allow" and R.find(self.revocations_path, self.al["agent"]):
            line["approved_by"] = line["approved_at"] = None
            return self._deny(line, "revoked")
        return line

    def finish(self, line, result, used=None):
        if self.staged:
            line["stage"] = "staged"
        return super().finish(line, result, used)


def revoke(agent, by, reason, revocations_path, record_paths, clock=_utcnow):
    """Stop one agent: add it to the revocation list, then close each of its
    open runs with status 'stopped'. Returns the run_ids it closed."""
    at = clock()
    R.append(revocations_path, {"agent": agent, "by": by, "at": G._iso(at), "reason": reason})
    closed = []
    for rp in ([record_paths] if isinstance(record_paths, str) else record_paths):
        if not os.path.exists(rp + ".runs.json"):
            continue
        with _runs(rp) as runs:
            for run_id, r in runs.items():
                if r["agent"] != agent or r["status"]:
                    continue
                seq = r["last"] + 1
                r["last"], r["status"] = seq, "stopped"
                _append(rp, {"run_id": run_id, "seq": seq, "ts": _iso(clock()),
                             "event": "run_complete", "status": "stopped",
                             "last_seq": seq - 1, "stopped_by": by})
                closed.append(run_id)
    return closed
