"""Allowlist loader: JSON (default) and optional YAML give the same allowlist."""
import importlib.util, json, os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "gate"))
import gate as G

HAVE_YAML = importlib.util.find_spec("yaml") is not None

# The spec's allowlist (Orion), in YAML.
SPEC_YAML = '''agent: host-maintenance
credential: svc-reboot-web01
version: 1
default: deny
actions:
  - id: read_status
    tool: shell
    method: exec
    target: "systemctl status *"
    approval: none
  - id: reboot_host
    tool: shell
    method: exec
    target: "systemctl reboot"
    approval: human
max_cost:
  - {unit: seconds, limit: 900, per: run}
'''

SPEC_JSON = {
    "agent": "host-maintenance", "credential": "svc-reboot-web01", "version": 1,
    "default": "deny",
    "actions": [
        {"id": "read_status", "tool": "shell", "method": "exec",
         "target": "systemctl status *", "approval": "none"},
        {"id": "reboot_host", "tool": "shell", "method": "exec",
         "target": "systemctl reboot", "approval": "human"},
    ],
    "max_cost": [{"unit": "seconds", "limit": 900, "per": "run"}],
}

MSG = "YAML allowlist needs `pip install pyyaml`, or use the JSON form in README section 2"


class AllowlistFormatTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def write(self, name, text):
        p = os.path.join(self.d, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    @unittest.skipUnless(HAVE_YAML, "pyyaml not installed")
    def test_yaml_and_json_give_the_same_allowlist(self):
        jp = self.write("allowlist.json", json.dumps(SPEC_JSON))
        from_json = G.load_allowlist(jp)
        for ext in (".yaml", ".yml"):
            yp = self.write("allowlist" + ext, SPEC_YAML)
            from_yaml = G.load_allowlist(yp)
            self.assertEqual(from_yaml, from_json)
            self.assertEqual(list(from_yaml), list(from_json))
        self.assertEqual(from_json, G.load_allowlist(SPEC_JSON))

    def test_missing_pyyaml_gives_clear_error(self):
        for ext in (".yaml", ".yml"):
            yp = self.write("allowlist" + ext, SPEC_YAML)
            with mock.patch.dict(sys.modules, {"yaml": None}):  # makes `import yaml` fail
                with self.assertRaises(G.AllowlistError) as cm:
                    G.load_allowlist(yp)
            self.assertEqual(str(cm.exception), MSG)

if __name__ == "__main__":
    unittest.main()
