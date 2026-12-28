import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).parent / '01-virtualization-kvm' / 'resource_plan.py'
SPEC = importlib.util.spec_from_file_location('resource_plan', MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ResourcePlanTests(unittest.TestCase):
    def test_profiles_fit_host_reserve(self):
        plan = MODULE.load_plan()
        summaries = MODULE.profile_summary(plan)
        self.assertEqual(summaries['core']['memory_gib'], 14)
        self.assertEqual(summaries['security']['memory_gib'], 70)
        self.assertLessEqual(summaries['security']['memory_gib'], 80)

    def test_future_guests_are_explicitly_planned(self):
        plan = MODULE.load_plan()
        self.assertEqual(plan['guests']['FS01']['status'], 'planned')
        self.assertEqual(plan['guests']['WS02']['status'], 'planned')
        self.assertEqual(plan['guests']['SOC01']['status'], 'ready')


if __name__ == '__main__':
    unittest.main()
