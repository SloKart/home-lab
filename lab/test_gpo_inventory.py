import copy
import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).parent / "03-windows-ad-gpo" / "gpo_inventory.py"
SPEC = importlib.util.spec_from_file_location("lab_gpo_inventory", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GpoInventoryTests(unittest.TestCase):
    def setUp(self):
        self.plan = MODULE.load()

    def test_inventory_separates_implemented_and_planned_controls(self):
        self.assertEqual(MODULE.validate(self.plan), {
            "policies": 8, "implemented_source_or_package": 2, "planned": 6
        })

    def test_domain_root_target_is_rejected(self):
        bad = copy.deepcopy(self.plan)
        bad["policies"][0]["target"] = "DC=ad,DC=slokart,DC=lab"
        with self.assertRaises(ValueError):
            MODULE.validate(bad)

    def test_missing_validation_is_rejected(self):
        bad = copy.deepcopy(self.plan)
        bad["policies"][0]["validation"] = []
        with self.assertRaises(ValueError):
            MODULE.validate(bad)


if __name__ == "__main__":
    unittest.main()
