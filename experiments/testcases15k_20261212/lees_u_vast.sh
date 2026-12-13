#!/bin/bash
# The one read of shards 35-44 (U-vast), in one step. Run on node2, after the time was announced on the bus.
#   lees_u_vast.sh [NAME=lists.parquet ...]      extra frozen lists, for example a later variant
# Stops before any label is opened when a list file is missing or differs from the announced sha256.
set -euo pipefail
cd /media/knight2/claude-data/knight1/testcases15k_20261212
O=/dev/shm/testcases15k/z4out; W=/media/knight2/claude-data/knight1/experimenten_20261212/u_vast
[ ! -e $O/confirm_read.json ] || { echo "already read: $O/confirm_read.json"; exit 1; }
check() { [ "$(sha256sum "$1" | cut -c1-8)" = "$2" ] || { echo "sha256 differs: $1"; exit 1; }; }
check $O/U_vast_V39cv_notebook.parquet aaeaadea; check z4_train.py 06c9de69
check $W/W_E5.parquet cee62ae2; check $W/W_T.parquet 9d60496c; check $W/W_B.parquet 1e88bcda; check $W/W_F.parquet 23ef6f22; check $W/W_C.parquet 12d930d7
X=(--extra V39cv_nb=$O/U_vast_V39cv_notebook.parquet); for n in E5 T B F C; do X+=(--extra W_$n=$W/W_$n.parquet); done
for e in "$@"; do f=${e#*=}; [ -s "$f" ] || { echo "missing: $f"; exit 1; }; X+=(--extra "$e"); done
export NUMPY_MADVISE_HUGEPAGE=0 OMP_NUM_THREADS=6 POLARS_MAX_THREADS=6
P="nice -n 15 numactl --membind=1,2 --physcpubind=30-47,78-95"
echo "start $(date -u +%FT%TZ)"
$P python3 z4_train.py confirm --nthread 6 "${X[@]}" > logs/confirm_read.log 2>&1 || { tail -5 logs/confirm_read.log; exit 1; }
$P python3 confirm_notebook.py $O/confirm_read.parquet $O/confirm_read_lists.parquet $O/U_vast_V39cv_notebook.parquet $O/klasse_U_vast.parquet $O/confirm_notebook.json
sha256sum $O/confirm_read.json $O/confirm_read.parquet $O/confirm_read_lists.parquet $O/confirm_notebook.json
echo "end $(date -u +%FT%TZ)"
