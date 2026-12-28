import csv
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).parent / '03-windows-ad-gpo' / 'company'


class CompanyPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / 'STAFF.CSV').open(newline='', encoding='utf-8') as handle:
            cls.rows = list(csv.DictReader(handle))
        cls.ps1 = (ROOT / 'COMPANY.PS1').read_text(encoding='utf-8')
        cls.lifecycle = (ROOT / 'IDENTITY-LIFECYCLE.PS1').read_text(encoding='utf-8')

    def test_roster_is_complete_and_unique(self):
        self.assertEqual(len(self.rows), 30)
        self.assertEqual(len({row['Sam'] for row in self.rows}), 30)
        self.assertEqual(len({row['EmployeeId'] for row in self.rows}), 30)
        self.assertEqual({row['Dept'] for row in self.rows}, {'Executive', 'HR', 'Finance', 'IT', 'Engineering', 'Operations'})

    def test_manager_references_form_a_rooted_hierarchy(self):
        names = {row['Sam'] for row in self.rows}
        managers = {row['Sam']: row['ManagerSam'] for row in self.rows}
        for employee, manager in managers.items():
            self.assertTrue(not manager or manager in names)
            self.assertNotEqual(employee, manager)
        for employee in names:
            seen = set()
            current = employee
            while managers[current]:
                self.assertNotIn(current, seen)
                seen.add(current)
                current = managers[current]

    def test_contact_and_identity_fields_are_fictional_and_well_formed(self):
        for row in self.rows:
            self.assertRegex(row['EmployeeId'], r'^SK-\d{3}$')
            self.assertRegex(row['Email'], r'^[a-z0-9.]+@ad\.slokart\.lab$')
            self.assertRegex(row['Extension'], r'^2[1-6]\d{2}$')
            self.assertNotRegex(row['Email'], r'@(gmail|outlook|hotmail)\.')

    def test_company_script_has_scope_and_explicit_removal_guard(self):
        self.assertIn("ValidateSet('Preview','Apply','Verify','Transfer','Return','Disable','Remove')", self.ps1)
        self.assertIn("Description -ne $label", self.ps1)
        self.assertIn("Confirm-Action 'REMOVE-SK-DEMO'", self.ps1)
        self.assertIn("SK-COMPANY-OWNED", self.ps1)
        self.assertNotIn('Set-GPRegistryValue -Name $policy -Key HKLM', self.ps1)

    def test_lifecycle_script_is_scoped_and_supports_whatif(self):
        self.assertIn('[CmdletBinding(SupportsShouldProcess=$true', self.lifecycle)
        self.assertIn("$rootName='SK-Demo'", self.lifecycle)
        self.assertIn('Get-OwnedUser', self.lifecycle)
        for operation in ('New', 'Transfer', 'SetManager', 'Disable', 'Enable', 'Unlock', 'ResetPassword', 'ExportAccessReview'):
            self.assertIn(operation, self.lifecycle)
        self.assertNotRegex(self.lifecycle, r'(?i)(password|secret)\s*=\s*[\'\"]')


if __name__ == '__main__':
    unittest.main()
