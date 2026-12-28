import unittest

import operations


class OperationsRecordTests(unittest.TestCase):
    def test_synthetic_records_are_cross_referenced(self):
        summary = operations.validate()
        self.assertGreaterEqual(summary['tickets'], 20)
        self.assertEqual(summary['staff'], 30)
        self.assertEqual(summary['assets'], 20)
        self.assertGreater(summary['assigned_assets'], 0)


if __name__ == '__main__':
    unittest.main()
