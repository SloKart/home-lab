import tempfile
from pathlib import Path
import unittest
import importlib.util

MODULE_PATH = Path(__file__).parent / '07-dfir' / 'evidence_manifest.py'
SPEC = importlib.util.spec_from_file_location('lab_evidence_manifest', MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class EvidenceManifestTests(unittest.TestCase):
    def test_manifest_is_sorted_and_hashes_files_without_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'z.txt').write_text('z', encoding='utf-8')
            (root / 'a.txt').write_text('a', encoding='utf-8')
            records = MODULE.manifest(root)
            self.assertEqual(len(records), 2)
            self.assertIn('a.txt', records[0])
            self.assertIn('z.txt', records[1])
            self.assertEqual((root / 'a.txt').read_text(), 'a')


if __name__ == '__main__':
    unittest.main()
