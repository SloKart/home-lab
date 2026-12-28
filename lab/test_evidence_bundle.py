import tempfile
from pathlib import Path
import unittest
import zipfile

import evidence_bundle


class EvidenceBundleTests(unittest.TestCase):
    def test_bundle_contains_sanitized_manifest_and_excludes_media(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "bundle.zip"
            entries = evidence_bundle.build_bundle(output)
            self.assertIn("MANIFEST.sha256", entries)
            self.assertNotIn("artifacts/SK-Company-v14.iso", entries)
            with zipfile.ZipFile(output) as archive:
                names = set(archive.namelist())
                self.assertIn("docs/STALL-RECORD.md", names)
                self.assertIn("lab/02-network-firewall-vpn/network-plan.json", names)

    def test_bundle_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "bundle.zip"
            output.write_bytes(b"existing")
            with self.assertRaises(FileExistsError):
                evidence_bundle.build_bundle(output)


if __name__ == "__main__":
    unittest.main()
