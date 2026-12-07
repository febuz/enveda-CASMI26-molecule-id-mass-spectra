# L1: re-embed all rows with the selected v2 epoch (selection on dev_sel only, written by ums_ft_train.py)
E=$(python3 -c "import json;print('%02d'%json.load(open('/media/knight2/claude-data/knight1/casmi26_ultrams/runs/ft_v2/selected.json'))['epoch'])")
echo "selected epoch $E"; cd /media/knight2/claude-data/knight1/casmi26_ultrams/src_v2 && python3 -u ums_ft_embed_all.py /media/knight2/claude-data/knight1/casmi26_ultrams/runs/ft_v2/ft_ep$E.pt /media/knight2/claude-data/knight1/casmi26_ultrams/emb_v2
