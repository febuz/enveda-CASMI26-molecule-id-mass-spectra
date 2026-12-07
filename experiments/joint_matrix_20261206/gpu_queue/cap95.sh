#!/bin/bash
# cap95 (Claude 06-12; owner: "alle processes mogen max 95% gebruiken om het besturingssysteem ruimte te laten, bouw dat in
# voor alle vervolgtrainingen"). Runs a command in the user slice casmi95.slice. That slice's CPUQuota is 95% of all
# logical CPUs together, so our jobs as a group never take the last 5% from the OS. Default nice 19; set CAP95_NICE=0 for a
# GPU-feeding main loop. The command's exit code is returned.
# Fallback if the user systemd bus is unreachable: taskset to 91 of 96 CPUs (CPUs 0,1,24,48,72 left free) at the same nice.
# Usage: cap95.sh CMD ARGS...
set -u
export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
N=$(nproc --all); Q=$(( N * 95 )); NI=${CAP95_NICE:-19}
if systemctl --user set-property --runtime casmi95.slice CPUQuota=${Q}% >/dev/null 2>&1; then
    exec systemd-run --user --scope --quiet --collect --slice=casmi95.slice -- nice -n "$NI" "$@"
fi
echo "cap95: user systemd unavailable, taskset fallback" >&2
exec taskset -c 2-23,25-47,49-71,73-95 nice -n "$NI" "$@"
