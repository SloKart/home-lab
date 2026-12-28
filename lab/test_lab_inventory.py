import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).parent / '01-virtualization-kvm'
SPEC = importlib.util.spec_from_file_location('lab_inventory', ROOT / 'lab_inventory.py')
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class LabInventoryTests(unittest.TestCase):
    def test_virsh_wrapper_rejects_mutating_commands(self):
        for command in ('start', 'shutdown', 'destroy', 'define', 'undefine', 'snapshot-create'):
            with self.assertRaises(ValueError):
                MODULE.virsh_read('qemu:///system', command, 'DC01')

    def test_media_report_is_local_and_hashable(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'Windows.iso').write_bytes(b'fixture')
            (root / 'not-media.txt').write_text('ignored', encoding='ascii')
            records = MODULE.media_report(root, hash_media=True)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]['name'], 'Windows.iso')
            self.assertEqual(records[0]['sha256'], 'f16d05ec6b29248d2c61adb1e9263f78e4f7bace1b955014a2d17872cfe4064d')

    def test_plan_report_contains_host_reserve_and_profiles(self):
        report = MODULE.plan_report()
        self.assertEqual(report['host']['reserve_gib'], 16)
        self.assertIn('core', report['profiles'])
        self.assertIn('FS01', report['guests'])

    def test_module_is_explicitly_read_only(self):
        source = (ROOT / 'lab_inventory.py').read_text(encoding='utf-8')
        self.assertIn('read_only', source)
        self.assertNotIn('snapshot-create', source)
        self.assertNotIn('subprocess.run(["virsh", "-c", uri, "start"', source)


if __name__ == '__main__':
    unittest.main()
