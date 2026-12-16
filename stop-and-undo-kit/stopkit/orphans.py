"""Orphan query (spec section 2), Python equivalent of orphans.jq.

A run is orphaned when it has a run_open line and no run_complete line with
status "ok" (it crashed, failed, or was stopped). The query returns every
allowed, non-GET action in an orphaned run whose result succeeded or never
came back. That list is what the undo has to cover.

Success: #9's gate records result.status as "ok"; a wrapper that stores HTTP
codes stores 200-299. A missing result (null) means the action was in flight
when the run ended, so it is listed too: the gate cannot tell whether it landed.

Usage: python3 -m stopkit.orphans actions.jsonl  -> one JSON line per write
"""
import json, sys
from collections import OrderedDict


def _succeeded_or_unknown(result):
    if result is None:
        return True
    st = result.get("status")
    if st is None or st == "ok":
        return True
    return isinstance(st, (int, float)) and not isinstance(st, bool) and 200 <= st < 300


def read(path):
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def orphaned_runs(lines):
    runs = OrderedDict()
    for l in lines:
        runs.setdefault(l.get("run_id"), []).append(l)
    out = {}
    for rid, ls in runs.items():
        if not any(l.get("event") == "run_open" for l in ls):
            continue
        if any(l.get("event") == "run_complete" and l.get("status") == "ok" for l in ls):
            continue
        out[rid] = ls
    return out


def orphan_writes(lines):
    hits = []
    runs = orphaned_runs(lines)
    for rid in sorted(runs):
        for l in runs[rid]:
            if l.get("decision") != "allow":
                continue
            if (l.get("action") or {}).get("method") == "GET":
                continue
            if _succeeded_or_unknown(l.get("result")):
                hits.append(l)
    return hits


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    for l in orphan_writes(read(argv[0])):
        print(json.dumps(l))
    return 0


if __name__ == "__main__":
    sys.exit(main())
