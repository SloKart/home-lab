import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location('asset_tools', Path(__file__).parent / '10-assets' / 'asset_tools.py')
asset_tools = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(asset_tools)


class AssetToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets, cls.staff = asset_tools.load()

    def test_inventory_validates_and_reconciles(self):
        self.assertEqual(len(self.assets), 20)
        self.assertEqual(len(self.staff), 30)
        self.assertEqual(asset_tools.reconcile(self.assets, self.staff), [])

    def test_assign_and_return_are_reviewed_proposals(self):
        proposal = asset_tools.assignment_proposal(self.assets, self.staff, 'SK-DESK-001', 'sk.jkhan')
        self.assertTrue(proposal['review_required'])
        self.assertEqual(proposal['record']['AssignedSam'], 'sk.jkhan')
        returned = asset_tools.return_proposal(self.assets, 'SK-LT-001')
        self.assertTrue(returned['review_required'])
        self.assertEqual(returned['record']['Status'], 'Spare')

    def test_offboarding_lists_equipment_and_requires_review(self):
        result = asset_tools.offboarding(self.staff, self.assets, 'sk.hr')
        self.assertTrue(result['review_required'])
        self.assertIn('SK-LT-001', result['assets'])
        self.assertIn('disable account through approved identity workflow', result['checklist'])

    def test_warranty_and_replacement_reports_are_date_bounded(self):
        as_of = asset_tools.date('2028-01-01')
        self.assertTrue(asset_tools.warranties(self.assets, as_of))
        upcoming = asset_tools.replacements(self.assets, as_of, 365)
        self.assertTrue(upcoming)


if __name__ == '__main__':
    unittest.main()
