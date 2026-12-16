import json, os, unittest
from _util import al, tmpdir
from stopkit import stopgate as S, revocations as R
import gate as G


class StopGateTests(unittest.TestCase):
    def setUp(self):
        self.d = tmpdir()
        self.rec = os.path.join(self.d, "actions.jsonl")
        self.revs = os.path.join(self.d, "revocations.yaml")

    def lines(self):
        with open(self.rec) as f:
            return [json.loads(l) for l in f]

    def g(self, agent="course-sync", run_id="r-1"):
        return S.StopGate(al(agent), self.rec, self.revs, run_id=run_id, task_id="t-1")

    def test_run_open_is_seq0_and_close_once(self):
        g = self.g()
        g.open_run(step="archive")
        g.act("sql", "POST", "lms/submissions/1", lambda: "ok1")
        self.assertEqual(g.close_run("ok"), "ok")
        self.assertEqual(g.close_run("failed"), "ok")   # second close never writes
        ls = self.lines()
        self.assertEqual(ls[0]["event"], "run_open"); self.assertEqual(ls[0]["seq"], 0)
        done = [l for l in ls if l.get("event") == "run_complete"]
        self.assertEqual(len(done), 1)
        self.assertEqual(done[0]["last_seq"], 1); self.assertEqual(done[0]["seq"], 2)

    def test_revoke_denies_every_new_action_with_a_line(self):
        g = self.g(); g.open_run()
        g.act("sql", "POST", "lms/submissions/1", lambda: "x")
        closed = S.revoke("course-sync", "j.doe", "stop drill", self.revs, self.rec)
        self.assertEqual(closed, ["r-1"])
        for i in range(3):
            with self.assertRaises(G.Denied) as cm:
                g.act("sql", "GET", "lms/submissions/%d" % i, lambda: "x")
            self.assertEqual(cm.exception.line["rule"], "revoked")
        denies = [l for l in self.lines() if l.get("rule") == "revoked"]
        self.assertEqual(len(denies), 3)

    def test_revoke_closes_open_run_as_stopped_and_close_reports_it(self):
        g = self.g(); g.open_run()
        S.revoke("course-sync", "j.doe", "drill", self.revs, self.rec)
        self.assertEqual(g.close_run("ok"), "stopped")
        done = [l for l in self.lines() if l.get("event") == "run_complete"]
        self.assertEqual(len(done), 1)
        self.assertEqual(done[0]["status"], "stopped"); self.assertEqual(done[0]["stopped_by"], "j.doe")

    def test_revoke_leaves_other_agents_alone(self):
        a = self.g("course-sync", "r-a"); a.open_run()
        b = self.g("grade-export", "r-b"); b.open_run()
        S.revoke("course-sync", "j.doe", "drill", self.revs, self.rec)
        self.assertEqual(b.act("sql", "GET", "lms/submissions/1", lambda: "fine"), "fine")
        self.assertEqual(b.close_run("ok"), "ok")

    def test_seq_unique_when_inflight_result_lands_after_revoke(self):
        g = self.g(); g.open_run()
        line = g.check("sql", "POST", "lms/submissions/9")       # in flight
        S.revoke("course-sync", "j.doe", "drill", self.revs, self.rec)
        g.finish(line, {"status": "ok", "ref": None})             # result comes back late
        with self.assertRaises(G.Denied):
            g.act("sql", "GET", "lms/submissions/1", lambda: "x")
        seqs = [l["seq"] for l in self.lines() if "seq" in l]
        self.assertEqual(len(seqs), len(set(seqs)))

    def test_open_run_refused_when_revoked(self):
        S.revoke("course-sync", "j.doe", "drill", self.revs, self.rec)
        with self.assertRaises(G.Denied):
            self.g().open_run()

    def test_record_fields_from_9_unchanged(self):
        g = self.g(); g.open_run()
        g.act("sql", "POST", "lms/submissions/1", lambda: "x")
        allow = [l for l in self.lines() if l.get("decision") == "allow"][0]
        for k in ("run_id", "seq", "ts", "agent", "credential", "allowlist_version", "asked", "action",
                  "decision", "rule", "approved_by", "approved_at", "cost", "result"):
            self.assertIn(k, allow)


class RevocationFileTests(unittest.TestCase):
    def test_spec_yaml_shape_reads_without_pyyaml(self):
        d = tmpdir(); p = os.path.join(d, "r.yaml")
        open(p, "w").write('revocations:            # read by the gate before every action\n'
                           '  - agent: course-sync\n    by: j.doe\n    at: "2026-12-15T19:40:00Z"\n    reason: "stop drill"\n')
        r = R.find(p, "course-sync")
        self.assertEqual(r["by"], "j.doe"); self.assertEqual(r["at"], "2026-12-15T19:40:00Z")
        self.assertIsNone(R.find(p, "other"))

    def test_append_roundtrip_yaml_and_json(self):
        d = tmpdir()
        for name in ("r.yaml", "r.json"):
            p = os.path.join(d, name)
            R.append(p, {"agent": "a", "by": "b", "at": "2026-12-15T00:00:00Z", "reason": "x # y"})
            R.append(p, {"agent": "c", "by": "d", "at": "2026-12-15T00:00:01Z", "reason": "z"})
            self.assertEqual([r["agent"] for r in R.load(p)], ["a", "c"])
            self.assertEqual(R.find(p, "a")["reason"], "x # y")

    def test_missing_file_means_nobody_revoked(self):
        self.assertEqual(R.load("/nonexistent/revocations.yaml"), [])


if __name__ == "__main__":
    unittest.main()
