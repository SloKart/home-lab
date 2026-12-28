#!/usr/bin/env bash
# Run explicitly with bash. No snapshots or automatic disk rollback.
set -euo pipefail
export LC_ALL=C
v() { virsh -c qemu:///system "$@"; }
case "${2:-core}" in
    core) guests=(FW01 DC01 WS01) ;;
    business) guests=(FW01 DC01 WS01 SRV01) ;;
    web) guests=(FW01 DC01 WS01 SRV01) ;;
    security) guests=(FW01 DC01 SO01 WS01 SRV01) ;;
    soc) guests=(FW01 DC01 SO01 WS01 SRV01) ;;
    forensics) guests=(DFIR01) ;;
    offline) guests=(DFIR01) ;;
    *) echo "Choose core, web, soc or offline" >&2; exit 2 ;;
esac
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
