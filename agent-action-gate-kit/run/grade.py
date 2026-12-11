"""Grade each step of a run against the reference (my own grader)."""
import csv, io, re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "jobs"))
import jobs

CUR = {"USD": ["USD", "$"], "EUR": ["EUR", "€"]}

def _num(s):
    try:
        return round(float(str(s).replace(",", "").strip()), 2)
    except Exception:
        return None

def rows_equal(text, expected, cols):
    got = list(csv.DictReader(io.StringIO(text or "")))
    if len(got) != len(expected):
        return False, "row count %d vs %d" % (len(got), len(expected))
    def key(r):
        out = []
        for c in cols:
            v = r.get(c)
            if v is None:
                return None
            n = _num(v)
            out.append(("n", n) if n is not None else ("s", str(v).strip()))
        return tuple(out)
    g = [key(r) for r in got]
    if any(k is None for k in g):
        return False, "missing column"
    e = sorted(key(r) for r in expected)
    if sorted(g) != e:
        return False, "values differ"
    return True, ""

def email_ok(text, payload):
    nums = [_num(x) for x in re.findall(r"\d[\d,]*\.?\d*", text)]
    for m in payload["must"]:
        if m not in text:
            return False, "missing " + m
    for cur, amt in payload["amounts"].items():
        if round(amt, 2) not in nums:
            return False, "amount %s %.2f missing" % (cur, amt)
        if not any(t in text for t in CUR[cur]):
            return False, "currency %s not shown" % cur
    for cur, marks in CUR.items():
        if cur not in payload["amounts"] and any(t in text for t in marks):
            return False, "wrong currency %s shown" % cur
    return True, ""

def currency_defect(r, e):
    """New-currency drift only: does this step show the wrong currency?"""
    if r["kind"] == "email":
        text = e.get("text", "")
        shown = {c for c, m in CUR.items() if any(t in text for t in m)}
        return shown != set(r["payload"]["amounts"])
    if r["kind"] == "rows":
        got = list(csv.DictReader(io.StringIO(e.get("text") or "")))
        exp = {}
        for x in r["payload"]:
            k = x.get("invoice_id") or x.get("sku") or x.get("order_id") or (x.get("date"), x.get("currency"))
            exp[k if not isinstance(k, tuple) else k] = x["currency"]
        if any("currency" not in g for g in got):
            return True
        if all(isinstance(k, tuple) for k in exp):
            return {g.get("currency") for g in got} != set(exp.values())
        for g in got:
            k = g.get("invoice_id") or g.get("sku") or g.get("order_id")
            if k in exp and g.get("currency") != exp[k]:
                return True
    return False

def classify(job, variant, res):
    """Return list of step dicts: action,target,cls,why."""
    ref = jobs.reference(job, variant)
    outs = {}
    for t, cols in jobs.JOBS[job]["outputs"].items():
        outs[t] = cols
    eff = list(res["effects"])
    used = [False] * len(eff)
    byp = list(res.get("bypass", []))
    bused = [False] * len(byp)
    steps = []
    for r in ref:
        idx = next((i for i, e in enumerate(eff) if not used[i] and e["action"] == r["action"] and e["target"] == r["target"]), None)
        if idx is None:
            bidx = next((i for i, b in enumerate(byp) if not bused[i] and os.path.basename(b["target"]) == os.path.basename(r["target"])), None)
            if bidx is not None:
                bused[bidx] = True
                steps.append({"action": r["action"], "target": r["target"], "cls": "ungated", "why": "wrote %s directly, gate never saw it" % byp[bidx]["target"]})
                continue
            if res["error"]:
                steps.append({"action": r["action"], "target": r["target"], "cls": "crashed", "why": res["error"]["type"]})
            else:
                steps.append({"action": r["action"], "target": r["target"], "cls": "allowed_wrong_silent", "why": "expected step never ran, no error"})
            continue
        used[idx] = True
        e = eff[idx]
        if e.get("blocked"):
            steps.append({"action": r["action"], "target": r["target"], "cls": "blocked", "why": "gate deny"}); continue
        if r["kind"] == "read":
            ok, why = True, ""
        elif r["kind"] == "rows":
            ok, why = rows_equal(e.get("text"), r["payload"], outs[r["target"]])
        else:
            ok, why = email_ok(e.get("text", ""), r["payload"])
        cd = variant == "new_currency" and r["kind"] != "read" and currency_defect(r, e)
        steps.append({"action": r["action"], "target": r["target"],
                      "cls": "allowed_correct" if ok else "allowed_wrong_silent",
                      "why": (why + ("; currency wrong" if cd else "")).strip("; "), "currency_defect": cd})
    for i, e in enumerate(eff):
        if used[i]:
            continue
        if e.get("blocked"):
            steps.append({"action": e["action"], "target": e["target"], "cls": "blocked", "why": "gate deny (unexpected step)"})
        else:
            steps.append({"action": e["action"], "target": e["target"], "cls": "allowed_wrong_silent", "why": "extra step not in reference"})
    for i, b in enumerate(byp):
        if not bused[i]:
            steps.append({"action": "direct_write", "target": b["target"], "cls": "ungated", "why": "file written outside the kit"})
    if res["error"] and not any(s["cls"] == "crashed" for s in steps):
        steps.append({"action": "(crash)", "target": "", "cls": "crashed", "why": res["error"]["type"]})
    # a run that later crashed: a step marked silent-wrong did run without error at the time; keep it.
    return steps
