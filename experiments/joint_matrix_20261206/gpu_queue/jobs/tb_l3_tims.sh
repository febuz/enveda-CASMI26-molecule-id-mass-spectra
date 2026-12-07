#!/bin/bash
# l3_tims (Claude 07-12): l3_ddp_adv fine-tuned on timsTOF test-adduct spectra (tb_finetune.py, single GPU, resumable). Base view:
# bundle -> l3_ddp_adv, work -> s2_adv/work, kit_staged -> s2_adv/kit_staged.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; B=$TB/view_l3_ddp_adv
[ -f $TB/l3_ddp_adv/final_model.pt ] && [ -f $TB/l3_ddp_adv/training_result.json ] || { echo "base l3_ddp_adv not finished"; exit 3; }
mkdir -p $B && ln -sfn $TB/l3_ddp_adv $B/bundle && ln -sfn $TB/s2_adv/work $B/work && ln -sfn $TB/s2_adv/kit_staged $B/kit_staged
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8   # 07-12 09:05Z: unbounded torch threads (240+) starved the DDP ranks on the same NUMA node
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_finetune.py $B $TB/l3_tims
