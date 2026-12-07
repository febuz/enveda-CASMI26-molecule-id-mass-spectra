#!/bin/bash
# l_s2_tims (Claude 07-12): l_ddp_adv_s2 fine-tuned on timsTOF test-adduct spectra (tb_finetune.py, single GPU, resumable). Base view:
# bundle -> l_ddp_adv_s2, work -> s2_adv/work, kit_staged -> s2_adv/kit_staged.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; B=$TB/view_l_ddp_adv_s2
[ -f $TB/l_ddp_adv_s2/final_model.pt ] && [ -f $TB/l_ddp_adv_s2/training_result.json ] || { echo "base l_ddp_adv_s2 not finished"; exit 3; }
mkdir -p $B && ln -sfn $TB/l_ddp_adv_s2 $B/bundle && ln -sfn $TB/s2_adv/work $B/work && ln -sfn $TB/s2_adv/kit_staged $B/kit_staged
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_finetune.py $B $TB/l_s2_tims
