#!/bin/bash
# Source before any 2-GPU run on this host (GPU0 = RTX A6000 46GB, GPU1 = RTX A5000 24GB, joined by an NV4 NVLink bridge, ~40-52 GB/s measured under load).
# Claude 29-11. Usage:  source nvlink_env.sh && torchrun --nproc_per_node=2 train.py
export CUDA_DEVICE_ORDER=PCI_BUS_ID            # index 0 = A6000, 1 = A5000 (same as nvidia-smi)
export NCCL_P2P_DISABLE=0
export NCCL_P2P_LEVEL=NVL                      # use peer-to-peer only over NVLink, never fall back silently to PCIe/SYS
export NCCL_IB_DISABLE=1                       # no InfiniBand on this host
export NCCL_SOCKET_IFNAME=lo                   # single node: rendezvous on loopback
export TORCH_NCCL_ASYNC_ERROR_HANDLING=1       # fail fast instead of hanging on a dead rank
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-8}   # per rank; keep total CPU use < 98% of the 96 threads
# NUMA: A6000 sits on socket 0 (cpus 0-23,48-71), A5000 on socket 1 (cpus 24-47,72-95). Pin each rank to its GPU's socket:
export NUMA_CPUS_RANK0="0-23,48-71"; export NUMA_CPUS_RANK1="24-47,72-95"
