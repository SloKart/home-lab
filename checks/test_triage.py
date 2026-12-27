import io
import unittest
from pathlib import Path

from triage import analyze, report


def sample(rows):
    return analyze(io.StringIO("time,host,check,result\n" + rows))


class TriageTests(unittest.TestCase):
    def test_interleaved_checks_and_recurrence(self):
        with Path(__file__).with_name("checks.csv").open() as stream:
            rows = list(report(analyze(stream)))
        self.assertEqual(rows[1:], [
            "desk-01 dns 2026-01-10T09:01:00Z 2 120s",
            "desk-02 http-ip 2026-01-10T09:02:00Z 1 120s",
            "desk-01 dns 2026-01-10T09:04:00Z 1 OPEN",
        ])

    def test_success_cannot_close_a_different_check(self):
        events = sample("2026-01-01T00:00:00Z,a,dns,FAIL\n"
                        "2026-01-01T00:01:00Z,a,http-ip,OK\n")
        self.assertIsNone(events[0][4])

    def test_timezone_normalization(self):
        events = sample("2026-01-01T01:00:00+01:00,a,dns,FAIL\n"
                        "2026-01-01T00:00:30Z,a,dns,OK\n")
        self.assertTrue(list(report(events))[1].endswith(" 30s"))

    def test_no_failure(self):
        self.assertEqual(sample("2026-01-01T00:00:00Z,a,dns,OK\n"), [])

    def test_bad_input(self):
        for row in ["bad,a,dns,FAIL", "2026-01-01T00:00:00,a,dns,OK",
                    "2026-01-01T00:00:00Z,a,dns,WAIT", "missing,fields"]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                sample(row)

    def test_reverse_order(self):
        with self.assertRaisesRegex(ValueError, "out of order"):
            sample("2026-01-01T00:01:00Z,a,dns,FAIL\n"
                   "2026-01-01T00:00:00Z,a,dns,OK\n")
