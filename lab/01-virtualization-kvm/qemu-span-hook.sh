#!/usr/bin/env bash
# Install to: /etc/libvirt/hooks/qemu (chmod 755 && restorecon -v /etc/libvirt/hooks/qemu)
# Automatically mirrors all ovs-lab VLAN traffic to SO01's sniffing tap (so01-span).
set -euo pipefail

VM_NAME="$1"
ACTION="$2"
BRIDGE="ovs-lab"
SPAN_PORT="so01-span"

if [[ "$VM_NAME" == "SO01" ]]; then
  case "$ACTION" in
    started)
      ovs-vsctl --if-exists clear bridge "$BRIDGE" mirrors
      ovs-vsctl \
        -- --id=@p get port "$SPAN_PORT" \
        -- --id=@m create mirror name=lab-span select-all=true output-port=@p \
        -- set bridge "$BRIDGE" mirrors=@m
      ;;
    stopped|release)
      ovs-vsctl --if-exists clear bridge "$BRIDGE" mirrors
      ;;
  esac
fi
