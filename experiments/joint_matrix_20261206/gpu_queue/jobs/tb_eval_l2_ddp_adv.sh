#!/bin/bash
# Registered read (PREREG_TRACKB.md, L-family addendum) for l2_ddp_adv (Claude 07-12). Since 09:05Z it may run while the refit
# still trains: it reads best_validation_model.pt only; config.json is written at the end of training, so until then the
# config is rebuilt exactly as tb_train_ddp.py builds it (kit config + n_adduct_ids 19 + the L2 overrides).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
[ -f $TB/l2_ddp_adv/best_validation_model.pt ] || { echo "no checkpoint for l2_ddp_adv"; exit 3; }
[ -f $TB/l2_ddp_adv/validation_candidates.npz ] || cp $TB/s2_adv/bundle/validation_candidates.npz $TB/l2_ddp_adv/
C=$TB/l2_ddp_adv/config.json
if [ ! -f $C ]; then C=$TB/eval/cfg_l2_ddp_adv.json; python3 -c "
import json; c=json.load(open(\"$TB/kit_dl/casmi_spectrum_model_v1/config.json\")); c.update(n_adduct_ids=19)
c.update(dict(width=384, layers=6, heads=6, embedding=256, lr=3e-4, epochs=60, steps_per_epoch=500, batch_size=192))
c.update({\"width\":512,\"layers\":8,\"heads\":8,\"embedding\":256}); c.update(work=\"$TB/s2_adv/work\", trackb_variant=\"L_ddp_adv\")
json.dump(c, open(\"$C\", \"w\"), indent=1)" || exit 4; fi
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8   # 07-12 09:05Z: unbounded torch threads (240+) starved the DDP ranks on the same NUMA node
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_eval_strata.py $TB/l2_ddp_adv $TB/s2_adv/work $TB/s2_adv/kit_staged $TB/eval/strata_l2_ddp_adv.json $C
