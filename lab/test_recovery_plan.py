import copy
import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).parent / "08-backup-recovery" / "recovery_plan.py"
SPEC = importlib.util.spec_from_file_location("lab_recovery_plan", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class RecoveryPlanTests(unittest.TestCase):
    def setUp(self):
        self.plan = MODULE.load()

    def test_plan_covers_recovery_objectives(self):
        result = MODULE.validate(self.plan)
        self.assertEqual(result["services"], 5)
        self.assertEqual(result["max_rto_hours"], 8)
        self.assertFalse(result["snapshots_are_backups"])

    def test_snapshot_only_restore_is_rejected(self):
        bad = copy.deepcopy(self.plan)
        bad["snapshots_are_backups"] = True
        with self.assertRaises(ValueError):
            MODULE.validate(bad)

    def test_missing_validation_step_is_rejected(self):
        bad = copy.deepcopy(self.plan)
        bad["services"][0]["restore_steps"] = ["restore the copy", "start the service", "record the result"]
        with self.assertRaises(ValueError):
            MODULE.validate(bad)


if __name__ == "__main__":
    unittest.main()
