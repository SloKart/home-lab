#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C

say() { printf '%s=%s\n' "$1" "$2"; }
active() {
    if command -v systemctl >/dev/null 2>&1 && systemctl is-active --quiet "$1"; then
        say "service_$1" active
    else
        say "service_$1" inactive-or-unavailable
    fi
}

say hostname "$(hostname --fqdn 2>/dev/null || hostname)"
say kernel "$(uname -srmo)"
if test -r /etc/os-release; then
    . /etc/os-release
    say os "${PRETTY_NAME:-unknown}"
fi
say memory_available_kib "$(awk '/MemAvailable:/ {print $2}' /proc/meminfo 2>/dev/null || echo unknown)"
say root_disk "$(df -P / | awk 'NR==2 {print $5 " used, " $4 " available"}')"
say time_sync "$(timedatectl show --property=NTPSynchronized --value 2>/dev/null || echo unavailable)"
if command -v getenforce >/dev/null 2>&1; then
    say selinux "$(getenforce)"
else
    say selinux unavailable
fi
if command -v sshd >/dev/null 2>&1; then
    if sshd -t; then say sshd_config valid; else say sshd_config invalid; fi
else
    say sshd_config unavailable
fi
active ssh
active auditd
active rsyslog
active fail2ban
if command -v ufw >/dev/null 2>&1; then
    say ufw "$(ufw status | head -1)"
else
    say ufw unavailable
fi
