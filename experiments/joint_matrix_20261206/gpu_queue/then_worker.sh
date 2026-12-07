#!/bin/bash
# Claude 06-12: start a queue worker when an earlier worker process exits, so a GPU never idles between job lists and no running
# worker is edited. Usage: bash then_worker.sh WAIT_PID GPU JOB... (jobs already done or claimed are skipped by worker.sh itself)
P=$1; shift
while kill -0 "$P" 2>/dev/null; do sleep 60; done
echo "then_worker: pid $P gone $(date -u +%FT%TZ), starting worker.sh $*"
exec bash "$(dirname "$0")/worker.sh" "$@"
