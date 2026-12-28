import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import core_check as c


class CoreChecks(unittest.TestCase):
    def test_route_overlap(self):
        c.check_routes([{"dst": "default"}, {"dst": "192.168.122.0/24"}])
        for addr in ("10.10.0.0/16", "10.10.20.3/32", "10.10.250.0/24"):
            with self.assertRaises(ValueError):
                c.check_routes([{"dst": addr}])

    def test_wan_address(self):
        net = """<network><forward mode="nat"/><ip address="192.168.122.1" prefix="24">
        <dhcp><range start="192.168.122.20" end="192.168.122.254"/></dhcp>
        </ip></network>"""
        c.check_uplink(net)
        for bad in (net.replace(".20\"", ".2\""), net.replace("nat", "bridge"),
                    net.replace('prefix="24"', 'prefix="16"')):
            with self.assertRaises(ValueError):
                c.check_uplink(bad)

    def test_media_descriptor(self):
        with tempfile.TemporaryDirectory() as tmp:
            iso = Path(tmp) / "sample.iso"
            iso.write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                c.check_media(iso)
            iso.write_bytes(bytes(32769) + b"CD001")
            c.check_media(iso)

    def test_media_descriptor_scans_each_descriptor_sector(self):
        with tempfile.TemporaryDirectory() as tmp:
            iso = Path(tmp) / "later-descriptor.iso"
            data = bytearray(18 * 2048)
            data[17 * 2048 + 1:17 * 2048 + 6] = b"CD001"
            iso.write_bytes(data)
            c.check_media(iso)

    def test_print_only(self):
        with patch.object(c, "check_media"), patch.object(c.lab, "check_host"), \
                patch.object(c.lab, "run", return_value="<domain/>") as run:
            with self.assertRaises(ValueError):
                c.inspect_guest("FW01", Path("demo.iso"))
            self.assertEqual(run.call_args.args[-2:], ("--print-xml", "1"))
            run.assert_called_once()

    def test_pool_is_forwarded_to_capacity_and_guest_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            pool = Path(tmp)
            with patch.object(c.shutil, "disk_usage") as disk_usage:
                disk_usage.return_value.free = 500 * 2**30
                with patch.object(c.Path, "read_text", return_value="MemAvailable: 999999999 kB"):
                    c.capacity(pool)
                disk_usage.assert_called_once_with(pool)
            with patch.object(c, "check_media"), patch.object(c.lab, "check_host") as check_host, \
                    patch.object(c.lab, "run", return_value="<domain/>"):
                with self.assertRaises(ValueError):
                    c.inspect_guest("FW01", Path("demo.iso"), pool)
                check_host.assert_called_once_with("FW01", pool)

