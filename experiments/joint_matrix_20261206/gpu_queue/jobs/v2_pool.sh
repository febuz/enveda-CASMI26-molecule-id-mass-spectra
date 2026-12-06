# L1: pool test with v2 embeddings + v2 head (pre-registered gates); needs v2_embed rc 0
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
until [ -f $Q/done/v2_embed.rc ]; do sleep 60; done; [ "$(cat $Q/done/v2_embed.rc)" = 0 ] || { echo "v2_embed failed"; exit 3; }
E=$(python3 -c "import json;print('%02d'%json.load(open('/media/knight2/claude-data/knight1/casmi26_ultrams/runs/ft_v2/selected.json'))['epoch'])")
[ -f /media/knight2/claude-data/knight1/casmi26_ultrams/runs/pool_v2/ums_pool_test.json ] && { echo 'pool_v2 exists'; exit 0; }
cd /media/knight2/claude-data/knight1/casmi26_ultrams/src_v2 && UMS_EMB_DIR=/media/knight2/claude-data/knight1/casmi26_ultrams/emb_v2 python3 -u ums_pool_test_v2.py /media/knight2/claude-data/knight1/casmi26_ultrams/runs/pool_v2 /media/knight2/claude-data/knight1/casmi26_ultrams/runs/ft_v2/ft_ep$E.pt
