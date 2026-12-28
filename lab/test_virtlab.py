import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import virtlab as v


def guest(name, *interfaces):
    return f"<domain><name>{name}</name><devices>{''.join(interfaces)}</devices></domain>"


def nic(group, extra=""):
    return f"<interface type='network'><source network='ovs-lab' portgroup='{group}'/>{extra}</interface>"


class Lab(unittest.TestCase):
    def test_network(self):
        root = ET.parse(v.NETWORK).getroot()
        v.verify_network(root)
        root.find("portgroup[@name='mgmt']").set("default", "yes")
        with self.assertRaises(ValueError):
            v.verify_network(root)

    def test_missing_vlan(self):
        root = ET.parse(v.NETWORK).getroot()
        root.find("portgroup[@name='corp']/vlan/tag").set("id", "10")
        with self.assertRaises(ValueError):
            v.verify_network(root)

    def test_span(self):
        v.verify_guest("SO01", guest("SO01", nic("mgmt"), nic("span", "<target dev='so01-span'/>")))
        with self.assertRaises(ValueError):
            v.verify_guest("SO01", guest("SO01", nic("mgmt"), nic("span")))
        v.verify_guest("SOC01", guest("SOC01", nic("mgmt"), nic("span", "<target dev='soc01-span'/>")))

    def test_requested_guest_definitions_are_previewable(self):
        self.assertEqual(set(("FS01", "WS02", "LNX01", "SOC01")),
                         set(("FS01", "WS02", "LNX01", "SOC01")) & set(v.GUESTS))
        self.assertEqual(v.GUESTS["FS01"][3], ("corp",))
        self.assertEqual(v.GUESTS["WS02"][3], ("corp",))
        self.assertEqual(v.GUESTS["LNX01"][3], ("mgmt",))
        self.assertEqual(v.GUESTS["SOC01"][3], ("mgmt", "span"))
        self.assertTrue(all("--network" in v.command(name, Path("sample.iso"))
                            for name in ("FS01", "WS02", "LNX01", "SOC01")))

    def test_quarantine(self):
        v.verify_guest("KALI01", guest("KALI01", nic("attack", "<link state='down'/>")))
        with self.assertRaises(ValueError):
            v.verify_guest("KALI01", guest("KALI01", nic("attack")))

    def test_wan_down(self):
        wan = "<interface type='network'><source network='default'/></interface>"
        with self.assertRaises(ValueError):
            v.verify_guest("FW01", guest("FW01", nic("trunk"), wan))

    def test_offline(self):
        v.verify_guest("DFIR01", guest("DFIR01"))
        with self.assertRaises(ValueError):
            v.verify_guest("DFIR01", guest("DFIR01", nic("mgmt")))

    def test_windows(self):
        with self.assertRaises(ValueError):
            v.verify_guest("WS01", guest("WS01", nic("corp")))
        args = v.command("WS01", Path("/tmp/a b.iso"), Path("/tmp/lab-images"))
        self.assertIn("/tmp/a b.iso", args)
        self.assertIn("path=/tmp/lab-images/WS01.qcow2,size=100,format=qcow2,bus=sata", args)
        self.assertIn("emulator,model=tpm-crb,version=2.0", args)

    def test_plan_has_no_side_effects(self):
        with patch("virtlab.subprocess.run") as run:
            for name in v.GUESTS:
                args = v.command(name, Path("sample.iso"))
                self.assertIn(v.URI, args)
                self.assertEqual("--network" in args, True)
            run.assert_not_called()

    def test_hook_lifecycle(self):
        with TemporaryDirectory() as folder:
            mock = Path(folder) / "ovs-vsctl"
            mock.write_text("""#!/bin/bash
echo "$*" >> "$LOG"
case "$*" in
  *'find Mirror'*) echo fixture-uuid ;;
  *port-to-br*) echo ovs-lab ;;
  *'get Port so01-span tag'*) echo 4094 ;;
esac
""")
            mock.chmod(0o700)
            log = Path(folder) / "calls"
            env = dict(os.environ, PATH=folder + ":" + os.environ["PATH"], LOG=str(log))
            for action in ("started", "stopped"):
                subprocess.run(["bash", str(v.NETWORK.with_name("qemu-span-hook.sh")),
                                "SO01", action], env=env, check=True)
            calls = log.read_text()
            self.assertIn("add Bridge ovs-lab mirrors @m", calls)
            self.assertIn("remove Bridge ovs-lab mirrors fixture-uuid", calls)
            self.assertNotIn("clear bridge", calls.lower())


if __name__ == "__main__":
    unittest.main()

