# DreaMS channel D (PREREG_P1_P3.md addendum "channel D (DreaMS kNN)", 16:36 UTC): s_knn.py computation on DreaMS embeddings.
# Needs dreams_embed complete (DONED_0_2539608.json; d_knn.py asserts this). Rerun is idempotent.
E=/media/knight2/claude-data/knight1/dreams_20261206/emb; O=/media/knight2/claude-data/knight1/joint_matrix_20261206/d_r3
for i in $(seq 1 180); do [ -f $E/DONED_0_2539608.json ] && break; sleep 60; done
[ -f $O/scores_long_d.json ] && { echo "d_knn output exists"; exit 0; }
cd /media/knight2/claude-data/knight1/dreams_20261206 && OMP_NUM_THREADS=16 POLARS_MAX_THREADS=16 /media/knight2/claude-data/knight1/gpu_queue_20261206/cap95.sh python3 -u d_knn.py $O $E
