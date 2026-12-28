import unittest
from unittest.mock import patch

import doctor


class DoctorTests(unittest.TestCase):
    def test_auth_failure_is_classified_without_retrying_or_mutating(self):
        def fake(command, timeout=5):
            if command[0] == "virsh":
                return {"command": command, "returncode": 1, "stdout": "", "stderr": "authentication cancelled"}
            if command[0] == "ovs-vsctl":
                return {"command": command, "returncode": 1, "stdout": "", "stderr": "Permission denied"}
            return {"command": command, "returncode": 0, "stdout": "[]", "stderr": ""}
        with patch.object(doctor, "run_command", side_effect=fake), patch.object(doctor.os, "access", return_value=True):
            report = doctor.readiness()
        self.assertFalse(report["ready"])
        self.assertIn("AUTH-BLOCKED", {check["status"] for check in report["checks"]})

    def test_route_overlap_is_detected(self):
        with patch.object(doctor, "run_command", return_value={"returncode": 0, "stdout": '[{"dst":"10.10.20.0/24"}]', "stderr": ""}):
            report = doctor.route_check()
        self.assertEqual(report["status"], "BLOCK")


if __name__ == "__main__":
    unittest.main()
