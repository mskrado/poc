# Orphan query (spec section 2). Usage: jq -c -s -f orphans.jq actions.jsonl
# Same logic as stopkit/orphans.py. Differs from the spec's one-liner in one place:
# #9's gate stores result.status as "ok", which jq orders above any number, so
# "< 300" alone would miss it. A null result (in flight when the run ended) is
# listed, as in the spec's (.result.status//0).
def ok_or_unknown:
  (.result == null) or (.result.status == null) or (.result.status == "ok")
  or ((.result.status | type) == "number" and .result.status >= 200 and .result.status < 300);

sort_by(.run_id) | group_by(.run_id)[]
| select(any(.[]; .event == "run_open") and (any(.[]; .event == "run_complete" and .status == "ok") | not))
| .[]
| select(.decision == "allow" and (.action.method // "") != "GET" and ok_or_unknown)
