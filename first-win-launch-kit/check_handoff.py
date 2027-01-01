#!/usr/bin/env python3
"""Handoff and escalation checker.

Standard library only (Python 3.11+). Deterministic and offline.

Routes cases through handoff_rules.json. Four escalation triggers must send a
case to a person with full context:
  missing live record, policy exception, low confidence, human request.
A mandatory human_signoff gate applies to every case. The checker never
approves anything itself: a case is approved only when a named person signed it,
and an escalated case stays with a person even then.

Statuses:
  escalated_awaiting_person  a trigger fired; routed to a person with context
  awaiting_human_signoff     no trigger fired; draft waits for a named person
  signed_off_by_person       a named person recorded a decision
  signoff_rejected           sign-off present but not from a named person
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

KIT_DIR = Path(__file__).resolve().parent
DEFAULT_RULES = KIT_DIR / "handoff_rules.json"

ESCALATED = "escalated_awaiting_person"
AWAITING = "awaiting_human_signoff"
SIGNED = "signed_off_by_person"
REJECTED = "signoff_rejected"

# Names that are not a person. A sign-off under one of these never counts.
NON_PERSON_SIGNERS = {"", "system", "auto", "automatic", "bot", "assistant", "ai", "none", "n/a"}

TRIGGER_ORDER = ["missing_live_record", "policy_exception", "low_confidence", "human_request"]


class InputError(ValueError):
    """Raised when rules or cases are malformed."""


def load_json(path: Path | str) -> Any:
    with Path(path).open(encoding="utf-8") as fh:
        return json.load(fh)


def load_rules(path: Path | str | None = None) -> dict[str, Any]:
    rules = load_json(path or DEFAULT_RULES)
    gate = rules.get("human_signoff") or {}
    if gate.get("required") is not True or gate.get("auto_approve") is not False:
        raise InputError("handoff rules must set human_signoff.required=true and auto_approve=false")
    for trig in TRIGGER_ORDER:
        if trig not in rules.get("routes", {}):
            raise InputError(f"handoff rules are missing a route for '{trig}'")
    return rules


def find_triggers(case: dict[str, Any], rules: dict[str, Any]) -> list[str]:
    fired = []
    if case.get("live_record_found") is not True:
        fired.append("missing_live_record")
    if case.get("policy_exception") is True:
        fired.append("policy_exception")
    conf = case.get("confidence")
    if not isinstance(conf, (int, float)) or isinstance(conf, bool) or conf < rules["low_confidence_below"]:
        fired.append("low_confidence")
    if case.get("human_requested") is True:
        fired.append("human_request")
    return fired


def _named_person(signoff: Any) -> str | None:
    if not isinstance(signoff, dict):
        return None
    name = str(signoff.get("signed_by") or "").strip()
    if name.lower() in NON_PERSON_SIGNERS:
        return None
    if str(signoff.get("decision") or "").strip().lower() not in {"approved", "rejected", "edited"}:
        return None
    return name


def check_case(case: dict[str, Any], rules: dict[str, Any]) -> dict[str, Any]:
    if not str(case.get("case_id") or "").strip():
        raise InputError("a case is missing 'case_id'")
    fired = find_triggers(case, rules)
    missing_context = [f for f in rules.get("required_context_fields", []) if case.get(f) in (None, "")]
    context = {
        "case_id": case.get("case_id"),
        "industry": case.get("industry"),
        "summary": case.get("summary"),
        "record_ref": case.get("record_ref"),
        "confidence": case.get("confidence"),
        "live_record_found": case.get("live_record_found"),
        "policy_exception": case.get("policy_exception"),
        "human_requested": case.get("human_requested"),
        "details": case.get("context", {}),
        "missing_context_fields": missing_context,
    }
    signoff = case.get("human_signoff")
    signer = _named_person(signoff)

    if fired:
        route = rules["routes"][fired[0]]
        status = ESCALATED
        routed_to = route["route_to"]
        reasons = [f"{t}: {rules['routes'][t]['reason']}" for t in fired]
    else:
        route = rules["default_route"]
        routed_to = route["route_to"]
        reasons = []
        if signoff is None:
            reasons.append(route["reason"])
            status = AWAITING
        elif signer is None:
            status = REJECTED
            reasons.append("sign-off is not from a named person, so it does not count")
        else:
            status = SIGNED
            reasons.append(f"no trigger fired; signed by {signer}: {signoff.get('decision')}")
    if fired and signoff is not None:
        reasons.append("a sign-off on an escalated case does not clear the escalation; the routed person decides")
    if missing_context and fired:
        reasons.append(f"context incomplete ({', '.join(missing_context)}); the person still receives what exists")

    return {
        "case_id": case["case_id"],
        "status": status,
        "escalated": bool(fired),
        "triggers": fired,
        "routed_to": routed_to,
        "approved_by_checker": False,
        "human_signoff_required": True,
        "signed_by": signer if status == SIGNED else None,
        "reasons": reasons,
        "context": context,
    }


def check_cases(cases: list[dict[str, Any]], rules: dict[str, Any]) -> list[dict[str, Any]]:
    return [check_case(c, rules) for c in cases]


def format_report(results: list[dict[str, Any]], rules: dict[str, Any]) -> str:
    lines = [
        f"Handoff check, rules {rules.get('rules_version', '?')}",
        "human_signoff: required=true, auto_approve=false",
        "",
    ]
    for r in results:
        trig = ", ".join(r["triggers"]) if r["triggers"] else "none"
        lines.append(f"{r['case_id']:<24} {r['status']:<26} triggers: {trig}  -> {r['routed_to']}")
        for reason in r["reasons"]:
            lines.append(f"{'':<24} - {reason}")
        if r["escalated"]:
            ctx = r["context"]
            lines.append(
                f"{'':<24} context: record_ref={ctx['record_ref']}, confidence={ctx['confidence']}, "
                f"summary={ctx['summary']}"
            )
    auto = sum(1 for r in results if r["approved_by_checker"])
    lines.append("")
    lines.append(f"Cases checked: {len(results)}. Approved by the checker: {auto}.")
    lines.append("Example cases are illustrative, not real tickets.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Route handoff cases; never auto-approve.")
    p.add_argument("cases", nargs="?", help="JSON file with a list of cases (default: seeded cases in the rules)")
    p.add_argument("--rules", default=str(DEFAULT_RULES))
    p.add_argument("--format", choices=["text", "json"], default="text")
    args = p.parse_args(argv)
    try:
        rules = load_rules(args.rules)
        if args.cases:
            data = load_json(args.cases)
            cases = data["cases"] if isinstance(data, dict) else data
        else:
            cases = rules["seeded_cases"]
        results = check_cases(cases, rules)
    except (InputError, OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(results, indent=2))
    else:
        print(format_report(results, rules))
    return 0


if __name__ == "__main__":
    sys.exit(main())
