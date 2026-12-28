from pathlib import Path
import unittest


ROOT = Path(__file__).parent / '03-windows-ad-gpo'


class ActiveDirectoryScopeTests(unittest.TestCase):
    def test_workstation_gpo_is_not_linked_at_domain_root(self):
        script = (ROOT / 'provision-ad-and-gpos.ps1').read_text(encoding='utf-8')
        self.assertIn('SEC-Baseline-Workstations', script)
        self.assertIn('OU=Corp-Workstations,$BaseDN', script)
        self.assertNotIn('New-GPLink -Target $BaseDN', script)

    def test_gpo_plan_covers_requested_workstation_controls(self):
        plan = (ROOT / 'GPO-PLAN.md').read_text(encoding='utf-8')
        for marker in ('SEC-Defender-Workstations', 'SEC-Firewall-Workstations',
                       'SEC-Update-Workstations', 'SEC-Removable-Media-Workstations',
                       'SEC-Event-Log-Workstations', 'SEC-Standard-Users',
                       'SK Demo - Drive Maps'):
            self.assertIn(marker, plan)
        self.assertIn('Default Domain Policy', plan)
        self.assertIn('do not weaken Defender', plan)

    def test_scoped_policy_does_not_touch_default_policies(self):
        script = (ROOT / 'provision-ad-and-gpos.ps1').read_text(encoding='utf-8')
        self.assertNotIn('Default Domain Policy', script)
        self.assertNotIn('Default Domain Controllers Policy', script)
        self.assertIn('ScriptBlockLogging', script)
        self.assertIn('ProcessCreationIncludeCmdLine_Enabled', script)

    def test_file_server_script_is_preview_first_and_fs01_scoped(self):
        script = (ROOT / 'FS01-file-services.ps1').read_text(encoding='utf-8')
        self.assertIn("[ValidateSet('Preview','Apply','Verify')][string]$Mode='Preview'", script)
        self.assertIn("$env:COMPUTERNAME -ne 'FS01'", script)
        self.assertIn('SupportsShouldProcess=$true', script)
        self.assertIn('SK-COMPANY-OWNED', script)
        self.assertIn('AccessBased', script)
        self.assertIn('Refusing to reuse an existing root', script)
        self.assertIn('SK-Company', script)
        self.assertIn('SK-Reference', script)
        self.assertIn('SK-Management', script)
        self.assertIn("Root must be exactly D:\\Shares\\SK-Demo", script)

    def test_fs01_audit_is_read_only_and_scoped(self):
        script = (ROOT / 'FS01-AUDIT.PS1').read_text(encoding='utf-8')
        self.assertIn("$env:COMPUTERNAME -ne 'FS01'", script)
        self.assertIn('Get-SmbShareAccess', script)
        self.assertIn('Get-Acl', script)
        self.assertIn('FolderEnumerationMode', script)
        self.assertNotIn('New-SmbShare', script)
        self.assertNotIn('Set-Acl', script)
