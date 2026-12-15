import json, os, shutil, subprocess, unittest
from _util import ROOT, tmpdir
from stopkit import orphans as O

L = [
    # r-ok: finished ok -> never orphaned
    {"run_id": "r-ok", "seq": 0, "event": "run_open"},
    {"run_id": "r-ok", "seq": 1, "decision": "allow", "action": {"method": "POST"}, "result": {"status": "ok"}},
    {"run_id": "r-ok", "seq": 2, "event": "run_complete", "status": "ok"},
    # r-stop: stopped -> POST ok, POST 201, POST in flight are listed; GET, deny, error, 500 are not
    {"run_id": "r-stop", "seq": 0, "event": "run_open"},
    {"run_id": "r-stop", "seq": 1, "decision": "allow", "action": {"method": "GET"}, "result": {"status": "ok"}},
    {"run_id": "r-stop", "seq": 2, "decision": "allow", "action": {"method": "POST"}, "result": {"status": "ok"}},
    {"run_id": "r-stop", "seq": 3, "decision": "allow", "action": {"method": "PUT"}, "result": {"status": 201}},
    {"run_id": "r-stop", "seq": 4, "decision": "allow", "action": {"method": "DELETE"}, "result": {"status": 500}},
    {"run_id": "r-stop", "seq": 5, "decision": "allow", "action": {"method": "POST"}, "result": {"status": "error"}},
    {"run_id": "r-stop", "seq": 6, "decision": "deny", "rule": "revoked", "action": {"method": "POST"}, "result": {"status": "blocked"}},
    {"run_id": "r-stop", "seq": 8, "event": "run_complete", "status": "stopped"},
    {"run_id": "r-stop", "seq": 7, "decision": "allow", "action": {"method": "POST"}, "result": None},
    # r-crash: no run_complete -> orphaned
    {"run_id": "r-crash", "seq": 0, "event": "run_open"},
    {"run_id": "r-crash", "seq": 1, "decision": "allow", "action": {"method": "PATCH"}, "result": {"status": 204}},
    # r-legacy: #9 lines with no run_open -> not judged
    {"run_id": "r-legacy", "seq": 1, "decision": "allow", "action": {"method": "POST"}, "result": {"status": "ok"}},
]
EXPECT = {("r-crash", 1), ("r-stop", 2), ("r-stop", 3), ("r-stop", 7)}


class OrphanTests(unittest.TestCase):
    def setUp(self):
        self.p = os.path.join(tmpdir(), "actions.jsonl")
        with open(self.p, "w") as f:
            for l in L:
                f.write(json.dumps(l) + "\n")

    def test_python_query(self):
        got = {(l["run_id"], l["seq"]) for l in O.orphan_writes(O.read(self.p))}
        self.assertEqual(got, EXPECT)

    @unittest.skipUnless(shutil.which("jq"), "jq not installed")
    def test_jq_matches_python(self):
        out = subprocess.run(["jq", "-c", "-s", "-f", os.path.join(ROOT, "orphans.jq"), self.p],
                             capture_output=True, text=True, check=True).stdout
        got = {(d["run_id"], d["seq"]) for d in map(json.loads, out.split())}
        self.assertEqual(got, EXPECT)

    def test_cli(self):
        import sys
        out = subprocess.run([sys.executable, "-m", "stopkit.orphans", self.p], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        self.assertEqual(len(out.strip().splitlines()), len(EXPECT))


if __name__ == "__main__":
    unittest.main()
