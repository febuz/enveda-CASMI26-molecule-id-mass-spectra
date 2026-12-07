# Search channel S (PREREG_P1_P3.md addendum "Search channel S"): kNN over the harness-rule library + Tanimoto transfer, per view_lib.
# Needs both Search halves complete (DONES_*.json for 0-1,270,000 and 1,270,000-2,539,608; s_knn.py asserts this). Runs in minutes; rerun is idempotent.
E=/media/knight2/claude-data/knight1/casmi26_ultrams/emb_search; O=/media/knight2/claude-data/knight1/joint_matrix_20261206/s_r3
for i in $(seq 1 180); do [ -f $E/DONES_0_1270000.json ] && [ -f $E/DONES_1270000_2539608.json ] && break; sleep 60; done
[ -f $O/scores_long_s.json ] && { echo "s_knn output exists"; exit 0; }
cd /media/knight2/claude-data/knight1/joint_matrix_20261206 && OMP_NUM_THREADS=16 POLARS_MAX_THREADS=16 python3 -u s_knn.py $O $E
