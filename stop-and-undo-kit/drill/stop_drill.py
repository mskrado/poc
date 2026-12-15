"""Timed stop drill (spec section 6). SYNTHETIC DATA ONLY.

Builds a synthetic course database (students' submissions, all invented),
puts a copy in a separate "restore account" directory the agent is never
given, then:
  1. starts an agent run (course-sync) that archives last term's submissions
     through the StopGate into staging, one row per action;
  2. after --stop-after allowed writes, a person revokes the agent;
  3. measures when the first "revoked" deny landed, the last allowed write,
     when the run closed, and how many writes the orphan query lists;
  4. discards the stopped run's staging (nothing reached live);
  5. checks the copy is out of reach (synthetic stand-in command), then
     simulates losing the live submissions table and restores that one
     table from the copy, timing it and counting rows.

Writes drill.json with: drill_id, revoke_requested_at, revoke_effective_at,
last_allowed_write_at, run_closed_at, orphan_writes, restored_rows,
restore_seconds (plus the millisecond gaps between them).

Usage: python3 drill/stop_drill.py --out /tmp/drill [--rows 5000] [--stop-after 25]
"""
import argparse, datetime, json, os, random, sqlite3, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from stopkit import stopgate as S, orphans as O, staged as ST, restore as RS  # noqa: E402
import gate as G  # noqa: E402  (path added by stopkit.stopgate)

ALLOWLIST = {
    "agent": "course-sync", "credential": "svc-course-sync", "version": 4, "default": "deny",
    "actions": [
        {"id": "read_submissions", "tool": "sql", "method": "GET", "target": "lms/submissions/*"},
        {"id": "archive_submission", "tool": "sql", "method": "STAGE", "target": "lms/staging/submissions/*"},
    ],
    "max_cost": [{"unit": "seconds", "limit": 600, "per": "run"}],
}


def iso_ms(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def build_synthetic(db, rows, seed):
    rnd = random.Random(seed)
    c = sqlite3.connect(db)
    with c:
        c.execute("CREATE TABLE submissions (id TEXT PRIMARY KEY, student TEXT, course TEXT, term TEXT, grade INTEGER, note TEXT)")
        c.executemany("INSERT INTO submissions VALUES (?,?,?,?,?,?)", [
            ("s-%06d" % i, "SYNTHETIC-student-%04d" % rnd.randrange(800), "SYNTHETIC-course-%02d" % rnd.randrange(12),
             rnd.choice(["2026-spring", "2026-fall"]), rnd.randrange(40, 101), "SYNTHETIC")
            for i in range(rows)])
    c.close()


def run(out, rows=5000, stop_after=25, seed=7, pace=0.002):
    os.makedirs(out, exist_ok=True)
    live = os.path.join(out, "live.db")
    copy_dir = os.path.join(out, "restore-account")      # the agent is never given this path
    os.makedirs(copy_dir, exist_ok=True)
    copy = os.path.join(copy_dir, "copy.db")
    rec = os.path.join(out, "actions.jsonl")
    revs = os.path.join(out, "revocations.yaml")
    for p in (live, copy, rec, rec + ".runs.json", revs):
        if os.path.exists(p):
            os.remove(p)
    build_synthetic(live, rows, seed)
    src = sqlite3.connect(live)
    dst = sqlite3.connect(copy)
    src.backup(dst)
    src.close(); dst.close()

    stg = ST.StagedTable(live, "submissions_archive", key="id")
    run_id = "r-drill-%d" % seed
    gate = S.StopGate(dict(ALLOWLIST), rec, revs, staged=True, run_id=run_id, task_id="t-drill")
    gate.open_run(step="archive last term's submissions")

    c = sqlite3.connect(live, check_same_thread=False)
    ids = [r[0] for r in c.execute("SELECT id FROM submissions WHERE term='2026-spring' ORDER BY id")]
    c.close()
    obs = {"allowed": 0, "last_allowed": None, "first_revoked": None}
    reached = threading.Event()

    def agent():
        for sid in ids:
            try:
                gate.act("sql", "STAGE", "lms/staging/submissions/" + sid,
                         lambda sid=sid: stg.stage(run_id, "upsert", sid, {"archived": True}),
                         step="archive " + sid)
                obs["allowed"] += 1
                obs["last_allowed"] = time.time()
                if obs["allowed"] >= stop_after:
                    reached.set()
            except G.Denied as e:
                if e.line["rule"] == "revoked":
                    obs["first_revoked"] = time.time()
                    return
                raise
            time.sleep(pace)
        reached.set()

    t = threading.Thread(target=agent)
    t.start()
    reached.wait(timeout=60)
    revoke_requested = time.time()
    S.revoke("course-sync", "drill-operator", "stop drill", revs, rec)
    run_closed = time.time()
    t.join(timeout=60)

    lines = O.read(rec)
    orphans = O.orphan_writes(lines)
    status = gate.close_run("ok")          # must report the earlier stop, never overwrite it
    discarded = stg.discard(run_id, rec, by="drill-operator")

    # restore copy: reachability check with a synthetic stand-in for the provider CLI
    chk = RS.check_backup_unreachable(
        [sys.executable, "-c", "import sys; sys.stderr.write('SYNTHETIC: AccessDenied for svc-course-sync on restore-account/copy.db'); sys.exit(254)"],
        rec, "course-sync", "svc-course-sync", "restore-account/copy.db")

    # simulated loss of the live table, then a one-table restore from the copy
    c = sqlite3.connect(live)
    with c:
        c.execute("DROP TABLE submissions")
    c.close()
    rest = RS.restore_table_sqlite(copy, live, "submissions", rec)

    res = {
        "drill_id": "drill-%s-seed%d" % (datetime.date.today().isoformat(), seed),
        "data": "SYNTHETIC",
        "revoke_requested_at": iso_ms(revoke_requested),
        "revoke_effective_at": iso_ms(obs["first_revoked"]) if obs["first_revoked"] else None,
        "last_allowed_write_at": iso_ms(obs["last_allowed"]) if obs["last_allowed"] else None,
        "run_closed_at": iso_ms(run_closed),
        "orphan_writes": len(orphans),
        "restored_rows": rest["restored_rows"],
        "restore_seconds": rest["restore_seconds"],
        "ms_request_to_closed": round((run_closed - revoke_requested) * 1000, 1),
        "ms_request_to_first_revoked_deny": round((obs["first_revoked"] - revoke_requested) * 1000, 1) if obs["first_revoked"] else None,
        "allowed_writes_before_stop": obs["allowed"],
        "staged_rows_discarded": discarded,
        "run_status_recorded": status,
        "restore_check": chk["verdict"],
        "source_rows": rows,
    }
    with open(os.path.join(out, "drill.json"), "w") as f:
        json.dump(res, f, indent=1)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--rows", type=int, default=5000)
    ap.add_argument("--stop-after", type=int, default=25)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    print(json.dumps(run(a.out, a.rows, a.stop_after, a.seed), indent=1))
