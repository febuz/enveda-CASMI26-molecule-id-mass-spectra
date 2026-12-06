#!/bin/bash
# Claude 06-12: like then_worker.sh, but first releases a job reserved by a holder process. A lock owned by a live holder makes
# every other worker skip that job (worker.sh claim rule), so e.g. fgn_train cannot start next to search_B on the same GPU.
# Usage: bash then_release_worker.sh WAIT_PID HOLD_PID HELD_JOB GPU JOB...
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; P=$1; H=$2; HJ=$3; shift 3
while kill -0 "$P" 2>/dev/null; do sleep 60; done
read ob op < $Q/locks/$HJ/owner 2>/dev/null
[ "$op" = "$H" ] && [ ! -f $Q/done/$HJ.rc ] && rm -f $Q/locks/$HJ/owner && rmdir $Q/locks/$HJ
kill "$H" 2>/dev/null
echo "then_release_worker: pid $P gone, released $HJ (holder $H) $(date -u +%FT%TZ), starting worker.sh $*"
exec bash "$(dirname "$0")/worker.sh" "$@"
