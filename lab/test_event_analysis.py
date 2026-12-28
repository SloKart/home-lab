import unittest
import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).parent / '05-siem-and-ir' / 'analyze_events.py'
SPEC = importlib.util.spec_from_file_location('lab_event_analysis', MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class EventAnalysisTests(unittest.TestCase):
    def test_fixture_is_synthetic_and_has_high_signal_records(self):
        rows = MODULE.read_events(MODULE.DEFAULT)
        summary = MODULE.summarize(rows)
        self.assertEqual(summary['events'], 12)
        self.assertEqual(summary['failures'], 2)
        self.assertGreaterEqual(summary['high_signal'], 3)

    def test_event_fixture_has_supported_ids(self):
        ids = {int(row['EventId']) for row in MODULE.read_events(MODULE.DEFAULT)}
        self.assertIn(4624, ids)
        self.assertIn(1102, ids)
        self.assertIn(4663, ids)

    def test_high_signal_timeline_prioritizes_security_actions(self):
        events = MODULE.high_signal_events(MODULE.read_events(MODULE.DEFAULT))
        self.assertEqual(len(events), 8)
        self.assertEqual(events[0]['EventId'], '4740')
        self.assertEqual(events[-1]['EventId'], '4663')

    def test_risk_score_prioritizes_event_log_clearing(self):
        rows = MODULE.read_events(MODULE.DEFAULT)
        self.assertGreater(MODULE.summarize(rows)['risk_score'], 0)
        self.assertEqual(MODULE.prioritized_events(rows)[0]['EventId'], '1102')

    def test_sysmon_plan_is_scoped_and_has_validation_boundary(self):
        plan = (Path(__file__).parent / '05-siem-and-ir' / 'SYSMON-PLAN.md').read_text(encoding='utf-8')
        self.assertIn('WS01 and WS02 only', plan)
        self.assertIn('must not', plan)
        self.assertIn('Microsoft-Windows-Sysmon/Operational', plan)
        self.assertIn('Process Create', plan)
        self.assertIn('Do not clear event logs', plan)


if __name__ == '__main__':
    unittest.main()
