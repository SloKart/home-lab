#!/usr/bin/env bash
# Manage lifecycle, snapshots, and OVS mirror status for the Fedora KVM home lab.
set -euo pipefail

VMS=(FW01 DC01 WS01 SRV01 SO01 KALI01 DFIR01)
CMD="${1:-status}"
SNAP="${2:-baseline-clean}"

case "$CMD" in
  start)
    for vm in "${VMS[@]}"; do
      sudo virsh dominfo "$vm" &>/dev/null && sudo virsh start "$vm" || true
      [[ "$vm" == "FW01" ]] && sleep 15
    done
    ;;
  stop)
    for vm in "${VMS[@]}"; do
      sudo virsh dominfo "$vm" &>/dev/null && sudo virsh shutdown "$vm" || true
    done
    ;;
  snapshot)
    for vm in "${VMS[@]}"; do
      if sudo virsh dominfo "$vm" &>/dev/null; then
        sudo virsh snapshot-create-as "$vm" "$SNAP" "Clean lab state: $SNAP" --atomic
      fi
    done
    ;;
  revert)
    for vm in "${VMS[@]}"; do
      if sudo virsh dominfo "$vm" &>/dev/null; then
        sudo virsh snapshot-revert "$vm" "$SNAP"
      fi
    done
    ;;
  status)
    sudo virsh list --all
    echo "--- OVS Bridge & SPAN Mirror ---"
    sudo ovs-vsctl list mirror
    ;;
  *)
    echo "Usage: $0 {start|stop|status|snapshot [name]|revert [name]}"
    exit 1
    ;;
esac
