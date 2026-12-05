#!/bin/sh
# Run inside the independent node2 Git clone; never on the laptop.
set -eu
[ "$(hostname)" = node2 ] || { echo 'node2 only' >&2; exit 1; }
BASE=/mnt/pmem1/casmi26/research_ext/metacyc_20261202
[ ! -e "$BASE/prototype_results/report.json" ] || { echo 'Result exists: use a preregistered new output path before any rerun' >&2; exit 1; }
ulimit -v 4194304
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 POLARS_MAX_THREADS=2
exec timeout 300s nice -n 15 "$BASE/env/bin/python" experiments/daily_m4_20261202/pathway_prototypes.py --data /mnt/pmem1/casmi26/research_ext/metacyc_20261201/data --out "$BASE/prototype_results"
