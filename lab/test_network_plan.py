import copy
import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).parent / "02-network-firewall-vpn" / "network_plan.py"
SPEC = importlib.util.spec_from_file_location("lab_network_plan", MODULE_PATH)
network_plan = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(network_plan)


class NetworkPlanTests(unittest.TestCase):
    def setUp(self):
        self.plan = network_plan.load()

    def test_plan_is_valid_and_has_expected_controls(self):
        self.assertEqual(network_plan.validate(self.plan), {
            "zones": 6, "tagged_vlans": 4, "rules": 9, "default_deny_last": True
        })

    def test_overlapping_zone_is_rejected(self):
        bad = copy.deepcopy(self.plan)
        bad["zones"][1]["cidr"] = "10.10.10.0/25"
        with self.assertRaises(ValueError):
            network_plan.validate(bad)

    def test_physical_uplink_is_rejected(self):
        bad = copy.deepcopy(self.plan)
        bad["physical_uplink"] = True
        with self.assertRaises(ValueError):
            network_plan.validate(bad)

    def test_attack_allow_and_default_deny_order_are_rejected(self):
        bad = copy.deepcopy(self.plan)
        bad["rules"][7]["action"] = "allow"
        with self.assertRaises(ValueError):
            network_plan.validate(bad)
        bad = copy.deepcopy(self.plan)
        bad["rules"].reverse()
        with self.assertRaises(ValueError):
            network_plan.validate(bad)


if __name__ == "__main__":
    unittest.main()
