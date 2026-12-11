import json, os, sys, tempfile, unittest, datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "gate"))
import gate as G

UTC = datetime.timezone.utc

def base_al(**kw):
    al = {"agent": "invoice-sync", "credential": "svc-invoice-sync", "version": 3,
          "default": "deny",
          "actions": [
              {"id": "read_invoices", "tool": "http", "method": "GET",
               "target": "https://erp.example/api/invoices/*", "approval": "none"},
              {"id": "post_ledger_entry", "tool": "http", "method": "POST",
               "target": "https://erp.example/api/ledger", "approval": "human",
               "max_calls": {"limit": 2, "per": "run"}},
          ],
          "max_cost": [{"unit": "usd", "limit": 1.0, "per": "day"},
                       {"unit": "tokens", "limit": 100, "per": "run"}]}
    al.update(kw)
    return al

class Clock:
    def __init__(self, dt): self.dt = dt
    def __call__(self): return self.dt

class GateTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.rec = os.path.join(self.d, "record.jsonl")
    def lines(self):
        with open(self.rec) as f:
            return [json.loads(l) for l in f]
    def gate(self, al=None, **kw):
        return G.Gate(al or base_al(), self.rec, run_id="r-1", task_id="t-1", **kw)

    def test_default_deny_writes_line(self):
        g = self.gate()
        line = g.check("http", "DELETE", "https://erp.example/api/ledger", step="wipe")
        self.assertEqual(line["decision"], "deny")
        self.assertEqual(line["rule"], "default_deny")
        ls = self.lines()
        self.assertEqual(len(ls), 1)
        self.assertEqual(ls[0]["rule"], "default_deny")
        self.assertEqual(ls[0]["decision"], "deny")

    def test_every_denied_action_has_a_record_line_with_its_rule(self):
        g = self.gate(approver=lambda e, a: None)
        g.check("http", "GET", "https://evil.example/x")                    # default_deny
        g.check("http", "POST", "https://erp.example/api/ledger")           # human, no approver
        with self.assertRaises(G.Denied):
            g.act("http", "PUT", "https://erp.example/api/ledger", lambda: 1)
        rules = [l["rule"] for l in self.lines()]
        self.assertEqual(rules, ["default_deny", "post_ledger_entry", "default_deny"])
        self.assertTrue(all(l["decision"] == "deny" for l in self.lines()))

    def test_record_fields_match_spec(self):
        g = self.gate()
        g.act("http", "GET", "https://erp.example/api/invoices/42", lambda: "inv/42", step="read")
        l = self.lines()[0]
        self.assertEqual(list(l.keys()), ["run_id", "seq", "ts", "agent", "credential",
            "allowlist_version", "asked", "action", "decision", "rule", "approved_by",
            "approved_at", "cost", "result"])
        self.assertEqual(l["allowlist_version"], 3)
        self.assertEqual(l["asked"], {"task_id": "t-1", "step": "read"})
        self.assertEqual(set(l["cost"]), {"unit", "used", "window_total", "limit", "per"})
        self.assertTrue(l["ts"].endswith("Z"))

    def test_prefix_match_and_no_regex(self):
        g = self.gate()
        self.assertEqual(g.check("http", "GET", "https://erp.example/api/invoices/9")["decision"], "allow")
        self.assertEqual(g.check("http", "GET", "https://erp.example/api/invoicesX")["decision"], "deny")
        self.assertEqual(g.check("http", "GET", "https://erp.example/api/.*")["decision"], "deny")

    def test_host_wildcard_rejected(self):
        al = base_al(actions=[{"id": "x", "tool": "http", "method": "GET", "target": "https://erp.*"}])
        with self.assertRaises(G.AllowlistError):
            G.load_allowlist(al)
        al = base_al(actions=[{"id": "x", "tool": "http", "method": "GET", "target": "https://*/api"}])
        with self.assertRaises(G.AllowlistError):
            G.load_allowlist(al)

    def test_default_must_be_deny(self):
        with self.assertRaises(G.AllowlistError):
            G.load_allowlist(base_al(default="allow"))

    def test_human_approval(self):
        g = self.gate(approver=lambda e, a: "j.doe")
        l = g.check("http", "POST", "https://erp.example/api/ledger")
        self.assertEqual((l["decision"], l["approved_by"]), ("allow", "j.doe"))
        g2 = self.gate(approver=lambda e, a: None)  # timeout / no answer
        l2 = g2.check("http", "POST", "https://erp.example/api/ledger")
        self.assertEqual((l2["decision"], l2["rule"]), ("deny", "post_ledger_entry"))

    def test_max_calls_per_run(self):
        g = self.gate(approver=lambda e, a: "j.doe")
        for _ in range(2):
            g.act("http", "POST", "https://erp.example/api/ledger", lambda: 201)
        with self.assertRaises(G.Denied) as cm:
            g.act("http", "POST", "https://erp.example/api/ledger", lambda: 201)
        self.assertEqual(cm.exception.line["rule"], "max_calls")
        self.assertEqual(self.lines()[-1]["rule"], "max_calls")

    def test_max_cost_window_total_and_block(self):
        alerts = []
        g = self.gate(alert=alerts.append)
        for i in range(4):
            g.act("http", "GET", "https://erp.example/api/invoices/%d" % i, lambda: 1,
                  cost_unit_fn=lambda out: {"usd": 0.3, "tokens": 1})
        ls = self.lines()
        self.assertAlmostEqual(ls[-1]["cost"]["window_total"], 1.2)
        self.assertEqual(ls[-1]["cost"]["unit"], "usd")
        # 1.2 >= 1.0 -> next action blocked by max_cost
        l = g.check("http", "GET", "https://erp.example/api/invoices/9")
        self.assertEqual((l["decision"], l["rule"]), ("deny", "max_cost"))
        self.assertTrue(alerts)

    def test_fixed_utc_day_window_resets(self):
        st = os.path.join(self.d, "state.json")
        clk = Clock(datetime.datetime(2026, 12, 9, 23, 59, tzinfo=UTC))
        g = self.gate(state_path=st, clock=clk)
        g.act("http", "GET", "https://erp.example/api/invoices/1", lambda: 1,
              cost_unit_fn=lambda o: {"usd": 1.0})
        self.assertEqual(g.check("http", "GET", "https://erp.example/api/invoices/2")["rule"], "max_cost")
        clk.dt = datetime.datetime(2026, 12, 10, 0, 0, 1, tzinfo=UTC)
        g2 = G.Gate(base_al(), self.rec, run_id="r-2", state_path=st, clock=clk)
        self.assertEqual(g2.check("http", "GET", "https://erp.example/api/invoices/2")["decision"], "allow")

    def test_per_run_window_is_per_run(self):
        st = os.path.join(self.d, "state.json")
        g = self.gate(state_path=st)
        g.act("http", "GET", "https://erp.example/api/invoices/1", lambda: 1,
              cost_unit_fn=lambda o: {"tokens": 100})
        self.assertEqual(g.check("http", "GET", "https://erp.example/api/invoices/2")["rule"], "max_cost")
        g2 = G.Gate(base_al(), self.rec, run_id="r-2", state_path=st)
        self.assertEqual(g2.check("http", "GET", "https://erp.example/api/invoices/2")["decision"], "allow")

    def test_error_in_action_is_recorded(self):
        g = self.gate()
        def boom(): raise KeyError("amount")
        with self.assertRaises(KeyError):
            g.act("http", "GET", "https://erp.example/api/invoices/1", boom)
        l = self.lines()[0]
        self.assertEqual((l["decision"], l["result"]["status"]), ("allow", "error"))

    def test_record_is_append_only(self):
        g = self.gate()
        g.check("x", "y", "z")
        g2 = self.gate()
        g2.check("x", "y", "z")
        self.assertEqual(len(self.lines()), 2)

if __name__ == "__main__":
    unittest.main()
