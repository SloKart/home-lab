import tempfile
from pathlib import Path
import unittest

import dashboard


class DashboardTests(unittest.TestCase):
    def test_snapshot_has_all_operational_sections(self):
        data = dashboard.snapshot()
        self.assertIn("network", data["validation"])
        self.assertIn("gpo", data["validation"])
        self.assertIn("recovery", data["validation"])
        self.assertEqual(data["operations"]["tickets"], 20)
        self.assertGreater(data["siem"]["risk_score"], 0)

    def test_render_escapes_boundary_text_and_has_dashboard_sections(self):
        data = dashboard.snapshot()
        data["live_boundary"] = "<do not execute>"
        rendered = dashboard.render(data)
        self.assertIn("SloKart Home Lab Command Center", rendered)
        self.assertIn("&lt;do not execute&gt;", rendered)
        self.assertIn("Evidence boundary", rendered)

    def test_dashboard_writes_static_html(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "dashboard.html"
            output.write_text(dashboard.render(dashboard.snapshot()), encoding="utf-8")
            self.assertGreater(output.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
