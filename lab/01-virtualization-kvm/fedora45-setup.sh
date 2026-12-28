#!/usr/bin/env bash
# Prepare the isolated OVS/libvirt substrate for the Fedora 45 home lab.
#
# This script deliberately stops before guest creation and before connecting
# FW01 to libvirt's default NAT network. It owns only the ovs-lab bridge and
# the ovs-lab libvirt network created during this run.
set -Eeuo pipefail
export LC_ALL=C
umask 077

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
XML_FILE="$SCRIPT_DIR/ovs-lab.xml"
LAB_BRIDGE=ovs-lab
LAB_NETWORK=ovs-lab
REPORT_FILE="/var/tmp/home-lab-fedora45-setup-$(date +%Y%m%d-%H%M%S).report"
REPORT_READY=0
DRY_RUN=0
WORK_DIR=""
CREATED_BRIDGE=0
BRIDGE_OWNED=0
DEFINED_NETWORK=0
ROLLING_BACK=0
BEFORE_ROUTE_HASH=""
BEFORE_IPV6_ROUTE_HASH=""

usage() {
    cat <<'EOF'
Usage: sudo bash fedora45-setup.sh [--dry-run] [--report PATH]

Prepare the isolated Open vSwitch bridge and libvirt network for the home lab.
This script does not create guests, connect a WAN adapter, change NetworkManager,
modify firewall/SELinux policy, or configure an IP address on ovs-lab.

--dry-run       Run checks and print privileged changes without applying them.
--report PATH   Write the sanitized diagnostic report to PATH (mode 0600).
EOF
}

report() {
    [[ "$REPORT_READY" == 1 && -n "${REPORT_FILE:-}" && -f "$REPORT_FILE" ]] || return 0
    printf '%s\n' "$*" >>"$REPORT_FILE"
}

die() {
    report "RESULT=BLOCKED reason=$*"
    printf 'BLOCKED: %s\n' "$*" >&2
    exit 1
}

mutate() {
    if (( DRY_RUN )); then
        printf '[dry-run] %q' "$1"
        shift
        printf ' %q' "$@"
        printf '\n'
        report "DRY_RUN would_execute=$1"
        return 0
    fi
    "$@"
}

cleanup() {
    if [[ -n "$WORK_DIR" && -d "$WORK_DIR" ]]; then
        rm -rf -- "$WORK_DIR"
    fi
}

rollback() {
    (( DRY_RUN )) && return 0
    (( ROLLING_BACK )) && return 0
    ROLLING_BACK=1
    rollback_ok=1
    report "ROLLBACK begin"
    set +e
    if (( DEFINED_NETWORK )); then
        network_can_undefine=0
        if net_info=$(virsh -c qemu:///system net-info "$LAB_NETWORK" 2>/dev/null); then
            if grep -Eq '^Active:[[:space:]]+yes$' <<<"$net_info"; then
                if virsh -c qemu:///system net-destroy "$LAB_NETWORK" >/dev/null 2>&1; then
                    if net_info_after_destroy=$(virsh -c qemu:///system net-info "$LAB_NETWORK" 2>/dev/null) &&
                       ! grep -Eq '^Active:[[:space:]]+yes$' <<<"$net_info_after_destroy"; then
                        network_can_undefine=1
                    else
                        rollback_ok=0
                        report "ROLLBACK retained_network=$LAB_NETWORK reason=destroy_not_verified"
                    fi
                else
                    rollback_ok=0
                    report "ROLLBACK retained_network=$LAB_NETWORK reason=destroy_failed"
                fi
            else
                network_can_undefine=1
            fi
        else
            rollback_ok=0
            report "ROLLBACK network_state=unverified"
        fi
        if (( network_can_undefine )); then
            if virsh -c qemu:///system net-undefine "$LAB_NETWORK" >/dev/null 2>&1; then
                if network_names=$(virsh -c qemu:///system net-list --all --name 2>/dev/null) &&
                   ! grep -Fxq "$LAB_NETWORK" <<<"$network_names"; then
                    report "ROLLBACK removed_network=$LAB_NETWORK verified=yes"
                else
                    rollback_ok=0
                    report "ROLLBACK retained_network=$LAB_NETWORK reason=undefine_not_verified"
                fi
            else
                rollback_ok=0
                report "ROLLBACK retained_network=$LAB_NETWORK reason=undefine_failed"
            fi
        fi
    fi
    if (( CREATED_BRIDGE )); then
        if (( ! BRIDGE_OWNED )); then
            rollback_ok=0
            report "ROLLBACK retained_bridge=$LAB_BRIDGE reason=ownership_unverified"
        elif ! owner=$(ovs-vsctl --timeout=5 get Bridge "$LAB_BRIDGE" external_ids:owner 2>/dev/null); then
            rollback_ok=0
            report "ROLLBACK retained_bridge=$LAB_BRIDGE reason=ownership_check_failed"
        elif [[ "$owner" != '"slokart-home-lab"' && "$owner" != "slokart-home-lab" ]]; then
            rollback_ok=0
            report "ROLLBACK retained_bridge=$LAB_BRIDGE reason=ownership_mismatch"
        elif ! ports=$(ovs-vsctl --timeout=5 list-ports "$LAB_BRIDGE" 2>/dev/null); then
            rollback_ok=0
            report "ROLLBACK retained_bridge=$LAB_BRIDGE reason=port_check_failed"
        elif [[ -n "$ports" ]]; then
            rollback_ok=0
            report "ROLLBACK retained_bridge=$LAB_BRIDGE reason=unexpected_ports"
        elif ! ovs-vsctl --timeout=5 del-br "$LAB_BRIDGE" >/dev/null 2>&1; then
            rollback_ok=0
            report "ROLLBACK retained_bridge=$LAB_BRIDGE reason=delete_failed"
        elif ovs-vsctl --timeout=5 br-exists "$LAB_BRIDGE" >/dev/null 2>&1; then
            rollback_ok=0
            report "ROLLBACK retained_bridge=$LAB_BRIDGE reason=delete_not_verified"
        else
            report "ROLLBACK removed_bridge=$LAB_BRIDGE verified=yes"
        fi
    fi
    report "ROLLBACK complete success=$([[ $rollback_ok == 1 ]] && echo yes || echo no) package_and_service_changes_retained=true"
    set -e
}

on_exit() {
    rc=$?
    trap - EXIT INT TERM
    if (( rc != 0 )) && (( ! DRY_RUN )); then
        rollback
    fi
    report "RESULT=EXIT exit_code=$rc"
    cleanup
    exit "$rc"
}

trap on_exit EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

while (($#)); do
    case "$1" in
        --dry-run) DRY_RUN=1 ;;
        --report)
            (($# >= 2)) || { usage >&2; exit 2; }
            REPORT_FILE=$2
            shift
            ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
    shift
done

[[ "$(id -u)" == 0 ]] || die "run this script as root (sudo bash ...)"
[[ -f "$XML_FILE" ]] || die "missing network XML beside script"
[[ ! -e "$REPORT_FILE" && ! -L "$REPORT_FILE" ]] || die "report file already exists: choose a new path"
[[ -d "$(dirname -- "$REPORT_FILE")" ]] || die "report directory does not exist"
install -m 0600 /dev/null "$REPORT_FILE"
REPORT_READY=1
WORK_DIR=$(mktemp -d /var/tmp/home-lab-fedora45-setup.XXXXXX)

report "HOME_LAB_SETUP_REPORT=v1"
report "OS_SCOPE=Fedora 45"
report "DRY_RUN=$DRY_RUN"
report "HOSTNAME=omitted"
report "PERSONAL_PATHS=omitted"
report "PHYSICAL_INTERFACE_NAMES=omitted"
report "PHYSICAL_ADDRESSES=omitted"

source /etc/os-release
[[ "${ID:-}" == fedora && "${VERSION_ID:-}" == 45 ]] || die "expected Fedora 45"
report "FEDORA_VERSION=45"

for command in dnf virsh ip systemctl nmcli python3 sha256sum awk sed grep install mktemp dirname; do
    command -v "$command" >/dev/null || die "missing required command: $command"
done

python3 - "$XML_FILE" <<'PY'
import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
if root.findtext("name") != "ovs-lab":
    raise SystemExit("network XML name must be ovs-lab")
if root.find("forward[@mode='bridge']") is None:
    raise SystemExit("network XML must use bridge forwarding")
if root.find("bridge[@name='ovs-lab']") is None:
    raise SystemExit("network XML must reference the ovs-lab bridge")
if root.find("virtualport[@type='openvswitch']") is None:
    raise SystemExit("network XML must identify Open vSwitch")
if root.find("ip") is not None or root.find("forward/interface") is not None:
    raise SystemExit("network XML must not assign a host IP or physical uplink")
expected = {
    "trunk": {10, 20, 30, 99}, "mgmt": {10}, "corp": {20},
    "dmz": {30}, "attack": {99}, "span": {4094}, "parking": {4093},
}
groups = root.findall("portgroup")
actual = {group.get("name"): {int(tag.get("id")) for tag in group.findall("vlan/tag")}
          for group in groups}
if actual != expected or len(groups) != len(expected):
    raise SystemExit("network XML VLAN map does not match the reviewed design")
if [group.get("name") for group in groups if group.get("default") == "yes"] != ["parking"]:
    raise SystemExit("network XML default port group must be parking")
PY
report "NETWORK_XML=valid"

getenforce_value=$(getenforce 2>/dev/null || true)
report "SELINUX=${getenforce_value:-unavailable}"
[[ "$getenforce_value" == Enforcing ]] || die "SELinux is not enforcing; no policy changes will be attempted"

firewall_state=$(firewall-cmd --state 2>/dev/null || true)
report "FIREWALLD=${firewall_state:-unavailable}"
active_zones=$(firewall-cmd --get-active-zones 2>/dev/null | awk 'NF && $1 !~ /^(interfaces|sources|services|ports|forward|masquerade|rich|icmp-blocks):$/ {print "zone_present"; exit}')
report "FIREWALL_ACTIVE_ZONE_PRESENT=$([[ -n "$active_zones" ]] && echo yes || echo no)"

ip -j -4 route show table all >"$WORK_DIR/routes.before.json"
BEFORE_ROUTE_HASH=$(sha256sum "$WORK_DIR/routes.before.json" | awk '{print $1}')
report "ROUTES_BEFORE_SHA256=$BEFORE_ROUTE_HASH"
ip -j -6 route show table all >"$WORK_DIR/routes6.before.json"
BEFORE_IPV6_ROUTE_HASH=$(sha256sum "$WORK_DIR/routes6.before.json" | awk '{print $1}')
report "IPV6_ROUTES_BEFORE_SHA256=$BEFORE_IPV6_ROUTE_HASH"
ip -4 route show default | grep -q '^default ' || die "no default route; host connectivity is not healthy"
ip route get 1.1.1.1 >/dev/null || die "host route lookup failed"
if getent ahostsv4 example.com >/dev/null 2>&1; then
    report "DNS_BEFORE=pass"
else
    report "DNS_BEFORE=unavailable_or_failed"
fi

virsh -c qemu:///system list --all >"$WORK_DIR/domains.before.txt"
virsh -c qemu:///system net-list --all >"$WORK_DIR/networks.before.txt"
virsh -c qemu:///system pool-list --all >"$WORK_DIR/pools.before.txt"
report "LIBVIRT_SYSTEM=reachable"
report "EXISTING_DOMAIN_COUNT=$(virsh -c qemu:///system list --all --name | sed '/^$/d' | wc -l)"
report "EXISTING_NETWORK_COUNT=$(virsh -c qemu:///system net-list --all --name | sed '/^$/d' | wc -l)"
report "EXISTING_POOL_COUNT=$(virsh -c qemu:///system pool-list --all --name | sed '/^$/d' | wc -l)"

planned_guests=(FW01 DC01 WS01 FS01 WS02 LNX01 SRV01 SOC01 SO01 DFIR01 KALI01)
existing_domains=$(virsh -c qemu:///system list --all --name)
for guest in "${planned_guests[@]}"; do
    grep -Fxq "$guest" <<<"$existing_domains" && die "planned guest already exists: $guest"
done
grep -Fxq "$LAB_NETWORK" < <(virsh -c qemu:///system net-list --all --name) && die "libvirt network already exists: $LAB_NETWORK"

if ip link show "$LAB_BRIDGE" >/dev/null 2>&1; then
    die "host link name already exists: $LAB_BRIDGE"
fi

nm_uuids=$(nmcli -g UUID connection show) || die "NetworkManager inspection failed; refusing to continue"
while IFS= read -r uuid; do
    [[ -n "$uuid" ]] || continue
    profile=$(nmcli -g connection.id,connection.interface-name connection show uuid "$uuid") ||
        die "NetworkManager inspection failed; refusing to continue"
    if grep -Fixq "$LAB_BRIDGE" <<<"$profile"; then
        die "NetworkManager already references $LAB_BRIDGE"
    fi
done <<<"$nm_uuids"

python3 - "$WORK_DIR/routes.before.json" <<'PY'
import ipaddress
import json
import sys

zones = [ipaddress.ip_network(f"10.10.{octet}.0/24") for octet in (10, 20, 30, 99, 250)]
routes = json.load(open(sys.argv[1], encoding="utf-8"))
for route in routes:
    destination = route.get("dst")
    if not destination or destination == "default":
        continue
    network = ipaddress.ip_network(destination, strict=False)
    if any(network.overlaps(zone) for zone in zones):
        raise SystemExit(f"route overlaps planned lab subnet: {network}")
PY
report "PLANNED_SUBNET_ROUTE_CONFLICT=none"

if virsh -c qemu:///system net-info default >/dev/null 2>&1; then
    default_xml=$(virsh -c qemu:///system net-dumpxml default)
    python3 - "$default_xml" <<'PY'
import sys
import xml.etree.ElementTree as ET

root = ET.fromstring(sys.argv[1])
if root.find("forward[@mode='nat']") is None:
    raise SystemExit("existing default network is not NAT; refusing to modify or rely on it")
addr = root.find("ip[@address='192.168.122.1']")
if addr is None or addr.get("prefix", addr.get("netmask")) not in ("24", "255.255.255.0"):
    raise SystemExit("existing default network does not match the lab's documented WAN plan")
PY
    report "DEFAULT_NAT_NETWORK=present_and_compatible"
else
    report "DEFAULT_NAT_NETWORK=absent_guest_WAN_phase_remains_blocked"
fi

packages=(virt-install openvswitch libvirt-daemon-kvm libvirt-client qemu-kvm edk2-ovmf swtpm)
repo_ids=$(dnf repolist --enabled 2>/dev/null | awk 'NR > 1 {print $1}')
grep -Fxq fedora <<<"$repo_ids" || die "enabled Fedora repository is unavailable"
grep -Fxq updates <<<"$repo_ids" || die "enabled Fedora updates repository is unavailable"
report "PACKAGE_SOURCES=fedora,updates_only"

if (( DRY_RUN )); then
    dnf --assumeno --disablerepo='*' --enablerepo=fedora --enablerepo=updates install "${packages[@]}" >/dev/null
    report "DEPENDENCIES=would_install_or_confirm_present"
else
    dnf -y --disablerepo='*' --enablerepo=fedora --enablerepo=updates install "${packages[@]}"
    report "DEPENDENCIES=installed_or_confirmed_present"
fi

if (( DRY_RUN )); then
    report "DEPENDENCY_CHECK=deferred_until_non_dry_run"
else
    for command in ovs-vsctl virt-install; do
        command -v "$command" >/dev/null || die "dependency still missing after installation: $command"
    done
fi

if command -v ovs-vsctl >/dev/null && ovs-vsctl --timeout=5 br-exists "$LAB_BRIDGE"; then
    die "Open vSwitch bridge already exists: $LAB_BRIDGE"
fi

if (( DRY_RUN )); then
    mutate modprobe openvswitch
    mutate systemctl enable --now openvswitch
    mutate ovs-vsctl --timeout=5 add-br "$LAB_BRIDGE"
    mutate virsh -c qemu:///system net-define "$XML_FILE"
    mutate virsh -c qemu:///system net-start "$LAB_NETWORK"
    report "RESULT=DRY_RUN complete_no_changes_applied"
    printf 'DRY RUN complete. No bridge or libvirt network was created.\nReport: %s\n' "$REPORT_FILE"
    exit 0
fi

modprobe openvswitch
systemctl enable --now openvswitch
if ovs-vsctl --timeout=5 br-exists "$LAB_BRIDGE"; then
    die "Open vSwitch bridge appeared during setup: $LAB_BRIDGE"
fi
ovs-vsctl --timeout=5 add-br "$LAB_BRIDGE"
CREATED_BRIDGE=1
ovs-vsctl --timeout=5 set Bridge "$LAB_BRIDGE" external_ids:owner=slokart-home-lab
owner=$(ovs-vsctl --timeout=5 get Bridge "$LAB_BRIDGE" external_ids:owner) || die "cannot verify bridge ownership"
[[ "$owner" == '"slokart-home-lab"' || "$owner" == "slokart-home-lab" ]] || die "bridge ownership verification failed"
BRIDGE_OWNED=1
ports=$(ovs-vsctl --timeout=5 list-ports "$LAB_BRIDGE") || die "cannot inspect new bridge ports"
[[ -z "$ports" ]] || die "new bridge unexpectedly has ports"
bridge_ipv4=$(ip -4 addr show dev "$LAB_BRIDGE") || die "cannot inspect new bridge IPv4 addresses"
[[ -z "$(awk '/inet / {print}' <<<"$bridge_ipv4")" ]] || die "new bridge unexpectedly has an IPv4 address"
bridge_ipv6=$(ip -6 addr show dev "$LAB_BRIDGE") || die "cannot inspect new bridge IPv6 addresses"
[[ -z "$(awk '/inet6 / {print}' <<<"$bridge_ipv6")" ]] || die "new bridge unexpectedly has an IPv6 address"
bridge_routes=$(ip route show dev "$LAB_BRIDGE") || die "cannot inspect new bridge IPv4 routes"
[[ -z "$bridge_routes" ]] || die "new bridge unexpectedly has a route"
bridge_routes6=$(ip -6 route show dev "$LAB_BRIDGE") || die "cannot inspect new bridge IPv6 routes"
[[ -z "$bridge_routes6" ]] || die "new bridge unexpectedly has an IPv6 route"
report "BRIDGE_CREATED=$LAB_BRIDGE"
report "BRIDGE_PORTS=empty"
report "BRIDGE_IPV4=none"
report "BRIDGE_ROUTES=none"

virsh -c qemu:///system net-define "$XML_FILE"
DEFINED_NETWORK=1
virsh -c qemu:///system net-start "$LAB_NETWORK"
report "LIBVIRT_NETWORK_DEFINED=$LAB_NETWORK"
report "LIBVIRT_NETWORK_ACTIVE=$LAB_NETWORK"

net_info=$(virsh -c qemu:///system net-info "$LAB_NETWORK") || die "cannot inspect new libvirt network"
grep -Eq '^Active:[[:space:]]+yes$' <<<"$net_info" || die "new libvirt network is not active"
ports=$(ovs-vsctl --timeout=5 list-ports "$LAB_BRIDGE") || die "cannot inspect lab bridge ports after network start"
[[ -z "$ports" ]] || die "lab bridge has unexpected ports after network start"
bridge_ipv4=$(ip -4 addr show dev "$LAB_BRIDGE") || die "cannot inspect lab bridge IPv4 addresses after network start"
[[ -z "$(awk '/inet / {print}' <<<"$bridge_ipv4")" ]] || die "lab bridge received an IPv4 address"
bridge_ipv6=$(ip -6 addr show dev "$LAB_BRIDGE") || die "cannot inspect lab bridge IPv6 addresses after network start"
[[ -z "$(awk '/inet6 / {print}' <<<"$bridge_ipv6")" ]] || die "lab bridge received an IPv6 address"
bridge_routes=$(ip route show dev "$LAB_BRIDGE") || die "cannot inspect lab bridge IPv4 routes after network start"
[[ -z "$bridge_routes" ]] || die "lab bridge received a route"
bridge_routes6=$(ip -6 route show dev "$LAB_BRIDGE") || die "cannot inspect lab bridge IPv6 routes after network start"
[[ -z "$bridge_routes6" ]] || die "lab bridge received an IPv6 route"

ip -j -4 route show table all >"$WORK_DIR/routes.after.json"
AFTER_ROUTE_HASH=$(sha256sum "$WORK_DIR/routes.after.json" | awk '{print $1}')
report "ROUTES_AFTER_SHA256=$AFTER_ROUTE_HASH"
[[ "$BEFORE_ROUTE_HASH" == "$AFTER_ROUTE_HASH" ]] || die "host route table changed unexpectedly"
ip -j -6 route show table all >"$WORK_DIR/routes6.after.json"
AFTER_IPV6_ROUTE_HASH=$(sha256sum "$WORK_DIR/routes6.after.json" | awk '{print $1}')
report "IPV6_ROUTES_AFTER_SHA256=$AFTER_IPV6_ROUTE_HASH"
[[ "$BEFORE_IPV6_ROUTE_HASH" == "$AFTER_IPV6_ROUTE_HASH" ]] || die "host IPv6 route table changed unexpectedly"
ip route get 1.1.1.1 >/dev/null || die "host route lookup failed after setup"
if getent ahostsv4 example.com >/dev/null 2>&1; then
    report "DNS_AFTER=pass"
else
    report "DNS_AFTER=unavailable_or_failed"
fi
report "HOST_ROUTE_HASH_UNCHANGED=yes"
report "PHYSICAL_PORT_ATTACHMENTS=none"
report "NETWORKMANAGER_MODIFIED=no"
report "FIREWALL_MODIFIED=no"
report "SELINUX_MODIFIED=no"
report "GUESTS_CREATED=no"
report "WAN_CONNECTED=no"
report "RESULT=SUCCESS substrate_ready_guest_creation_not_performed"

cat <<EOF
Setup complete: isolated substrate only.

Created:
  - Open vSwitch bridge: $LAB_BRIDGE
  - Active libvirt network: $LAB_NETWORK

Verified:
  - No physical interface was attached.
  - The bridge has no host IP and no host route.
  - The host route table is unchanged.
  - No guests were created.
  - No WAN adapter was connected.

Sanitized report: $REPORT_FILE

Rollback if required:
  sudo virsh -c qemu:///system net-destroy $LAB_NETWORK
  sudo virsh -c qemu:///system net-undefine $LAB_NETWORK
  sudo ovs-vsctl --timeout=5 list-ports $LAB_BRIDGE
  # Only if the port list is empty and this was the bridge created by this run:
  sudo ovs-vsctl --timeout=5 del-br $LAB_BRIDGE

Package and Open vSwitch service changes are intentionally not removed by
automatic rollback because they may be shared by other virtualization work.
EOF
