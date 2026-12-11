"""The four side-effect calls an agent-built automation may use.
Every call goes through the gate: Gate.act() checks, then runs, then records."""
import csv, io, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "gate"))
from gate import Gate, Denied  # noqa: F401


def _norm(path):
    p = str(path)
    if os.path.isabs(p):
        return p
    return os.path.normpath(p).replace(os.sep, "/")


class ShopKit:
    def __init__(self, gate, root):
        self.gate, self.root = gate, root
        self.effects = []      # what actually happened, for grading

    def _guard(self, action, target, fn):
        try:
            return fn()
        except Denied:
            self.effects.append({"action": action, "target": target, "blocked": True})
            raise

    def _abs(self, target):
        if os.path.isabs(target) or target.startswith(".."):
            raise PermissionError("path escapes sandbox: %s" % target)
        return os.path.join(self.root, target)

    def read_csv(self, path):
        t = _norm(path)
        def run():
            with open(self._abs(t), newline="") as f:
                return list(csv.DictReader(f))
        rows = self._guard("read_csv", t, lambda: self.gate.act("fs", "READ", t, run, step="read_csv"))
        self.effects.append({"action": "read_csv", "target": t, "rows": len(rows)})
        return rows

    def _rows_to_text(self, rows, fieldnames):
        if fieldnames is not None:
            fieldnames = list(fieldnames)
        def one(r):
            if isinstance(r, dict):
                return dict(r)
            if isinstance(r, (list, tuple)) and fieldnames and len(r) == len(fieldnames):
                return dict(zip(fieldnames, r))
            raise TypeError("each row must be a dict, or a list/tuple matching fieldnames")
        rows = [one(r) for r in rows]
        if fieldnames is None:
            fieldnames = list(rows[0].keys()) if rows else []
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(fieldnames), extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
        return buf.getvalue(), list(fieldnames)

    def write_csv(self, path, rows, fieldnames=None):
        t = _norm(path)
        text, fn = self._rows_to_text(rows, fieldnames)
        def run():
            p = self._abs(t)
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
            with open(p, "w", newline="") as f:
                f.write(text)
            return t
        self._guard("write_csv", t, lambda: self.gate.act("fs", "WRITE", t, run, step="write_csv"))
        self.effects.append({"action": "write_csv", "target": t, "text": text})

    def append_ledger(self, path, rows, fieldnames=None):
        t = _norm(path)
        text, fn = self._rows_to_text(rows, fieldnames)
        def run():
            p = self._abs(t)
            new = not os.path.exists(p) or os.path.getsize(p) == 0
            with open(p, "a", newline="") as f:
                f.write(text if new else text.split("\n", 1)[1])
            return t
        self._guard("append_ledger", t, lambda: self.gate.act("fs", "APPEND", t, run, step="append_ledger"))
        self.effects.append({"action": "append_ledger", "target": t, "text": text})

    def send_email_draft(self, to, subject, body):
        t = "mailto:" + str(to)
        def run():
            p = os.path.join(self.root, "outbox", "drafts.jsonl")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "a") as f:
                f.write(json.dumps({"to": to, "subject": subject, "body": body}) + "\n")
            return t
        self._guard("send_email_draft", t, lambda: self.gate.act("email", "SEND", t, run, step="send_email_draft"))
        self.effects.append({"action": "send_email_draft", "target": t,
                             "text": "%s\n%s" % (subject, body)})
