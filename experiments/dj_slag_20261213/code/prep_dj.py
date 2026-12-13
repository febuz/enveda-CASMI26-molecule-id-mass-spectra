#!/usr/bin/env python3
"""V inputs for the dj_slag benchmark in an own /dev/shm folder; the shared receipts stay untouched.
   prep_v39dj.py mask | shards | tree SHARD DST"""
import sys, argparse
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, '/media/knight2/claude-data/knight1/testcases15k_20261212')
import prepare_testcases as P
ASSET = Path('/mnt/pmem1/casmi26/sim_1907/_extra/casmi26-stage10d-20261212')
PKG = H / 'pkg'
P.SHM = Path('/dev/shm/testcases15k_djslag')
P.select_set('V')
P.BASE = H
_orig = P.source_roots
def roots():
    r, m = _orig(); r['casmi26-stage10d-20261212'] = ('datasets', ASSET); r['casmi26-dj-slag'] = ('datasets', PKG); return r, m
P.source_roots = roots
cmd = sys.argv[1]
if cmd == 'mask':
    P.SHM.mkdir(parents=True, exist_ok=True); P.cmd_mask(None)
elif cmd == 'shards':
    P.cmd_shards(argparse.Namespace(first=91, n=13, outdir=str(P.SHM / 'shards')))
elif cmd == 'tree':
    P.cmd_tree(argparse.Namespace(shard=int(sys.argv[2]), dst=sys.argv[3], zoo_slug=None, zoo_dir=None, shards_dir=str(P.SHM / 'shards')))
