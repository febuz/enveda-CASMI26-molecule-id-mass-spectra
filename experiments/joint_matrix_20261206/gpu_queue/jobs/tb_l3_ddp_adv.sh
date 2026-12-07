#!/bin/bash
# TB-L family member l3_ddp_adv (Claude 07-12, PREREG_TRACKB.md addendum L3): width 768, 12 layers, 12 heads, embedding 384, lr 2e-4. Two GPUs over NVLink (source nvlink_env.sh + torchrun), resumable per epoch.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; S=/mnt/pmem1/casmi26/src
source $S/nvlink_env.sh
export CUDA_VISIBLE_DEVICES=0,1 TB_L_OVR='{"width":768,"layers":12,"heads":12,"embedding":384,"lr":2e-4}'
cd $TB && CAP95_NICE=0 $Q/cap95.sh python3 -m torch.distributed.run --nproc_per_node=2 --master_port 29655 $TB/tb_train_ddp.py $TB/l3_ddp_adv
