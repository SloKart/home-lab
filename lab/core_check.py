"""Read-only readiness check for a fresh FW01, DC01 and WS01 build."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import virtlab as lab

CORE = ("FW01", "DC01", "WS01")
ZONES = [ipaddress.ip_network(f"10.10.{n}.0/24") for n in (10, 20, 30, 99, 250)]


def check_routes(routes):
    for route in routes:
        dst = route.get("dst", "default")
        if dst == "default":
            continue
        network = ipaddress.ip_network(dst, strict=False)
        if any(network.overlaps(zone) for zone in ZONES):
            raise ValueError("Host or VPN route overlaps lab addresses")


def check_uplink(xml):
    net = ET.fromstring(xml)
    if net.find("forward[@mode='nat']") is None:
        raise ValueError("default must use NAT")
    addr = net.find("ip[@address='192.168.122.1']")
    if addr is None or addr.get("prefix", addr.get("netmask")) not in ("24", "255.255.255.0"):
        raise ValueError("Check FW01 WAN subnet and prefix")
    wan = ipaddress.ip_address("192.168.122.2")
    for pool in addr.findall("dhcp/range"):
        if ipaddress.ip_address(pool.attrib["start"]) <= wan <= ipaddress.ip_address(pool.attrib["end"]):
            raise ValueError("Planned FW01 WAN .2 overlaps the DHCP pool. Choose a free address outside the pool before connecting WAN.")
    if addr.find("dhcp/host[@ip='192.168.122.2']") is not None:
        raise ValueError("Review existing reservation for FW01 WAN address")


def check_media(path):
    if path.suffix.lower() != ".iso" or not path.is_file():
        raise ValueError("Missing uncompressed ISO")
    with path.open("rb") as f:
        marks = set()
        for sector in range(16, 32):
            f.seek(sector * 2048)
            marks.add(f.read(2048)[1:6])
    if not marks.intersection({b"CD001", b"BEA01", b"NSR02", b"NSR03"}):
        raise ValueError("No ISO/UDF descriptor found")


def capacity(pool=lab.POOL):
    available = int(Path("/proc/meminfo").read_text().split("MemAvailable:")[1].split()[0])
    if available < (8 + sum(lab.GUESTS[g][1] for g in CORE)) * 1024**2:
        raise ValueError("Need 26 GiB available RAM with host reserve")
    if shutil.disk_usage(pool).free < (30 + sum(lab.GUESTS[g][2] for g in CORE)) * 2**30:
        raise ValueError("Need 242 GiB free including disk ceilings and reserve")


def inspect_guest(name, path, pool=lab.POOL):
    check_media(path)
    lab.check_host(name, pool)
    xml = lab.run(*lab.command(name, path.resolve(), pool), "--print-xml", "1")
    lab.verify_guest(name, xml)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in CORE:
        parser.add_argument("--" + name.lower(), type=Path, required=True)
    parser.add_argument("--pool", type=Path, default=lab.POOL,
                        help="libvirt image directory (default: /var/lib/libvirt/images)")
    args = vars(parser.parse_args())
    errors = []

    def probe(label, fn, *values):
        try:
            fn(*values)
            print("PASS", label)
        except (OSError, ValueError, KeyError, ET.ParseError, subprocess.SubprocessError) as exc:
            print("BLOCK", label, str(exc))
            errors.append(label)

    for name in ("virsh", "virt-install", "ovs-vsctl", "ip", "swtpm"):
        if not shutil.which(name):
            print("BLOCK missing executable", name)
            errors.append(name)
    if not os.access("/dev/kvm", os.R_OK | os.W_OK):
        print("BLOCK KVM not accessible")
        errors.append("KVM")
    pool = args["pool"].resolve()
    probe("capacity", capacity, pool)
    probe("routes", lambda: check_routes(json.loads(lab.run("ip", "-j", "-4", "route", "show", "table", "all"))))
    probe("WAN plan", lambda: check_uplink(lab.virsh("net-dumpxml", "default")))
    for name in CORE:
        probe(name, inspect_guest, name, args[name.lower()], pool)
    print("No guests started. Verify ISO checksums, editions and firewall policy separately.")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())

