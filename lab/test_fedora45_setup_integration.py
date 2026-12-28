import os
from pathlib import Path
import signal
import subprocess
import tempfile
import textwrap
import time
import unittest


ROOT = Path(__file__).parent
SCRIPT = ROOT / "01-virtualization-kvm" / "fedora45-setup.sh"


def is_fedora45():
    values = {}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                values[key] = value.strip('"')
    except OSError:
        return False
    return values.get("ID") == "fedora" and values.get("VERSION_ID") == "45"


@unittest.skipUnless(is_fedora45(), "mock harness uses the Fedora 45 host contract")
class FedoraSetupIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.bin = self.root / "bin"
        self.state = self.root / "state"
        self.work = self.root / "work"
        self.bin.mkdir()
        self.state.mkdir()
        self.work.mkdir()
        self.log = self.root / "commands.log"
        self._write_mocks()

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, name, body):
        path = self.bin / name
        path.write_text(textwrap.dedent(body))
        path.chmod(0o755)

    def _write_mocks(self):
        self._write("id", r"""
            #!/usr/bin/env bash
            if [[ ${1:-} == -u ]]; then
                echo 0
            else
                exec /usr/bin/id "$@"
            fi
        """)
        self._write("getenforce", r"""
            #!/usr/bin/env bash
            echo Enforcing
        """)
        self._write("firewall-cmd", r"""
            #!/usr/bin/env bash
            case "$*" in
                *"--state"*) echo running ;;
                *"--get-active-zones"*) printf 'public\n  interfaces: eth0\n' ;;
            esac
        """)
        self._write("nmcli", r"""
            #!/usr/bin/env bash
            echo "nmcli $*" >> "$MOCK_LOG"
            if [[ ${MOCK_FAIL_NMCLI:-0} == 1 ]]; then
                exit 77
            fi
            if [[ ${MOCK_FAIL_NMCLI_PROFILE:-0} == 1 && "$*" == *"connection show uuid"* ]]; then
                exit 78
            fi
            if [[ "$*" == "-g UUID connection show" ]]; then
                printf 'uuid-1\n'
            elif [[ "$*" == *"connection show uuid"* ]]; then
                printf 'profile-1\n'
            fi
            exit 0
        """)
        self._write("modprobe", r"""
            #!/usr/bin/env bash
            echo "modprobe $*" >> "$MOCK_LOG"
        """)
        self._write("mktemp", r"""
            #!/usr/bin/env bash
            if [[ ${1:-} == -d ]]; then
                echo "$MOCK_TMP"
            else
                exec /usr/bin/mktemp "$@"
            fi
        """)
        self._write("systemctl", r"""
            #!/usr/bin/env bash
            echo "systemctl $*" >> "$MOCK_LOG"
        """)
        self._write("dnf", r"""
            #!/usr/bin/env bash
            echo "dnf $*" >> "$MOCK_LOG"
            [[ ${MOCK_FAIL_DNF:-0} == 1 ]] && exit 42
            if [[ "$*" == *"repolist --enabled"* ]]; then
                printf 'repo id                         repo name\nfedora                            Fedora\nupdates                           Updates\n'
            fi
        """)
        self._write("virt-install", r"""
            #!/usr/bin/env bash
            echo "virt-install $*" >> "$MOCK_LOG"
        """)
        self._write("virsh", r"""
            #!/usr/bin/env bash
            joined="$*"
            echo "virsh $joined" >> "$MOCK_LOG"
            network="$MOCK_STATE/network"
            if [[ "$joined" == *"net-list --all --name"* ]]; then
                if [[ ${MOCK_FAIL_NETWORK_VERIFY:-0} == 1 && -f "$network-undefined" ]]; then
                    exit 46
                fi
                if [[ -f "$network" ]]; then
                    printf 'ovs-lab\n'
                fi
                exit 0
            elif [[ "$joined" == *"list --all --name"* ]]; then
                exit 0
            elif [[ "$joined" == *"list --all"* ]]; then
                exit 0
            elif [[ "$joined" == *"pool-list"* ]]; then
                exit 0
            elif [[ "$joined" == *"net-info default"* ]]; then
                exit 1
            elif [[ "$joined" == *"net-info ovs-lab"* ]]; then
                [[ -f "$network" ]] || exit 1
                if [[ $(<"$network") == active ]]; then
                    printf 'Name: ovs-lab\nActive: yes\n'
                else
                    printf 'Name: ovs-lab\nActive: no\n'
                fi
            elif [[ "$joined" == *"net-define"* ]]; then
                printf defined >"$network"
            elif [[ "$joined" == *"net-start"* ]]; then
                [[ ${MOCK_FAIL_NETWORK_START:-0} == 1 ]] && exit 44
                printf active >"$network"
            elif [[ "$joined" == *"net-destroy"* ]]; then
                printf defined >"$network"
            elif [[ "$joined" == *"net-undefine"* ]]; then
                : >"$network-undefined"
                rm -f "$network"
            fi
        """)
        self._write("ovs-vsctl", r"""
            #!/usr/bin/env bash
            joined="$*"
            echo "ovs-vsctl $joined" >> "$MOCK_LOG"
            bridge="$MOCK_STATE/bridge"
            owner="$MOCK_STATE/owner"
            ports="$MOCK_STATE/ports"
            case "$joined" in
                *"br-exists ovs-lab"*)
                    [[ -f "$bridge" ]]
                    ;;
                *"add-br ovs-lab"*)
                    printf present >"$bridge"
                    ;;
                *"set Bridge ovs-lab external_ids:owner=slokart-home-lab"*)
                    printf 'owner=slokart-home-lab' >"$owner"
                    ;;
                *"get Bridge ovs-lab external_ids"*)
                    if [[ ${MOCK_DELAY_AFTER_ADD:-0} != 0 ]]; then
                        # A SIGTERM during the ownership probe must make the
                        # mocked command fail closed; otherwise the shell can
                        # continue to the final successful predicate and hide
                        # the interrupted probe.
                        sleep "$MOCK_DELAY_AFTER_ADD" || exit $?
                    fi
                    [[ -f "$owner" ]] && printf '"slokart-home-lab"' || exit 1
                    ;;
                *"list-ports ovs-lab"*)
                    [[ ${MOCK_FAIL_PORTS:-0} == 1 ]] && exit 41
                    if [[ ${MOCK_DELAY_AFTER_OWNERSHIP:-0} != 0 && ! -f "$MOCK_STATE/delayed" ]]; then
                        : >"$MOCK_STATE/delayed"
                        sleep "$MOCK_DELAY_AFTER_OWNERSHIP"
                    fi
                    if [[ -f "$ports" ]]; then
                        cat "$ports"
                    fi
                    exit 0
                    ;;
                *"del-br ovs-lab"*)
                    rm -f "$bridge" "$owner" "$ports"
                    ;;
            esac
        """)
        self._write("ip", r"""
            #!/usr/bin/env bash
            joined="$*"
            echo "ip $joined" >> "$MOCK_LOG"
            bridge="$MOCK_STATE/bridge"
            if [[ "$joined" == "link show ovs-lab" ]]; then
                [[ -f "$bridge" ]]
            elif [[ "$joined" == "-j -4 route show table all" ]]; then
                printf '[{"dst":"default","gateway":"192.0.2.1","dev":"eth0"}]'
            elif [[ "$joined" == "-j -6 route show table all" ]]; then
                printf '[]'
            elif [[ "$joined" == "-4 route show default" ]]; then
                printf 'default via 192.0.2.1 dev eth0\n'
            elif [[ "$joined" == "route get 1.1.1.1" ]]; then
                printf '1.1.1.1 via 192.0.2.1 dev eth0\n'
            elif [[ "$joined" == "-4 addr show dev ovs-lab" ]]; then
                if [[ ${MOCK_BAD_IPV4:-0} == 1 && -f "$bridge" ]]; then
                    printf 'inet 10.10.10.5/24\n'
                fi
                exit 0
            elif [[ "$joined" == "-6 addr show dev ovs-lab" ]]; then
                if [[ ${MOCK_BAD_IPV6:-0} == 1 && -f "$bridge" ]]; then
                    printf 'inet6 2001:db8::5/64\n'
                fi
                exit 0
            elif [[ "$joined" == "route show dev ovs-lab" ]]; then
                count="$MOCK_STATE/route-count"
                n=0
                [[ -f "$count" ]] && n=$(<"$count")
                n=$((n + 1))
                printf '%s' "$n" >"$count"
                if [[ ${MOCK_FAIL_POST_ROUTE:-0} == 1 && $n -ge 2 ]]; then
                    exit 43
                fi
                exit 0
            elif [[ "$joined" == "-6 route show dev ovs-lab" ]]; then
                if [[ ${MOCK_BAD_IPV6_ROUTE:-0} == 1 && -f "$bridge" ]]; then
                    printf '2001:db8::/64 dev ovs-lab\n'
                fi
            fi
        """)

    def run_setup(self, *args, report=None, **extra):
        report = report or self.root / "report.txt"
        env = os.environ.copy()
        env.update({
            "PATH": f"{self.bin}:{env['PATH']}",
            "MOCK_LOG": str(self.log),
            "MOCK_STATE": str(self.state),
            "MOCK_TMP": str(self.work),
        })
        env.update(extra)
        completed = subprocess.run(
            ["bash", str(SCRIPT), "--report", str(report), *args],
            text=True,
            capture_output=True,
            env=env,
        )
        return completed, report.read_text() if report.exists() else ""

    def test_success_creates_isolated_substrate_and_verifies_removal_contract(self):
        result, report = self.run_setup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.state / "bridge").exists())
        self.assertTrue((self.state / "network").read_text() == "active")
        self.assertIn("RESULT=SUCCESS", report)
        self.assertIn("NETWORK_XML=valid", report)
        self.assertNotIn("add-port", self.log.read_text())

    def test_dry_run_uses_assumeno_without_assumeyes_and_creates_nothing(self):
        result, report = self.run_setup("--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        log = self.log.read_text()
        self.assertIn("--assumeno", log)
        self.assertNotIn("-y --assumeno", log)
        self.assertFalse((self.state / "bridge").exists())
        self.assertFalse((self.state / "network").exists())
        self.assertIn("RESULT=DRY_RUN", report)

    def test_dependency_failure_leaves_no_owned_resources(self):
        result, report = self.run_setup(MOCK_FAIL_DNF="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.state / "bridge").exists())
        self.assertFalse((self.state / "network").exists())
        self.assertIn("RESULT=EXIT", report)

    def test_post_creation_failure_rolls_back_and_verifies_deletion(self):
        result, report = self.run_setup(MOCK_FAIL_POST_ROUTE="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.state / "bridge").exists())
        self.assertFalse((self.state / "network").exists())
        self.assertIn("ROLLBACK removed_bridge=ovs-lab verified=yes", report)
        self.assertIn("ROLLBACK complete success=yes", report)

    def test_port_inspection_failure_retains_bridge_without_deleting_it(self):
        result, report = self.run_setup(MOCK_FAIL_PORTS="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.state / "bridge").exists())
        log = self.log.read_text()
        self.assertNotIn("del-br ovs-lab", log)
        self.assertIn("reason=port_check_failed", report)
        self.assertIn("ROLLBACK complete success=no", report)

    def test_ipv6_address_failure_rolls_back(self):
        result, report = self.run_setup(MOCK_BAD_IPV6="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.state / "bridge").exists())
        self.assertIn("IPv6", result.stderr)
        self.assertIn("ROLLBACK removed_bridge=ovs-lab verified=yes", report)

    def test_ipv6_route_failure_rolls_back(self):
        result, report = self.run_setup(MOCK_BAD_IPV6_ROUTE="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.state / "bridge").exists())
        self.assertIn("IPv6 route", result.stderr)
        self.assertIn("ROLLBACK removed_bridge=ovs-lab verified=yes", report)

    def test_networkmanager_failure_fails_closed_before_creation(self):
        result, report = self.run_setup(MOCK_FAIL_NMCLI="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.state / "bridge").exists())
        self.assertIn("NetworkManager inspection failed", result.stderr)
        self.assertIn("RESULT=EXIT", report)

    def test_networkmanager_profile_failure_fails_closed_before_creation(self):
        result, report = self.run_setup(MOCK_FAIL_NMCLI_PROFILE="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.state / "bridge").exists())
        self.assertIn("NetworkManager inspection failed", result.stderr)
        self.assertIn("RESULT=EXIT", report)

    def test_network_start_failure_rolls_back_partial_deployment(self):
        result, report = self.run_setup(MOCK_FAIL_NETWORK_START="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.state / "bridge").exists())
        self.assertFalse((self.state / "network").exists())
        self.assertIn("ROLLBACK removed_network=ovs-lab verified=yes", report)
        self.assertIn("ROLLBACK complete success=yes", report)

    def test_failed_network_removal_is_not_reported_as_success(self):
        result, report = self.run_setup(MOCK_FAIL_NETWORK_VERIFY="1", MOCK_FAIL_POST_ROUTE="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("reason=undefine_not_verified", report)
        self.assertIn("ROLLBACK complete success=no", report)

    def test_sigterm_rolls_back_owned_resources(self):
        report = self.root / "interrupt-report.txt"
        env = os.environ.copy()
        env.update({
            "PATH": f"{self.bin}:{env['PATH']}",
            "MOCK_LOG": str(self.log),
            "MOCK_STATE": str(self.state),
            "MOCK_TMP": str(self.work),
            "MOCK_DELAY_AFTER_ADD": "5",
        })
        process = subprocess.Popen(
            ["bash", str(SCRIPT), "--report", str(report)],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            start_new_session=True,
        )
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline and not (self.state / "bridge").exists():
            time.sleep(0.02)
        self.assertTrue((self.state / "bridge").exists())
        os.killpg(process.pid, signal.SIGTERM)
        stdout, stderr = process.communicate(timeout=5)
        self.assertEqual(process.returncode, 143, (stdout, stderr))
        self.assertTrue((self.state / "bridge").exists())
        self.assertIn("reason=ownership_unverified", report.read_text())
        self.assertIn("ROLLBACK complete success=no", report.read_text())

    def test_sigterm_after_ownership_verification_rolls_back_bridge(self):
        report = self.root / "interrupt-owned-report.txt"
        env = os.environ.copy()
        env.update({
            "PATH": f"{self.bin}:{env['PATH']}",
            "MOCK_LOG": str(self.log),
            "MOCK_STATE": str(self.state),
            "MOCK_TMP": str(self.work),
            "MOCK_DELAY_AFTER_OWNERSHIP": "5",
        })
        process = subprocess.Popen(
            ["bash", str(SCRIPT), "--report", str(report)],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            start_new_session=True,
        )
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline and not (self.state / "delayed").exists():
            time.sleep(0.02)
        self.assertTrue((self.state / "delayed").exists())
        os.killpg(process.pid, signal.SIGTERM)
        stdout, stderr = process.communicate(timeout=5)
        self.assertEqual(process.returncode, 143, (stdout, stderr))
        self.assertFalse((self.state / "bridge").exists())
        self.assertIn("ROLLBACK removed_bridge=ovs-lab verified=yes", report.read_text())

    def test_existing_report_is_not_overwritten(self):
        report_path = self.root / "report.txt"
        report_path.write_text("preserve this report\n")
        result, report = self.run_setup(report=report_path)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(report, "preserve this report\n")
