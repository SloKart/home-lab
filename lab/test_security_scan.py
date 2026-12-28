import tempfile
from pathlib import Path
import unittest

import security_scan


class SecurityScanTests(unittest.TestCase):
    def test_safe_placeholder_and_prompt_are_allowed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "safe.ps1"
            path.write_text("$secret = Read-Host 'Password' -AsSecureString\nPrivateKey = <REDACTED>\n", encoding="utf-8")
            self.assertEqual(security_scan.scan([path]), [])

    def test_private_key_and_literal_secret_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unsafe.txt"
            secret_assignment = "token" + " = 'not-a-placeholder'"
            private_key_header = "-----BEGIN " + "PRIVATE KEY-----"
            path.write_text(secret_assignment + "\n" + private_key_header + "\n", encoding="utf-8")
            findings = security_scan.scan([path])
            self.assertEqual({finding['pattern'] for finding in findings}, {'literal-secret-assignment', 'private-key-header'})


if __name__ == '__main__':
    unittest.main()
