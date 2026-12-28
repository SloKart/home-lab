import unittest

import operations


class OperationsRecordTests(unittest.TestCase):
    def test_synthetic_records_are_cross_referenced(self):
        summary = operations.validate()
        self.assertGreaterEqual(summary['tickets'], 20)
        self.assertEqual(summary['staff'], 30)
        self.assertEqual(summary['assets'], 20)
        self.assertGreater(summary['assigned_assets'], 0)

    def test_ticket_views_separate_exercise_and_solution_fields(self):
        exercise_fields, exercise_rows = operations.ticket_view(view='exercise')
        solution_fields, solution_rows = operations.ticket_view(view='solution')
        self.assertEqual(len(exercise_rows), len(solution_rows))
        self.assertNotIn('Resolution', exercise_fields)
        self.assertIn('Resolution', solution_fields)
        self.assertEqual(exercise_rows[0]['Ticket'], solution_rows[0]['Ticket'])

    def test_metrics_are_read_only_and_reconcile_fixture_totals(self):
        result = operations.metrics()
        self.assertEqual(result['tickets'], 20)
        self.assertEqual(sum(result['by_priority'].values()), 20)
        self.assertEqual(result['assets'], 20)
        self.assertEqual(result['assigned_assets'] + result['unassigned_assets'], 20)
        self.assertIn('Active', result['asset_lifecycle'])


if __name__ == '__main__':
    unittest.main()
