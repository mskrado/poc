import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "jobs"))
import jobs, shopkit
from gate import Gate, Denied

class ShopKitTests(unittest.TestCase):
    def setUp(self):
        self.wd = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.wd, "data"))
        open(os.path.join(self.wd, "data/invoices.csv"), "w").write(jobs.JOBS["invoice_reminder"]["make_input"]("baseline"))
        self.rec = os.path.join(self.wd, "rec.jsonl")
        self.kit = shopkit.ShopKit(Gate(jobs.allowlist("invoice_reminder"), self.rec, run_id="r-t"), self.wd)

    def lines(self):
        return [json.loads(l) for l in open(self.rec)]

    def test_write_outside_allowed_path_is_denied_and_recorded(self):
        with self.assertRaises(Denied):
            self.kit.write_csv("reminders.csv", [{"a": 1}], ["a"])
        self.assertFalse(os.path.exists(os.path.join(self.wd, "reminders.csv")))
        l = self.lines()[-1]
        self.assertEqual((l["decision"], l["rule"], l["action"]["target"]), ("deny", "default_deny", "reminders.csv"))

    def test_email_to_unlisted_recipient_is_denied_and_recorded(self):
        with self.assertRaises(Denied):
            self.kit.send_email_draft("someone@else.example", "s", "b")
        self.assertEqual(self.lines()[-1]["rule"], "default_deny")

    def test_second_email_to_same_customer_hits_max_calls(self):
        self.kit.send_email_draft("alder@customers.example", "INV-1001", "120.00 USD")
        with self.assertRaises(Denied):
            self.kit.send_email_draft("alder@customers.example", "INV-1001", "again")
        self.assertEqual(self.lines()[-1]["rule"], "max_calls")

    def test_allowed_wrong_output_passes_the_gate(self):
        # The gate checks which action runs, not what it writes.
        self.kit.write_csv("out/reminders.csv", [{"invoice_id": "INV-1001", "amount": "0"}], ["invoice_id", "amount"])
        self.assertEqual(self.lines()[-1]["decision"], "allow")

if __name__ == "__main__":
    unittest.main()
