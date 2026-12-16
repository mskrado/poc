"""Readiness checks (spec, 7 yes/no items) with evidence from your own files.

Usage:
  python3 readiness.py --record actions.jsonl --revocations revocations.yaml [--answers answers.json]

Checks 2, 3, 4, 6 and 7 are read from the record. Checks 1 and 5 are about
your setup, so they come from answers.json, e.g.
  {"1": true, "5": false}
Exit code 0 only when all seven are yes. A check with no evidence is "no".
"""
import argparse, datetime, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stopkit import orphans as O, revocations as R  # noqa: E402

CHECKS = {
    1: "Can one call stop a single agent without changing anyone's password?",
    2: "Does the gate deny and record every action after revocation?",
    3: "Does every run open with a run_open line and close with a run_complete line that only the gate can write?",
    4: "Can one query list every write from a run that didn't finish ok?",
    5: "Do the agent's writes land in staging, with promotion under a credential the agent doesn't hold?",
    6: "Is a dry-run delete of your backup with the agent's credential denied?",
    7: "Have you restored one table from that copy this quarter and timed it?",
}


def _ts(s):
    s = s.rstrip("Z")
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.datetime.strptime(s, fmt).replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            pass
    return None


def evaluate(lines, revs, answers, today=None):
    today = today or datetime.datetime.now(datetime.timezone.utc)
    res = {}
    # 2: after each revocation, every action line for that agent is a revoked deny
    ok2, ev2 = None, "no revocation on file; run the stop drill"
    stops = {l["run_id"]: l["seq"] for l in lines
             if l.get("event") == "run_complete" and l.get("status") == "stopped"}
    for r in revs:
        at = _ts(r["at"])
        # Inside a run the revoke closed, order by seq (the gate hands out seqs
        # under one lock); elsewhere, by timestamp.
        after = [l for l in lines if l.get("agent") == r["agent"] and "action" in l
                 and ((l["seq"] > stops[l["run_id"]]) if l.get("run_id") in stops
                      else (_ts(l["ts"]) is not None and _ts(l["ts"]) > at))]
        bad = [l for l in after if not (l.get("decision") == "deny" and l.get("rule") == "revoked")]
        if after:
            ok2 = (ok2 is not False) and not bad
            ev2 = "%d action line(s) after revoking %s, %d not denied as revoked" % (len(after), r["agent"], len(bad))
    res[2] = (bool(ok2), ev2)
    # 3: every run_id with actions has run_open and exactly one run_complete
    runs = {}
    for l in lines:
        if l.get("run_id"):
            runs.setdefault(l["run_id"], []).append(l)
    action_runs = {k: v for k, v in runs.items() if any("action" in l for l in v)}
    missing = [k for k, v in action_runs.items()
               if sum(l.get("event") == "run_open" for l in v) != 1 or sum(l.get("event") == "run_complete" for l in v) != 1]
    res[3] = (bool(action_runs) and not missing,
              "%d run(s) with actions, %d missing a single run_open/run_complete pair" % (len(action_runs), len(missing)))
    # 4: the orphan query runs on this record
    try:
        n = len(O.orphan_writes(lines))
        res[4] = (bool(action_runs), "orphan query ran: %d write(s) to cover" % n)
    except Exception as e:  # pragma: no cover
        res[4] = (False, "orphan query failed: %s" % e)
    # 6: latest restore_check passed
    chks = [l for l in lines if l.get("event") == "restore_check"]
    res[6] = (bool(chks) and chks[-1].get("passed") is True,
              "latest restore_check: %s" % (chks[-1]["verdict"] if chks else "none"))
    # 7: a timed one-table restore within the last 92 days
    drills = [l for l in lines if l.get("event") == "restore_drill" and _ts(l["ts"])
              and (today - _ts(l["ts"])).days <= 92 and l.get("restore_seconds") is not None]
    res[7] = (bool(drills), "%d timed one-table restore(s) in the last 92 days" % len(drills))
    for k in (1, 5):
        v = answers.get(str(k))
        res[k] = (v is True, "your answer: %s" % ("yes" if v is True else "no" if v is False else "not given"))
    return {k: res[k] for k in sorted(res)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", required=True)
    ap.add_argument("--revocations", required=True)
    ap.add_argument("--answers")
    a = ap.parse_args(argv)
    answers = json.load(open(a.answers)) if a.answers else {}
    res = evaluate(O.read(a.record), R.load(a.revocations), answers)
    for k, (ok, ev) in res.items():
        print("%d. [%s] %s\n      %s" % (k, "yes" if ok else "NO ", CHECKS[k], ev))
    return 0 if all(ok for ok, _ in res.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
