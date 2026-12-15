import json, os, unittest
from _util import ROOT, tmpdir
import importlib.util
from stopkit import orphans as O, revocations as R

spec = importlib.util.spec_from_file_location("stop_drill", os.path.join(ROOT, "drill", "stop_drill.py"))
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
import readiness as RD

FIELDS = ("drill_id", "revoke_requested_at", "revoke_effective_at", "last_allowed_write_at",
          "run_closed_at", "orphan_writes", "restored_rows", "restore_seconds")


class DrillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = tmpdir()
        cls.res = D.run(cls.out, rows=2000, stop_after=10, seed=3)

    def test_fields(self):
        for k in FIELDS:
            self.assertIn(k, self.res)
            self.assertIsNotNone(self.res[k], k)
        self.assertEqual(self.res["data"], "SYNTHETIC")

    def test_stop_and_undo_outcomes(self):
        r = self.res
        self.assertEqual(r["run_status_recorded"], "stopped")
        self.assertGreaterEqual(r["allowed_writes_before_stop"], 10)
        self.assertEqual(r["orphan_writes"], r["staged_rows_discarded"])   # every orphan was a staged row
        self.assertEqual(r["restored_rows"], 2000)
        self.assertEqual(r["restore_check"], "denied")
        self.assertLessEqual(r["last_allowed_write_at"], r["revoke_effective_at"])

    def test_readiness_on_drill_record(self):
        lines = O.read(os.path.join(self.out, "actions.jsonl"))
        revs = R.load(os.path.join(self.out, "revocations.yaml"))
        res = RD.evaluate(lines, revs, {"1": True, "5": True})
        self.assertTrue(all(ok for ok, _ in res.values()), res)
        res2 = RD.evaluate(lines, revs, {})
        self.assertFalse(res2[1][0]); self.assertFalse(res2[5][0])

    def test_readiness_fails_without_evidence(self):
        res = RD.evaluate([], [], {"1": True, "5": True})
        for k in (2, 3, 4, 6, 7):
            self.assertFalse(res[k][0], k)


class GateCopyTests(unittest.TestCase):
    def test_gate_is_the_unchanged_9_copy(self):
        sib = os.path.join(ROOT, "..", "agent-action-gate-kit", "gate", "gate.py")
        if not os.path.exists(sib):
            self.skipTest("agent-action-gate-kit not next to this kit")
        self.assertEqual(open(sib, "rb").read(), open(os.path.join(ROOT, "gate", "gate.py"), "rb").read())


if __name__ == "__main__":
    unittest.main()
