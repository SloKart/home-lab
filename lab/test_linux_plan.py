from pathlib import Path
import unittest


ROOT = Path(__file__).parent / '04-linux-server-ansible'


class LinuxPlanTests(unittest.TestCase):
    def test_health_check_is_read_only_and_strict(self):
        script = (ROOT / 'linux-health.sh').read_text(encoding='utf-8')
        self.assertTrue(script.startswith('#!/usr/bin/env bash'))
        self.assertIn('set -euo pipefail', script)
        self.assertNotIn('apt ', script)
        self.assertNotIn('systemctl restart', script)
        self.assertIn('sshd -t', script)
        self.assertIn('getenforce', script)

    def test_ansible_plan_has_hardening_and_forwarding_controls(self):
        playbook = (ROOT / 'harden-dmz.yml').read_text(encoding='utf-8')
        for marker in ('PasswordAuthentication no', 'PermitRootLogin no', 'auditd', 'fail2ban', 'rsyslog', 'ufw'):
            self.assertIn(marker, playbook)
        self.assertIn('community.general.ufw', playbook)


if __name__ == '__main__':
    unittest.main()
