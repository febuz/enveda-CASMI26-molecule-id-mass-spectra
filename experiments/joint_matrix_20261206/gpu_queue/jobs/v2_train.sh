# L1: UltraMS v2 partial fine-tune, single GPU, BS 1024 (PREREGISTRATION.md fallback); resumes from runs/ft_v2/state_last.pt
[ -f /media/knight2/claude-data/knight1/casmi26_ultrams/runs/ft_v2/selected.json ] && { echo "v2 already complete"; exit 0; }
N=""; [ "$GPU" = 0 ] && command -v numactl >/dev/null && N="numactl -N 0 -m 0"
mkdir -p /media/knight2/claude-data/knight1/casmi26_ultrams/runs/ft_v2 && cd /media/knight2/claude-data/knight1/casmi26_ultrams/src_v2 && $N python3 -u ums_ft_train.py /media/knight2/claude-data/knight1/casmi26_ultrams/runs/ft_v2
