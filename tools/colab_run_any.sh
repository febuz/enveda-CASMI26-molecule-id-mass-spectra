#!/bin/bash
# colab_run_any.sh: robust Colab GPU run (Claude, 01-12; issue #15; owner: "onderzoek ook de oorzaak en fix Service Unavailable").
# Cause: POST /tun/m/assign returns 503 when Colab has no free capacity for the requested accelerator (seen for L4 on 01-12 ~20:00Z),
# while the account (Pro, ~128 compute units) and other types (T4) were fine. The CLI itself retries 502/503/504 only 3x (10/20/40 s)
# for ONE accelerator. Fix: longer retries per type (COLAB_CLI_ASSIGN_RETRIES/COLAB_CLI_RETRY_BACKOFF) and a fallback chain over types.
# Usage: tools/colab_run_any.sh "L4 T4 A100 G4" SESSION_PREFIX script.py [extra colab run args...]
set -u
TYPES="$1"; PREFIX="$2"; SCRIPT="$3"; shift 3
export COLAB_CLI_ASSIGN_RETRIES="${COLAB_CLI_ASSIGN_RETRIES:-5}" COLAB_CLI_RETRY_BACKOFF="${COLAB_CLI_RETRY_BACKOFF:-15}"
for G in $TYPES; do
  LOG=$(mktemp); echo "[colab_run_any] trying $G (retries $COLAB_CLI_ASSIGN_RETRIES, backoff $COLAB_CLI_RETRY_BACKOFF s)" >&2
  ~/bin/colab run --gpu "$G" -s "$PREFIX-$G" "$@" "$SCRIPT" 2>&1 | tee "$LOG"; rc=${PIPESTATUS[0]}
  if grep -qE "Service Unavailable|ColabRequestError: Failed to issue request POST .*assign" "$LOG"; then
    echo "[colab_run_any] $G: no capacity (503), next type" >&2; rm -f "$LOG"; continue
  fi
  rm -f "$LOG"; echo "[colab_run_any] finished on $G (rc $rc)" >&2; exit $rc
done
echo "[colab_run_any] no accelerator from '$TYPES' available" >&2; exit 75
