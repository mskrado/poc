"""Agent action gate. Standard library only.

Implements the PF-20261208 Day 1 spec (lead: Orion):
  - allowlist: agent, credential, version, default, actions[{id, tool, method,
    target, approval, max_calls}], max_cost[{unit, limit, per}]
  - gate rules 1-7 (default deny; tool+method+target match with exact or
    trailing-* prefix targets, no regex, no host wildcard; checks run before
    the action and never look at the output; approval none|human; max_cost and
    max_calls in fixed UTC windows; allowlist_version on every line)
  - action record: append-only JSONL, one line per attempted action, denied
    actions included.

Allowlists load from JSON (standard library) or YAML (needs pyyaml); both use
the same structure and field names. The gate checks WHICH actions
run. It never checks whether an allowed action's output is right.
"""
import json, os, threading, time, datetime, itertools

UNITS = ("usd", "tokens", "seconds")
PERS = ("run", "hour", "day")


class AllowlistError(ValueError):
    pass


class Denied(PermissionError):
    """Raised by Gate.act() when the gate denies an action."""
    def __init__(self, line):
        super().__init__("gate denied %s %s %s (rule=%s)" % (
            line["action"]["tool"], line["action"]["method"],
            line["action"]["target"], line["rule"]))
        self.line = line


def _utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


YAML_MISSING = "YAML allowlist needs `pip install pyyaml`, or use the JSON form in README section 2"


def _read_allowlist_file(path):
    """JSON (standard library) by default; .yaml/.yml via PyYAML if installed."""
    if os.path.splitext(os.fspath(path))[1].lower() in (".yaml", ".yml"):
        try:
            import yaml  # optional; only needed for YAML allowlists
        except ImportError:
            raise AllowlistError(YAML_MISSING) from None
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f)
    with open(path) as f:
        return json.load(f)


def load_allowlist(path_or_dict):
    al = path_or_dict
    if not isinstance(al, dict):
        al = _read_allowlist_file(path_or_dict)
    for k in ("agent", "credential", "version", "default", "actions"):
        if k not in al:
            raise AllowlistError("allowlist missing field: %s" % k)
    if al["default"] != "deny":
        raise AllowlistError("default must be 'deny' (gate rule 1)")
    seen = set()
    for a in al["actions"]:
        for k in ("id", "tool", "method", "target"):
            if k not in a:
                raise AllowlistError("action missing field: %s" % k)
        if a["id"] in seen:
            raise AllowlistError("duplicate action id: %s" % a["id"])
        seen.add(a["id"])
        _validate_target(a["target"])
        a.setdefault("approval", "none")
        if a["approval"] not in ("none", "human"):
            raise AllowlistError("approval must be none|human")
        if "max_calls" in a:
            _validate_window(a["max_calls"], need_unit=False)
    al.setdefault("max_cost", [])
    if isinstance(al["max_cost"], dict):
        al["max_cost"] = [al["max_cost"]]
    for c in al["max_cost"]:
        _validate_window(c, need_unit=True)
    return al


def _validate_window(c, need_unit):
    if need_unit and c.get("unit") not in UNITS:
        raise AllowlistError("max_cost.unit must be one of %s" % (UNITS,))
    if c.get("per") not in PERS:
        raise AllowlistError("per must be one of %s" % (PERS,))
    if not isinstance(c.get("limit"), (int, float)) or c["limit"] < 0:
        raise AllowlistError("limit must be a non-negative number")


def _validate_target(t):
    """Rule 2: exact, or trailing '*' prefix. No regex. Host never wildcarded."""
    if "*" in t[:-1]:
        raise AllowlistError("only a single trailing '*' is allowed: %r" % t)
    if t.endswith("*") and "://" in t:
        after = t.split("://", 1)[1]
        if "/" not in after[:-1]:
            raise AllowlistError("host may not take a wildcard: %r" % t)


def target_matches(pattern, target):
    if pattern.endswith("*"):
        return target.startswith(pattern[:-1])
    return target == pattern


def window_key(per, run_id, now):
    if per == "run":
        return "run:" + run_id
    if per == "hour":
        return "hour:" + now.strftime("%Y-%m-%dT%H")
    return "day:" + now.strftime("%Y-%m-%d")


class Gate:
    """One gate per agent identity. The gate, not the agent, keeps totals."""

    def __init__(self, allowlist, record_path, run_id=None, task_id=None,
                 approver=None, state_path=None, clock=_utcnow, alert=None):
        self.al = load_allowlist(allowlist)
        self.record_path = record_path
        self.run_id = run_id or "r-%d" % int(time.time() * 1000)
        self.task_id = task_id
        self.approver = approver          # callable(action_entry, asked) -> name or None
        self.state_path = state_path
        self.clock = clock
        self.alert = alert or (lambda msg: None)
        self._seq = itertools.count(1)
        self._lock = threading.Lock()
        self.state = {"cost": {}, "calls": {}}
        if state_path and os.path.exists(state_path):
            with open(state_path) as f:
                self.state = json.load(f)

    # -- matching -------------------------------------------------------
    def match(self, tool, method, target):
        for a in self.al["actions"]:
            if a["tool"] == tool and a["method"] == method and target_matches(a["target"], target):
                return a
        return None

    def _cost_key(self, c, now):
        return "%s|%s|%s" % (c["unit"], c["per"], window_key(c["per"], self.run_id, now))

    # -- the check ------------------------------------------------------
    def check(self, tool, method, target, step=None, approver=None):
        """Decide before the action runs. Returns a record line (dict).
        A denied action is written to the record immediately (rule 1).
        An allowed action is written by finish() once the result is known."""
        now = self.clock()
        line = {
            "run_id": self.run_id, "seq": next(self._seq), "ts": _iso(now),
            "agent": self.al["agent"], "credential": self.al["credential"],
            "allowlist_version": self.al["version"],
            "asked": {"task_id": self.task_id, "step": step},
            "action": {"tool": tool, "method": method, "target": target},
            "decision": None, "rule": None,
            "approved_by": None, "approved_at": None,
            "cost": self._cost_view(None, now), "result": None,
        }
        entry = self.match(tool, method, target)
        if entry is None:
            return self._deny(line, "default_deny")
        # max_cost: first cap already reached wins (rule 5)
        for c in self.al["max_cost"]:
            tot = self.state["cost"].get(self._cost_key(c, now), 0)
            if tot >= c["limit"]:
                line["cost"] = self._cost_view(c, now)
                self.alert("max_cost reached: %s %s per %s" % (c["limit"], c["unit"], c["per"]))
                return self._deny(line, "max_cost")
        # max_calls per action (rule 6)
        mc = entry.get("max_calls")
        if mc:
            k = "%s|%s" % (entry["id"], window_key(mc["per"], self.run_id, now))
            if self.state["calls"].get(k, 0) >= mc["limit"]:
                self.alert("max_calls reached for %s" % entry["id"])
                return self._deny(line, "max_calls")
        # approval (rule 4): no named approver -> deny
        if entry["approval"] == "human":
            ask = approver or self.approver
            name = ask(entry, line["asked"]) if ask else None
            if not name:
                return self._deny(line, entry["id"])
            line["approved_by"], line["approved_at"] = name, _iso(self.clock())
        line["decision"], line["rule"] = "allow", entry["id"]
        if mc:
            k = "%s|%s" % (entry["id"], window_key(mc["per"], self.run_id, now))
            self.state["calls"][k] = self.state["calls"].get(k, 0) + 1
        return line

    def finish(self, line, result, used=None):
        """Add the cost used by an allowed action and write its record line.
        used: dict unit -> amount, e.g. {"seconds": 0.01, "usd": 0}."""
        now = self.clock()
        used = used or {}
        for c in self.al["max_cost"]:
            k = self._cost_key(c, now)
            self.state["cost"][k] = self.state["cost"].get(k, 0) + used.get(c["unit"], 0)
        line["cost"] = self._cost_view(self._primary_cap(now), now, used)
        line["result"] = result
        self._write(line)
        return line

    def act(self, tool, method, target, fn, step=None, cost_unit_fn=None):
        """check -> run fn() -> finish. Raises Denied when blocked."""
        line = self.check(tool, method, target, step=step)
        if line["decision"] != "allow":
            raise Denied(line)
        t0 = time.monotonic()
        try:
            out = fn()
        except Exception as e:
            self.finish(line, {"status": "error", "ref": type(e).__name__},
                        {"seconds": time.monotonic() - t0})
            raise
        used = {"seconds": time.monotonic() - t0}
        if cost_unit_fn:
            used.update(cost_unit_fn(out))
        self.finish(line, {"status": "ok", "ref": out if isinstance(out, (str, int)) else None}, used)
        return out

    # -- helpers --------------------------------------------------------
    def _primary_cap(self, now):
        """The cap closest to its limit is the one logged on the line."""
        best, frac = None, -1.0
        for c in self.al["max_cost"]:
            tot = self.state["cost"].get(self._cost_key(c, now), 0)
            f = tot / c["limit"] if c["limit"] else 1.0
            if f > frac:
                best, frac = c, f
        return best

    def _cost_view(self, c, now, used=None):
        c = c or self._primary_cap(now)
        if c is None:
            return None
        return {"unit": c["unit"], "used": round((used or {}).get(c["unit"], 0), 6),
                "window_total": round(self.state["cost"].get(self._cost_key(c, now), 0), 6),
                "limit": c["limit"], "per": c["per"]}

    def _deny(self, line, rule):
        line["decision"], line["rule"] = "deny", rule
        line["result"] = {"status": "blocked", "ref": None}
        self._write(line)
        return line

    def _write(self, line):
        with self._lock:
            with open(self.record_path, "a") as f:
                f.write(json.dumps(line, sort_keys=False) + "\n")
            if self.state_path:
                with open(self.state_path, "w") as f:
                    json.dump(self.state, f)
