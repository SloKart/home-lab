import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import acceptance


class AcceptanceTests(unittest.TestCase):
    def test_missing_optional_artifact_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            result = acceptance.artifact_result(Path(directory) / "missing.iso", required=False)
        self.assertEqual(result["status"], "SKIP")

    def test_missing_required_artifact_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            result = acceptance.artifact_result(Path(directory) / "missing.iso", required=True)
        self.assertEqual(result["status"], "FAIL")

    def test_artifact_digest_matches_sidecar(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.iso"
            path.write_bytes(b"fixture")
            path.with_suffix(path.suffix + ".sha256").write_text(
                f"{acceptance.sha256(path)}  {path.name}\n", encoding="ascii"
            )
            result = acceptance.artifact_result(path, required=True)
        self.assertEqual(result["status"], "PASS")

    def test_report_has_a_safe_result_summary(self):
        with patch.object(acceptance, "command_result", return_value={"name": "x", "status": "PASS"}):
            report = acceptance.build_report()
        self.assertEqual(report["summary"]["result"], "PASS")
        self.assertGreaterEqual(report["summary"]["total"], 3)


if __name__ == "__main__":
    unittest.main()
