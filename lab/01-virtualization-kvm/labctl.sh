#!/usr/bin/env bash
# Run explicitly with bash. No snapshots or automatic disk rollback.
set -euo pipefail
export LC_ALL=C
v() { virsh -c qemu:///system "$@"; }
case "${2:-core}" in
    core) guests=(DC01 WS01) ;;
    gateway-core) guests=(FW01 DC01 WS01) ;;
    business) guests=(DC01 WS01 FS01 WS02) ;;
    web) guests=(FW01 DC01 WS01 SRV01) ;;
    security) guests=(FW01 DC01 SOC01 WS01) ;;
    soc) guests=(FW01 DC01 SOC01 WS01) ;;
    forensics) guests=(DFIR01) ;;
    offline) guests=(DFIR01) ;;
    *) echo "Choose core, gateway-core, business, web, security, soc or forensics" >&2; exit 2 ;;
esac
# Preserve the historical SO01 guest name if SOC01 has not been deliberately
# renamed yet. This only resolves a name; it never creates or changes a guest.
for i in "${!guests[@]}"; do
    if [[ "${guests[i]}" == SOC01 ]] && ! v dominfo SOC01 >/dev/null 2>&1 && v dominfo SO01 >/dev/null 2>&1; then
        guests[i]=SO01
    fi
done
case "${1:-status}" in
    status)
        for guest in "${guests[@]}"; do
            echo "$guest: $(v domstate "$guest" || echo unavailable)"
        done ;;
    start)
        for guest in "${guests[@]}"; do
            state=$(v domstate "$guest")
            case "$state" in
                running) continue ;;
                'shut off') v start "$guest" ;;
                *) echo "$guest: unexpected state: $state" >&2; exit 1 ;;
            esac
            if [[ "$guest" == FW01 || "$guest" == DC01 ]]; then
                read -r -p "Confirm $guest services are healthy in virt-manager [yes/no] " ok
                [[ "$ok" == yes ]] || exit 1
            fi
        done ;;
    stop)
        for ((i=${#guests[@]}-1; i>=0; i--)); do
            guest=${guests[i]}
            state=$(v domstate "$guest")
            [[ "$state" == 'shut off' ]] && continue
            v shutdown "$guest"
            for ((j=0; j<90; j++)); do
                state=$(v domstate "$guest")
                [[ "$state" == 'shut off' ]] && break
                sleep 2
            done
            [[ "$state" == 'shut off' ]] || { echo "Timeout: $guest remains active" >&2; exit 1; }
        done ;;
    *) echo "Usage: bash labctl.sh {status|start|stop} [core|business|security|forensics]" >&2; exit 2 ;;
esac
