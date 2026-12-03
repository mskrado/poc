#!/usr/bin/env python3
"""Apply the desk-specific reconciliation rules declared in recon-rules.md
to a run record. The shared scorer does not invent these rules; this
arithmetic is Av's, labelled as such.
usage: desk_recon.py RUN.json > desk-recon.json
"""
import json, sys

def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None

def val(fields, name):
    copies = [f for f in fields if f.get("name") == name]
    if not copies:
        return None, 0, False
    norms = [(f.get("normalized") or {}).get("value") for f in copies]
    agree = all(n == norms[0] for n in norms[1:])
    return (norms[0] if agree else None), len(copies), (not agree)

def main():
    run = json.load(open(sys.argv[1]))
    fields = run.get("fields") or []
    groups = {}

    def add(name, passed, rule, values, expected_fail=False, reason=""):
        groups[name] = {
            "pass": None if passed is None else bool(passed),
            "rule": rule,
            "values": values,
            "expected_fail": expected_fail,
            "reason": reason,
            "evaluator": "av/desk_recon.py (declared desk rules; my arithmetic on the extracted or printed figures)",
        }

    a, na, da = val(fields, "invoice.agreement_number")
    b, nb, db = val(fields, "agreement.agreement_number")
    if na or nb:
        add("po_number_match",
            None if a is None or b is None else a == b,
            "invoice PO or agreement number equals the number on file",
            {"invoice": a, "on_file": b, "duplicate_disagree": da or db},
            expected_fail=True,
            reason="planted wrong agreement-number variant on the synthetic agreement")

    vn, _, dvn = val(fields, "invoice.vendor_name")
    va, _, dva = val(fields, "agreement.vendor_name")
    fi, _, dfi = val(fields, "invoice.federal_id")
    fa, _, dfa = val(fields, "agreement.federal_id")
    if any(x is not None for x in (vn, va, fi, fa)):
        ok = (vn is not None and va is not None and vn == va and fi is not None and fa is not None and fi == fa)
        add("vendor_match", ok,
            "vendor legal name and tax ID on the invoice equal those on file",
            {"names": [vn, va], "federal_ids": [fi, fa], "duplicate_disagree": dvn or dva or dfi or dfa})

    this, _, _ = val(fields, "invoice.services_this_invoice")
    prev, _, _ = val(fields, "invoice.services_previously_billed")
    auth, _, _ = val(fields, "invoice.services_authorized")
    rem, _, _ = val(fields, "agreement.services_remaining")
    if any(x is not None for x in (this, prev, auth, rem)):
        t, p, a_, r = num(this), num(prev), num(auth), num(rem)
        vs_auth = (p is not None and t is not None and a_ is not None and (p + t) <= a_ + 0.005)
        vs_rem = (t is not None and r is not None and t <= r + 0.005)
        add("invoice_total_vs_remaining",
            vs_auth and vs_rem if t is not None else None,
            "previously billed plus this invoice <= authorized, and this invoice <= remaining on file",
            {"previously_billed": p, "this_invoice": t, "authorized": a_, "remaining_on_file": r,
             "vs_authorized": vs_auth, "vs_remaining_on_file": vs_rem},
            expected_fail=True,
            reason="planted over-remainder on the synthetic agreement")

    auth, _, _ = val(fields, "invoice.services_authorized")
    billed, _, _ = val(fields, "invoice.services_billed_to_date")
    rem_i, _, _ = val(fields, "invoice.services_remaining")
    if any(x is not None for x in (auth, billed, rem_i)):
        a_, b_, r = num(auth), num(billed), num(rem_i)
        ok = all(x is not None for x in (a_, b_, r)) and abs((a_ - b_) - r) <= 0.005
        add("remaining_tie_out", ok if all(x is not None for x in (a_, b_, r)) else None,
            "authorized services minus billed to date equals printed remaining",
            {"authorized": a_, "billed_to_date": b_, "printed_remaining": r,
             "authorized_minus_billed": None if a_ is None or b_ is None else a_ - b_},
            expected_fail=True,
            reason="official invoice prints remaining from the original authorized amount, excluding authorized changes (my arithmetic on the printed figures)")

    svc, _, _ = val(fields, "invoice.services_this_invoice")
    reimb, _, _ = val(fields, "invoice.reimbursables_this_invoice")
    total, _, _ = val(fields, "invoice.grand_total")
    if any(x is not None for x in (svc, reimb, total)):
        s, r, t = num(svc), num(reimb), num(total)
        ok = all(x is not None for x in (s, r, t)) and abs((s + r) - t) <= 0.005
        add("totals", ok if all(x is not None for x in (s, r, t)) else None,
            "services this invoice plus reimbursables this invoice equals the grand total",
            [s, r, t])

    remit = [f for f in fields if f.get("name") == "remit_to.address"]
    if remit:
        statuses = [f.get("status") for f in remit]
        add("remit_to", all(s == "conflict" for s in statuses),
            "remit-to change is flagged as conflict and goes to a person, who confirms it on a supplier-record contact, never one printed only on the invoice",
            {"statuses": statuses, "copies": len(remit)},
            expected_fail=False,
            reason="planted remit-to change")

    print(json.dumps({"run_id": run.get("run_id"), "groups": groups}, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
