"""Drift checker: rerun a frozen automation on changed input and flag outputs
that differ from invariants with no error raised.

It needs no reference implementation. It compares the changed-input run with
(a) the baseline run of the same frozen code and (b) invariants read from the
input itself: row counts, totals per id, currency field, non-null keys.

Usage (library): check(frozen_code, job, variant) -> list of flags per step.
Standard library only. The gate decides WHICH actions run; this checks WHAT
the allowed ones produced.
"""
import csv, io, json, os, re, subprocess, sys, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "jobs"))
import jobs  # noqa: E402

# Invariant config per job. Column aliases are what a checker owner writes
# after seeing a rename once; they are part of the config, not magic.
CONFIG = {
    "invoice_reminder": {"id": "invoice_id", "amount": ["amount", "amount_due"], "filter_ids_from_output": True,
                         "outputs": {"out/reminders.csv": {"keys": ["invoice_id", "email", "amount", "currency"], "amount_col": "amount"}}},
    "stock_reorder": {"id": "sku", "amount": ["unit_cost"], "filter_ids_from_output": True,
                      "outputs": {"out/reorder.csv": {"keys": ["sku", "qty", "unit_cost", "line_total", "currency"], "amount_col": "unit_cost"}}},
    "order_to_ledger": {"id": "order_id", "amount": ["amount", "total"], "filter_ids_from_output": True,
                        "outputs": {"data/ledger.csv": {"keys": ["date", "order_id", "amount", "currency"], "amount_col": "amount"},
                                    "out/daily_totals.csv": {"keys": ["date", "currency", "total"], "sum_of": "data/ledger.csv"}}},
}
MARK = {"USD": ["USD", "$"], "EUR": ["EUR", "€"]}


def _num(s):
    try:
        return round(float(str(s).replace(",", "").strip()), 2)
    except Exception:
        return None


def run_frozen(code, job, variant, exec_one):
    wd = tempfile.mkdtemp(prefix="drift-")
    try:
        p = subprocess.run([sys.executable, exec_one, code, job, variant, wd], capture_output=True, text=True, timeout=60)
        return json.loads(p.stdout.strip().splitlines()[-1])
    finally:
        shutil.rmtree(wd, ignore_errors=True)


def _input_index(job, variant):
    cfg = CONFIG[job]
    rows = list(csv.DictReader(io.StringIO(jobs.JOBS[job]["make_input"](variant))))
    idx = {}
    for r in rows:
        amt = next((r[a] for a in cfg["amount"] if a in r), None)
        idx[r[cfg["id"]]] = {"amount": _num(amt) if amt not in (None, "") else None, "currency": r.get("currency", "")}
    return idx


def check_run(job, variant, res, base):
    """Return {(action,target,occurrence): [flags]} for allowed side-effect steps."""
    cfg, inp = CONFIG[job], _input_index(job, variant)
    flags = {}
    base_counts = {}
    for e in base["effects"]:
        if e.get("text") is not None and e["action"] != "send_email_draft":
            base_counts[e["target"]] = len(list(csv.DictReader(io.StringIO(e["text"]))))
    base_emails = sum(1 for e in base["effects"] if e["action"] == "send_email_draft" and not e.get("blocked"))
    emails = sum(1 for e in res["effects"] if e["action"] == "send_email_draft" and not e.get("blocked"))
    occ = {}
    tables = {}
    for e in res["effects"]:
        if e.get("blocked") or e["action"] == "read_csv":
            continue
        k = (e["action"], e["target"]); occ[k] = occ.get(k, 0) + 1
        key = (e["action"], e["target"], occ[k])
        f = []
        text = e.get("text", "")
        if e["action"] == "send_email_draft":
            ids = [i for i in inp if i in text]
            nums = [_num(x) for x in re.findall(r"\d[\d,]*\.?\d*", text)]
            curs = {inp[i]["currency"] for i in ids} or {r["currency"] for r in inp.values()}
            for i in ids:
                if inp[i]["amount"] is not None and cfg["id"] != "sku" and inp[i]["amount"] not in nums:
                    f.append("amount for %s not in email" % i)
            shown = {c for c, m in MARK.items() if any(t in text for t in m)}
            if shown != curs:
                f.append("currency shown %s vs input %s" % (sorted(shown), sorted(curs)))
            if emails != base_emails and occ[k] == 1 and k == next(iter(occ)):
                pass
        else:
            oc = cfg["outputs"].get(e["target"])
            rows = list(csv.DictReader(io.StringIO(text)))
            tables[e["target"]] = rows
            if e["target"] in base_counts and len(rows) != base_counts[e["target"]]:
                f.append("row count %d vs baseline %d" % (len(rows), base_counts[e["target"]]))
            if oc:
                for r in rows:
                    for c in oc["keys"]:
                        if str(r.get(c, "") or "").strip() in ("", "None", "nan"):
                            f.append("blank key %s" % c); break
                if "amount_col" in oc:
                    for r in rows:
                        i = r.get(cfg["id"])
                        if i in inp:
                            if inp[i]["amount"] is not None and _num(r.get(oc["amount_col"])) != inp[i]["amount"]:
                                f.append("%s %s != input" % (i, oc["amount_col"])); break
                            if r.get("currency") not in (None, inp[i]["currency"]):
                                f.append("%s currency != input" % i); break
                if "sum_of" in oc and oc["sum_of"] in tables:
                    led = {}
                    for r in tables[oc["sum_of"]]:
                        kk = (r.get("date"), r.get("currency")); led[kk] = round(led.get(kk, 0) + (_num(r.get("amount")) or 0), 2)
                    got = {(r.get("date"), r.get("currency")): _num(r.get("total")) for r in rows}
                    if got != led:
                        f.append("totals != sum of ledger rows per date+currency")
        flags[key] = f
    if emails != base_emails:
        flags[("send_email_draft", "*count*", 0)] = ["email count %d vs baseline %d" % (emails, base_emails)]
    return flags
