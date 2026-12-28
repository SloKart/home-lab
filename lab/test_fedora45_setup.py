import pathlib
import unittest
import xml.etree.ElementTree as ET


ROOT = pathlib.Path(__file__).parent
SCRIPT = ROOT / "01-virtualization-kvm" / "fedora45-setup.sh"
NETWORK = ROOT / "01-virtualization-kvm" / "ovs-lab.xml"


class FedoraSetupScriptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = SCRIPT.read_text(encoding="utf-8")

    def test_script_is_bash_and_strict(self):
        self.assertTrue(self.text.startswith("#!/usr/bin/env bash"))
        self.assertIn("set -Eeuo pipefail", self.text)
        self.assertIn("--dry-run", self.text)
        self.assertIn("--report", self.text)

    def test_requires_fedora_45_and_root(self):
        self.assertIn('[[ "$(id -u)" == 0 ]]', self.text)
        self.assertIn('[[ "${ID:-}" == fedora && "${VERSION_ID:-}" == 45 ]]', self.text)

    def test_uses_only_fedora_repositories(self):
        self.assertIn("--disablerepo='*'", self.text)
        self.assertIn("--enablerepo=fedora", self.text)
        self.assertIn("--enablerepo=updates", self.text)
        self.assertIn("dnf --assumeno --disablerepo", self.text)
        self.assertNotIn("dnf -y --assumeno", self.text)
        self.assertNotIn("rpmfusion", self.text.lower())

    def test_conflict_checks_precede_bridge_creation(self):
        for needle in (
            'ip link show "$LAB_BRIDGE"',
            "NetworkManager already references",
            'ovs-vsctl --timeout=5 br-exists "$LAB_BRIDGE"',
            "planned guest already exists",
            "libvirt network already exists",
            "PLANNED_SUBNET_ROUTE_CONFLICT=none",
        ):
            self.assertIn(needle, self.text)
        self.assertLess(self.text.index("planned guest already exists"), self.text.index('add-br "$LAB_BRIDGE"'))

    def test_never_attaches_physical_interfaces_or_assigns_bridge_ip(self):
        self.assertNotRegex(self.text, r"ovs-vsctl[^\n]*add-port")
        self.assertNotIn("ip addr add", self.text)
        self.assertIn('ip -4 addr show dev "$LAB_BRIDGE"', self.text)
        self.assertIn('ip route show dev "$LAB_BRIDGE"', self.text)
        self.assertIn("PHYSICAL_PORT_ATTACHMENTS=none", self.text)

    def test_network_is_defined_then_started_without_autostart(self):
        self.assertIn('virsh -c qemu:///system net-define "$XML_FILE"', self.text)
        self.assertIn('virsh -c qemu:///system net-start "$LAB_NETWORK"', self.text)
        self.assertNotIn("net-autostart", self.text)
        self.assertIn("net-destroy", self.text)
        self.assertIn("net-undefine", self.text)

    def test_route_hash_and_connectivity_are_checked_before_and_after(self):
        self.assertIn("ROUTES_BEFORE_SHA256", self.text)
        self.assertIn("ROUTES_AFTER_SHA256", self.text)
        self.assertIn("IPV6_ROUTES_BEFORE_SHA256", self.text)
        self.assertIn("IPV6_ROUTES_AFTER_SHA256", self.text)
        self.assertIn("HOST_ROUTE_HASH_UNCHANGED=yes", self.text)
        self.assertGreaterEqual(self.text.count("ip route get 1.1.1.1"), 2)
        self.assertIn("DNS_BEFORE", self.text)
        self.assertIn("DNS_AFTER", self.text)

    def test_rollback_is_scoped(self):
        self.assertIn("CREATED_BRIDGE=1", self.text)
        self.assertIn("DEFINED_NETWORK=1", self.text)
        self.assertIn("BRIDGE_OWNED=1", self.text)
        self.assertIn("ownership_unverified", self.text)
        self.assertIn("port_check_failed", self.text)
        self.assertIn("delete_not_verified", self.text)
        self.assertIn("package_and_service_changes_retained=true", self.text)

    def test_network_xml_has_no_host_ip_or_forwarding(self):
        root = ET.parse(NETWORK).getroot()
        self.assertEqual(root.findtext("name"), "ovs-lab")
        self.assertIsNotNone(root.find("forward[@mode='bridge']"))
        self.assertIsNotNone(root.find("virtualport[@type='openvswitch']"))
        self.assertIsNone(root.find("ip"))
        self.assertIsNone(root.find("forward/interface"))
        self.assertEqual(root.find("bridge").get("name"), "ovs-lab")


if __name__ == "__main__":
    unittest.main()
