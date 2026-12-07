# U2: v2 head + v2 embeddings on r3 + FRESHDEV T9 panels (same scorer as U; ~15 min); needs v2_embed rc 0
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; W=/media/knight2/claude-data/knight1/joint_matrix_20261206
[ "$(cat $Q/done/v2_embed.rc 2>/dev/null)" = 0 ] || { echo "v2_embed not done"; exit 3; }
[ -f $W/u2_scores/scores_long_u2.json ] && { echo "u2 exists"; exit 0; }
E=$(python3 -c "import json;print('%02d'%json.load(open('/media/knight2/claude-data/knight1/casmi26_ultrams/runs/ft_v2/selected.json'))['epoch'])")
cd $W && UMS_POOL_SRC=/media/knight2/claude-data/knight1/casmi26_ultrams/src_v2 UMS_POOL_MOD=ums_pool_test_v2 UMS_EMB_DIR=/media/knight2/claude-data/knight1/casmi26_ultrams/emb_v2 UMS_TAG=u2 UMS_MODEL_ID=ultrams_uhead_v2_ep$E UMS_MEM_FRAC=0.6 POLARS_MAX_THREADS=8 python3 -u ums_r3_scores.py $W/u2_scores /media/knight2/claude-data/knight1/casmi26_ultrams/runs/ft_v2/ft_ep$E.pt
