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
        cls.preflight = (ROOT / 'PREFLIGHT.PS1').read_text(encoding='utf-8')
        cls.ad_validation = (ROOT / 'AD-VALIDATION.PS1').read_text(encoding='utf-8')
        cls.ws_validation = (ROOT / 'WS-VALIDATION.PS1').read_text(encoding='utf-8')
        cls.evidence_capture = (ROOT / 'CAPTURE-LIVE-EVIDENCE.PS1').read_text(encoding='utf-8')
        cls.cmdlets = (ROOT / 'IDENTITY-CMDLETS.PS1').read_text(encoding='utf-8')
        cls.workflows = (ROOT / 'IDENTITY-WORKFLOWS.md').read_text(encoding='utf-8')
        cls.builder = (ROOT / 'build.py').read_text(encoding='utf-8')

    def test_roster_is_complete_and_unique(self):
        self.assertEqual(len(self.rows), 30)
        self.assertEqual(len({row['Sam'] for row in self.rows}), 30)
        self.assertEqual(len({row['EmployeeId'] for row in self.rows}), 30)
        self.assertEqual({row['Dept'] for row in self.rows}, {'Executive', 'HR', 'Finance', 'IT', 'Engineering', 'Operations'})
        contractors = [row for row in self.rows if row['EmploymentStatus'] == 'Contractor']
        self.assertEqual(len(contractors), 1)
        self.assertEqual(contractors[0]['AccessRole'], 'Engineering-Contractor')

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

    def test_company_script_validates_real_group_and_file_permissions(self):
        self.assertIn('Get-ADGroupMember -Identity $l', self.ps1)
        self.assertIn('Get-SmbShareAccess -Name "SK-$d"', self.ps1)
        self.assertIn('Get-Acl -LiteralPath "$folder\\$d"', self.ps1)

    def test_logon_mapping_selects_one_department_for_the_signed_in_user(self):
        self.assertIn('%LOGONSERVER%\\SK-$d', self.ps1)
        self.assertIn('%USERNAME%', self.ps1)
        self.assertIn("if exist S:\\ exit /b 0", self.ps1)
        self.assertNotIn('$map+="if exist $unc\\Welcome.txt', self.ps1)

    def test_read_only_preflight_and_media_include_all_operator_inputs(self):
        self.assertIn('No changes were made', self.preflight)
        self.assertIn('Get-ADDomainController -Filter *', self.preflight)
        self.assertIn('SYSVOL Policies path', self.preflight)
        self.assertIn("'PREFLIGHT.PS1'", self.builder)
        self.assertIn("'PREFLIGHT.CMD'", self.builder)
        self.assertIn("'AD-VALIDATION.PS1'", self.builder)
        self.assertIn("'WS-VALIDATION.PS1'", self.builder)
        self.assertIn("'AD-VALIDATION.CMD'", self.builder)
        self.assertIn("'WS-VALIDATION.CMD'", self.builder)

    def test_windows_native_validation_is_read_only_and_scoped(self):
        for script, host, mutation in ((self.ad_validation, 'DC01', 'New-'), (self.ws_validation, 'WS01', 'Add-')):
            self.assertIn("No changes were made", script)
            self.assertIn("COMPUTERNAME -ne '%s'" % host, script)
            self.assertNotIn(mutation + 'AD', script)
        self.assertIn('dcdiag.exe', self.ad_validation)
        self.assertIn('Test-ComputerSecureChannel', self.ws_validation)

    def test_live_evidence_capture_is_scoped_and_avoids_sensitive_collection(self):
        self.assertIn("ValidateSet('DC01', 'WS01', 'FS01')", self.evidence_capture)
        self.assertIn('Export-Csv', self.evidence_capture)
        self.assertIn('No system state was changed', self.evidence_capture)
        self.assertNotRegex(self.evidence_capture, r'(?i)(Read-Host|Get-WinEvent|wevtutil|Get-NetAdapter)')
        self.assertIn("'CAPTURE-LIVE-EVIDENCE.PS1'", self.builder)

    def test_demo_documents_are_synthetic_and_packaged(self):
        documents = sorted((ROOT / 'DEMO-DOCUMENTS').glob('*.txt'))
        self.assertGreaterEqual(len(documents), 4)
        self.assertIn("'DEMO-' + document.name", self.builder)
        for document in documents:
            self.assertIn('FICTIONAL', document.read_text(encoding='utf-8').upper())
            self.assertNotRegex(document.read_text(encoding='utf-8'), r'(?i)(ssn\s*:|password\s*=|medical record\s*:|real customer\s*:|api[_ -]?key\s*=)')

    def test_lifecycle_script_is_scoped_and_supports_whatif(self):
        self.assertIn('[CmdletBinding(SupportsShouldProcess=$true', self.lifecycle)
        self.assertIn("$rootName='SK-Demo'", self.lifecycle)
        self.assertIn('Get-OwnedUser', self.lifecycle)
        for operation in ('New', 'Transfer', 'SetManager', 'Disable', 'Enable', 'Unlock', 'ResetPassword', 'ExportAccessReview'):
            self.assertIn(operation, self.lifecycle)
        self.assertNotRegex(self.lifecycle, r'(?i)(password|secret)\s*=\s*[\'\"]')

    def test_lifecycle_wrappers_expose_requested_commands_without_passwords(self):
        for command in ('Get-LabEmployee', 'New-LabEmployee', 'Set-LabEmployeeDepartment',
                        'Set-LabEmployeeManager', 'Disable-LabEmployee', 'Enable-LabEmployee',
                        'Unlock-LabEmployee', 'Reset-LabEmployeePassword',
                        'Get-LabEmployeeAccess', 'Get-LabInactiveAccounts',
                        'Get-LabGroupMembership', 'Export-LabAccessReview'):
            self.assertIn('function ' + command, self.cmdlets)
        self.assertIn('SupportsShouldProcess=$true', self.cmdlets)
        self.assertIn("'IDENTITY-CMDLETS.PS1'", self.builder)
        self.assertNotRegex(self.cmdlets, r"""(?i)(password|secret)\s*=\s*['"]""")

    def test_workflows_confirm_removed_access(self):
        self.assertIn('Confirm removal of inappropriate access', self.workflows)
        self.assertIn('Get-ADGroupMember -Identity', self.workflows)
        self.assertIn('stale session', self.workflows)

    def test_lifecycle_prevalidates_new_roster_before_creating_accounts(self):
        self.assertIn('Get-ReviewedRows $CsvPath', self.lifecycle)
        self.assertIn('CSV contains duplicate SAM accounts', self.lifecycle)
        self.assertIn('CSV contains duplicate employee IDs', self.lifecycle)
        self.assertLess(self.lifecycle.index('Get-ReviewedRows $CsvPath'), self.lifecycle.index('New-ADUser'))
        self.assertIn('Run this tool on the lab DC01 only', self.lifecycle)
        self.assertIn('manager cycle', self.lifecycle)


if __name__ == '__main__':
    unittest.main()
