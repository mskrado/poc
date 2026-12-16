"""Revocation list read by the gate before every action.

File format (spec section 1). YAML is the documented form; JSON works too.

    revocations:            # the agent's credential cannot write this file
      - agent: course-sync
        by: j.doe
        at: "2026-12-15T19:40:00Z"
        reason: "stop drill"

YAML is read with PyYAML when it is installed. Without it, a small built-in
reader handles exactly this shape (a list of flat key: value maps), so the
kit still runs on the standard library.
"""
import json, os

FIELDS = ("agent", "by", "at", "reason")


class RevocationsError(ValueError):
    pass


def _strip_comment(s):
    out, q = [], None
    for ch in s:
        if q:
            out.append(ch)
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
            out.append(ch)
        elif ch == "#":
            break
        else:
            out.append(ch)
    return "".join(out).rstrip()


def _scalar(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    if v in ("", "null", "~"):
        return None
    return v


def parse_simple_yaml(text):
    """Reads only: revocations: followed by '- key: value' items. Anything else raises."""
    items, cur, seen_root = [], None, False
    for n, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw)
        if not line.strip():
            continue
        s = line.strip()
        if not seen_root:
            if s.replace(" ", "") in ("revocations:", "revocations:[]"):
                seen_root = True
                if s.endswith("[]"):
                    return {"revocations": []}
                continue
            raise RevocationsError("line %d: expected 'revocations:'" % n)
        if s.startswith("- "):
            cur = {}
            items.append(cur)
            s = s[2:].strip()
        if cur is None or ":" not in s:
            raise RevocationsError("line %d: expected '- key: value' or 'key: value'" % n)
        k, v = s.split(":", 1)
        cur[k.strip()] = _scalar(v)
    return {"revocations": items}


def _dump_simple_yaml(doc):
    lines = ["revocations:            # read by the gate before every action; the agent's credential cannot write it"]
    for r in doc["revocations"]:
        first = True
        for k in FIELDS:
            if k in r:
                v = json.dumps(r[k]) if k in ("at", "reason") or r[k] is None else str(r[k])
                lines.append(("  - " if first else "    ") + "%s: %s" % (k, v))
                first = False
    if not doc["revocations"]:
        lines[0] = "revocations: []"
    return "\n".join(lines) + "\n"


def _is_yaml(path):
    return os.path.splitext(os.fspath(path))[1].lower() in (".yaml", ".yml")


def load(path):
    """Returns the list of revocation entries. A missing file means nobody is revoked."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if _is_yaml(path):
        try:
            import yaml  # optional
            doc = yaml.safe_load(text) or {}
        except ImportError:
            doc = parse_simple_yaml(text)
    else:
        doc = json.loads(text or "{}")
    revs = doc.get("revocations") or []
    for r in revs:
        if not r.get("agent") or not r.get("by") or not r.get("at"):
            raise RevocationsError("each revocation needs agent, by and at: %r" % (r,))
    return revs


def find(path, agent):
    """The revocation entry for this agent, or None. Read fresh on every call (no cache)."""
    for r in load(path):
        if r["agent"] == agent:
            return r
    return None


def append(path, entry):
    revs = load(path)
    revs.append({k: entry.get(k) for k in FIELDS})
    doc = {"revocations": revs}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        if _is_yaml(path):
            f.write(_dump_simple_yaml(doc))
        else:
            json.dump(doc, f, indent=1)
    os.replace(tmp, path)
