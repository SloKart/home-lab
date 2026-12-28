"""Prepare one local guest at a time. Default mode is read-only."""
import argparse
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

# vCPUs, GiB RAM, GiB maximum disk, NIC port groups
GUESTS = {
    "FW01": (2, 4, 32, ("trunk", "wan")),
    "DC01": (2, 6, 80, ("corp",)),
    "WS01": (4, 8, 100, ("corp",)),
    "FS01": (4, 8, 120, ("corp",)),
    "WS02": (4, 8, 100, ("corp",)),
    "LNX01": (2, 4, 48, ("mgmt",)),
    "SRV01": (2, 4, 48, ("dmz",)),
    "SOC01": (6, 32, 300, ("mgmt", "span")),
    # SO01 is retained as a compatibility alias for the existing lab guest.
    "SO01": (6, 32, 300, ("mgmt", "span")),
    "DFIR01": (4, 8, 96, ("mgmt",)),
    "KALI01": (2, 4, 50, ("attack",)),
}
URI = "qemu:///system"
NETWORK = Path(__file__).parent / "01-virtualization-kvm/ovs-lab.xml"
POOL = Path("/var/lib/libvirt/images")
ISO_HINT = re.compile(r"caine|tsurugi|sift|csi[-_ ]?linux|paladin|deft|forensic", re.I)


def nic(group, guest_name=None):
    if group == "wan":
        return "network=default,model=virtio,xpath.set=./link/@state=down"
    value = f"network=ovs-lab,model=virtio,xpath1.set=./source/@portgroup={group}"
    if group == "span":
        target = "so01-span" if guest_name == "SO01" else "soc01-span"
        value += f",xpath2.set=./target/@dev={target}"
    if group == "attack":
        value += ",xpath2.set=./link/@state=down"
    return value


def interfaces(name):
    if name == "DFIR01":
        return ["none"]  # offline analysis by default
    options = [nic(group, name) for group in GUESTS[name][3]]
    if name in ("DC01", "WS01", "FS01", "WS02"):
        options = [option.replace("virtio", "e1000e") for option in options]
    return options


def command(name, iso, pool=POOL):
    cpu, ram, disk, _ = GUESTS[name]
    args = ["virt-install", "--connect", URI, "--name", name,
            "--memory", str(ram * 1024), "--vcpus", str(cpu),
            "--cpu", "host-passthrough", "--machine", "q35",
            "--osinfo", "generic", "--graphics", "spice,listen=none",
            "--disk", f"path={pool}/{name}.qcow2,size={disk},format=qcow2,bus=sata",
            "--cdrom", str(iso), "--noautoconsole"]
    if name == "WS01":
        args += ["--boot", "uefi,firmware.feature0.name=secure-boot,firmware.feature0.enabled=yes,firmware.feature1.name=enrolled-keys,firmware.feature1.enabled=yes",
                 "--tpm", "emulator,model=tpm-crb,version=2.0"]
    for item in interfaces(name):
        args += ["--network", item]
    return args


def run(*args):
    return subprocess.run(args, check=True, text=True, capture_output=True,
                          timeout=25).stdout.strip()


def virsh(*args):
    return run("virsh", "-c", URI, *args)


def verify_network(root):
    if (root.findtext("name") != "ovs-lab" or
            root.find("forward[@mode='bridge']") is None or
            root.find("bridge[@name='ovs-lab']") is None or
            root.find("virtualport[@type='openvswitch']") is None):
        raise ValueError("Unexpected network or bridge")
    ports = root.findall("portgroup")
    expected = {"trunk": {10, 20, 30, 99}, "mgmt": {10}, "corp": {20},
                "dmz": {30}, "attack": {99}, "span": {4094}, "parking": {4093}}
    tags = {p.get("name"): {int(t.get("id")) for t in p.findall("vlan/tag")}
            for p in ports}
    if tags != expected or len(ports) != len(expected):
        raise ValueError("VLAN map mismatch")
    if [p.get("name") for p in ports if p.get("default") == "yes"] != ["parking"]:
        raise ValueError("Unsafe default group")
    if root.find("portgroup[@name='trunk']/vlan[@trunk='yes']") is None:
        raise ValueError("Missing firewall trunk")


def verify_guest(name, xml):
    root = ET.fromstring(xml)
    cards = root.findall("devices/interface")
    groups = () if name == "DFIR01" else GUESTS[name][3]
    if root.findtext("name") != name or len(cards) != len(groups):
        raise ValueError("Unexpected domain or network adapter count")
    for card, group in zip(cards, groups):
        source = card.find("source")
        expected = "default" if group == "wan" else "ovs-lab"
        if card.get("type") != "network" or source is None or source.get("network") != expected:
            raise ValueError("Unexpected network")
        if group != "wan" and source.get("portgroup") != group:
            raise ValueError("Missing or incorrect port group")
        if group in ("wan", "attack") and card.find("link[@state='down']") is None:
            raise ValueError("Quarantined interface must start down")
        span_target = "so01-span" if name == "SO01" else "soc01-span"
        if group == "span" and card.find(f"target[@dev='{span_target}']") is None:
            raise ValueError("Missing sensor target")
    if name == "WS01" and (root.find("devices/tpm/backend[@version='2.0']") is None or
                           root.find("os[@firmware='efi']") is None):
        raise ValueError("Verify Windows 11 TPM and EFI settings")


def check_host(name, pool=POOL):
    if not Path("/dev/kvm").exists():
        raise ValueError("KVM device missing")
    if name in virsh("list", "--all", "--name").splitlines():
        raise ValueError("Guest already exists")
    if (pool / (name + ".qcow2")).exists():
        raise ValueError("Disk already exists")
    if shutil.disk_usage(pool).free < (GUESTS[name][2] + 30) * 2**30:
        raise ValueError("Insufficient free space for selected guest plus 30 GiB")
    mem = int(Path("/proc/meminfo").read_text().split("MemAvailable:")[1].split()[0])
    if mem < (GUESTS[name][1] + 8) * 1024**2:
        raise ValueError("Insufficient available RAM for guest plus 8 GiB")
    if name != "DFIR01":
        if "ovs-lab" not in virsh("net-list", "--name").splitlines():
            raise ValueError("Start ovs-lab first")
        verify_network(ET.fromstring(virsh("net-dumpxml", "ovs-lab")))
        run("ovs-vsctl", "--timeout=5", "br-exists", "ovs-lab")
        for port in run("ovs-vsctl", "--timeout=5", "list-ports", "ovs-lab").splitlines():
            if not re.fullmatch(r"vnet[0-9]+|(?:so01|soc01)-span", port):
                raise ValueError("Unexpected OVS port. Inspect bridge manually.")
    if name == "FW01" and "default" not in virsh("net-list", "--name").splitlines():
        raise ValueError("Missing active default NAT network")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guest", nargs="?", choices=GUESTS)
    parser.add_argument("--iso", type=Path)
    parser.add_argument("--pool", type=Path, default=POOL,
                        help="libvirt image directory (default: /var/lib/libvirt/images)")
    parser.add_argument("--media", type=Path, help="list local ISO names only")
    parser.add_argument("--install", action="store_true", help="create disk and start installer")
    args = parser.parse_args()
    verify_network(ET.parse(NETWORK).getroot())
    if args.media:
        if not args.media.is_dir():
            parser.error("media directory missing")
        for item in sorted(args.media.iterdir()):
            if item.suffix.lower() == ".iso":
                print("DFIR candidate" if ISO_HINT.search(item.name) else "ISO", repr(item.name))
    if not args.guest:
        if args.install or args.iso:
            parser.error("specify one guest")
        for name, (cores, ram, disk, _) in GUESTS.items():
            print(name, cores, "vCPU", ram, "GiB RAM", disk, "GiB disk", *interfaces(name))
        return
    if not args.iso or not args.iso.is_file() or args.iso.suffix.lower() != ".iso":
        parser.error("supply an existing uncompressed installation ISO")
    iso = args.iso.resolve()
    if "," in str(iso):
        parser.error("avoid commas in media paths")
    pool = args.pool.resolve()
    cmd = command(args.guest, iso, pool)
    print("Preview:", shlex.join(cmd), flush=True)
    if args.install:
        check_host(args.guest, pool)
        verify_guest(args.guest, run(*cmd, "--print-xml", "1"))
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ET.ParseError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc.stderr or exc) if isinstance(exc, subprocess.CalledProcessError) else str(exc))

