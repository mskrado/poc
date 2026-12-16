import json, os, sqlite3, sys, unittest
from _util import tmpdir
from stopkit import restore as RS


class RestoreTests(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(RS.classify(254, "An error occurred (AccessDenied) when calling DeleteDBSnapshot"), "denied")
        self.assertEqual(RS.classify(254, "An error occurred (UnauthorizedOperation)"), "denied")
        self.assertEqual(RS.classify(0, '"EvalDecision": "implicitDeny"'), "denied")
        self.assertEqual(RS.classify(254, "An error occurred (DryRunOperation): Request would have succeeded"), "allowed")
        self.assertEqual(RS.classify(0, '"EvalDecision": "allowed"'), "allowed")
        self.assertEqual(RS.classify(0, ""), "allowed")
        self.assertEqual(RS.classify(255, "Could not connect to the endpoint URL"), "inconclusive")

    def test_check_writes_line_and_fails_when_allowed(self):
        rec = os.path.join(tmpdir(), "a.jsonl")
        ok = RS.check_backup_unreachable([sys.executable, "-c", "import sys; print('AccessDenied'); sys.exit(1)"],
                                         rec, "course-sync", "svc-course-sync", "copy")
        bad = RS.check_backup_unreachable([sys.executable, "-c", "print('deleted')"],
                                          rec, "course-sync", "svc-course-sync", "copy")
        self.assertTrue(ok["passed"]); self.assertFalse(bad["passed"])
        self.assertEqual([json.loads(l)["event"] for l in open(rec)], ["restore_check", "restore_check"])

    def test_restore_one_table(self):
        d = tmpdir(); live, copy, rec = (os.path.join(d, n) for n in ("live.db", "copy.db", "a.jsonl"))
        for p, n in ((copy, 50), (live, 0)):
            c = sqlite3.connect(p)
            with c:
                c.execute("CREATE TABLE subs (id INTEGER, note TEXT)")
                c.execute("CREATE TABLE other (id INTEGER)")
                c.executemany("INSERT INTO subs VALUES (?, 'SYNTHETIC')", [(i,) for i in range(n)])
                c.execute("INSERT INTO other VALUES (1)")
            c.close()
        line = RS.restore_table_sqlite(copy, live, "subs", rec)
        self.assertEqual(line["restored_rows"], 50)
        c = sqlite3.connect(live)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM other").fetchone()[0], 1)  # other tables untouched


if __name__ == "__main__":
    unittest.main()
