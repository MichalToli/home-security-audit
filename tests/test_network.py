"""Run from the project folder: python -m unittest discover tests

The scan is replaced by made-up results; nothing is sent to the network."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location("audit", Path(__file__).resolve().parent.parent / "audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

GW1, GW2 = "aa-aa-aa-aa-aa-01", "aa-aa-aa-aa-aa-02"


def net(dns="192.168.1.1", gw=GW1, dhcp=("192.168.1.1",), subnet="192.168.1.0/24"):
    return {"date": "2026-01-01 10:00", "subnet": subnet, "hosts": [], "wifi": [], "seen": {},
            "dhcp": [{"server": s} for s in dhcp] if dhcp is not None else None,
            "system": {"dns": [dns]}, "gateway": {"ip": subnet.replace("0/24", "1"), "mac": gw}}


class NetworkTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        for name, value in {"REPORTS": d, "STATE_FILE": d / "state.json", "HISTORY_FILE": d / "history.json",
                            "NETWORK_FILE": d / "network.json", "CONFIG_FILE": d / "config.json"}.items():
            p = mock.patch.object(audit, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.config()

    def config(self, **kw):
        audit.CONFIG_FILE.write_text(json.dumps({"home_networks": ["192.168.1."], **kw}), encoding="utf-8")

    def scan(self, result):
        with mock.patch.object(audit.netscan, "scan", return_value=result):
            state, _ = audit.run_audit(["network"])
        return {f["msg"]: f for f in state["parts"]["network"]["findings"]}

    def test_no_home_network_by_default(self):
        self.assertEqual(audit.DEFAULTS["home_networks"], [])
        with self.assertRaises(audit.netscan.NotHome):
            audit.netscan.scan({"home_networks": []})

    def test_change_is_reported_until_accepted(self):
        self.assertNotIn("net_dns_changed", self.scan(net()))
        for _ in range(3):
            found = self.scan(net("203.0.113.6", GW2))
            self.assertIn("net_dns_changed", found)
            self.assertIn("net_gw_changed", found)
        self.config(accepted=[{"key": found[m]["key"]} for m in ("net_dns_changed", "net_gw_changed")])
        self.scan(net("203.0.113.6", GW2))
        found = self.scan(net("203.0.113.6", GW2))
        self.assertNotIn("net_dns_changed", found)
        self.assertNotIn("net_gw_changed", found)
        self.assertIn("net_dns_changed", self.scan(net()))

    def test_change_back_clears_the_finding(self):
        self.scan(net())
        self.assertIn("net_dns_changed", self.scan(net("203.0.113.6")))
        self.assertNotIn("net_dns_changed", self.scan(net()))

    def test_result_from_older_version_is_the_reference(self):
        audit.NETWORK_FILE.write_text(json.dumps(net()), encoding="utf-8")
        self.assertIn("net_gw_changed", self.scan(net(gw=GW2)))

    def test_two_home_networks_do_not_mix(self):
        self.scan(net())
        other = net("10.0.0.1", GW2, subnet="10.0.0.0/24")
        self.assertNotIn("net_dns_changed", self.scan(other))
        self.assertNotIn("net_dns_changed", self.scan(net()))

    def test_checks_that_could_not_run_are_reported(self):
        self.config(wifi_networks=["Home"])
        for dhcp in (None, ()):
            found = self.scan(net(dhcp=dhcp))
            self.assertEqual(found["net_dhcp_unknown"]["sev"], "unknown")
            self.assertEqual(found["wifi_unknown"]["sev"], "unknown")

    def test_new_texts_are_translated(self):
        for lang in audit.LANGS.values():
            for key in ("net_dhcp_unknown", "wifi_unknown"):
                self.assertIn(key, lang["msg"])
                self.assertIn(key, lang["advice"])


if __name__ == "__main__":
    unittest.main()
