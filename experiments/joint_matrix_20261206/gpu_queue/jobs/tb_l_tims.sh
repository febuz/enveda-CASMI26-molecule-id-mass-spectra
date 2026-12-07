#!/bin/bash
# TB-L-tims (Claude 07-12): TB-L fine-tuned on timsTOF test-adduct spectra (tb_finetune.py, single GPU). The base dir is a
# symlink view: bundle -> l_ddp_adv, work -> s2_adv/work, kit_staged -> s2_adv/kit_staged (resume-patched, adv features).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; B=$TB/l_base_view
mkdir -p $B && ln -sfn $TB/l_ddp_adv $B/bundle && ln -sfn $TB/s2_adv/work $B/work && ln -sfn $TB/s2_adv/kit_staged $B/kit_staged
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_finetune.py $B $TB/l_tims
