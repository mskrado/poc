import json, os, unittest
from _util import al, tmpdir
from stopkit import stopgate as S, staged as ST


class StagedTests(unittest.TestCase):
    def setUp(self):
        d = tmpdir()
        self.rec, self.revs, self.db = (os.path.join(d, n) for n in ("a.jsonl", "r.yaml", "live.db"))
        self.t = ST.StagedTable(self.db, "grades")

    def run_agent(self, run_id, n, close=None):
        g = S.StopGate(al(), self.rec, self.revs, staged=True, run_id=run_id)
        g.open_run()
        for i in range(n):
            g.act("sql", "POST", "lms/submissions/%d" % i, lambda i=i: self.t.stage(run_id, "upsert", "k%d" % i, {"g": i}))
        if close:
            g.close_run(close)
        return g

    def test_nothing_reaches_live_until_promoted(self):
        self.run_agent("r-1", 3, close="ok")
        self.assertEqual(self.t.live_count(), 0)
        self.assertEqual(self.t.promote("r-1", self.rec, "svc-promoter", "svc-course-sync"), 3)
        self.assertEqual(self.t.live_count(), 3)
        stages = [json.loads(l).get("stage") for l in open(self.rec)]
        self.assertEqual(stages.count("staged"), 3); self.assertIn("promoted", stages)

    def test_promote_refused_for_agent_credential(self):
        self.run_agent("r-1", 1, close="ok")
        with self.assertRaises(ST.PromotionRefused):
            self.t.promote("r-1", self.rec, "svc-course-sync", "svc-course-sync")

    def test_promote_refused_unless_ok(self):
        self.run_agent("r-open", 1)
        with self.assertRaises(ST.PromotionRefused):
            self.t.promote("r-open", self.rec, "svc-promoter", "svc-course-sync")
        self.run_agent("r-stop", 2)
        S.revoke("course-sync", "j.doe", "drill", self.revs, self.rec)
        with self.assertRaises(ST.PromotionRefused):
            self.t.promote("r-stop", self.rec, "svc-promoter", "svc-course-sync")

    def test_discard_stopped_run(self):
        self.run_agent("r-stop", 4)
        S.revoke("course-sync", "j.doe", "drill", self.revs, self.rec)
        self.assertEqual(self.t.discard("r-stop", self.rec, by="j.doe"), 4)
        self.assertEqual(self.t.staged_count("r-stop"), 0); self.assertEqual(self.t.live_count(), 0)
        self.assertIn("discarded", [json.loads(l).get("stage") for l in open(self.rec)])

    def test_discard_crashed_run_needs_flag(self):
        self.run_agent("r-crash", 2)
        with self.assertRaises(ST.PromotionRefused):
            self.t.discard("r-crash", self.rec, by="j.doe")
        self.assertEqual(self.t.discard("r-crash", self.rec, by="j.doe", allow_open=True), 2)


if __name__ == "__main__":
    unittest.main()
