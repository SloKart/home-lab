#!/usr/bin/env bash
# Optional libvirt QEMU hook. Never call virsh inside a hook.
set -euo pipefail
case ${1:-} in
    SO01) port=so01-span; name=lab-span-so01 ;;
    SOC01) port=soc01-span; name=lab-span-soc01 ;;
    *) exit 0 ;;
esac
case ${2:-} in started|stopped|release) ;; *) exit 0 ;; esac
ovs() { ovs-vsctl --timeout=5 "$@"; }
bridge=ovs-lab
old=$(ovs --bare --no-heading --columns=_uuid find Mirror "name=$name" external_ids:owner=slokart-lab)
[[ "$old" != *$'\n'* ]] || { echo "Duplicate lab mirrors" >&2; exit 1; }
if [[ "$2" != started ]]; then
    if [[ -n "$old" ]]; then ovs remove Bridge "$bridge" mirrors "$old"; fi
    exit 0
fi
[[ $(ovs port-to-br "$port") == "$bridge" ]] || { echo "Wrong bridge" >&2; exit 1; }
[[ $(ovs get Port "$port" tag) == 4094 ]] || { echo "Check SPAN parking tag" >&2; exit 1; }
ops=()
if [[ -n "$old" ]]; then ops+=(-- remove Bridge "$bridge" mirrors "$old"); fi
ovs "${ops[@]}" -- --id=@p get Port "$port" \
    -- --id=@m create Mirror "name=$name" external_ids:owner=slokart-lab \
    select-all=true output-port=@p -- add Bridge "$bridge" mirrors @m
