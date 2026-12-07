#!/bin/bash
# TB-L family member l_ddp_adv_s2 (Claude 07-12): TB-L, training seed 20261123 (noise band, ensemble member). Two GPUs over NVLink (source nvlink_env.sh + torchrun), resumable per epoch.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; S=/mnt/pmem1/casmi26/src
source $S/nvlink_env.sh
export CUDA_VISIBLE_DEVICES=0,1 TB_L_SEED=20261123
cd $TB && CAP95_NICE=0 $Q/cap95.sh python3 -m torch.distributed.run --nproc_per_node=2 --master_port 29653 $TB/tb_train_ddp.py $TB/l_ddp_adv_s2
