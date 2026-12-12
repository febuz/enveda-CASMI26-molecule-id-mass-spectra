#!/usr/bin/env python3
"""Give memory node 0 of node2 back to the GPU training that shares the machine. (Claude 0440f7, 12-12-2026)

Rank 0 of that training lives on node 0. My runs filled node 0, so the kernel demoted part of its pages to the slow memory (node 2) and
every step got slower: 5,649 s per epoch instead of 3,503 s. This script only touches processes of this experiment (see pin_mine.py):
  report   memory of node 0 and the part of my processes in it (changes nothing)
  pin      every run gets the free processors of the node where most of its memory is
  move     per run: processors and memory to node 1, as long as node 1 keeps KEEP GB free; the other runs stay on node 0
New runs must start under: numactl --membind=1,2 (never node 0)."""
import os
import re
import subprocess
import sys

import pin_mine as M

KEEP = 30.0


def node(n):
    t = open(f'/sys/devices/system/node/node{n}/meminfo').read()
    return {k: int(v) / 1048576 for k, v in re.findall(r'Node \d+ (\w+(?:\(\w+\))?):\s+(\d+) kB', t)}


def on_node(p, n):
    """GB of anonymous and private memory of process p on node n, from numa_maps."""
    s = 0
    try:
        for line in open(f'/proc/{p}/numa_maps'):
            if 'file=/dev/shm' in line or 'file=/mnt' in line:
                continue
            m = re.search(rf' N{n}=(\d+)', line)
            if m:
                k = re.search(r'kernelpagesize_kB=(\d+)', line)
                s += int(m.group(1)) * int(k.group(1) if k else 4)
    except OSError:
        pass
    return s / 1048576


mine = sorted(p for p, (cmd, sid, uid) in M.P.items() if uid == M.me and sid in M.heads and p not in M.G)
size = {p: on_node(p, 0) for p in mine}
a = node(0)
print('knoop 0: vrij %.1f  anon %.1f  bestand %.1f  shmem %.1f GB | knoop 1 vrij %.1f GB | mijn processen %d met %.1f GB op knoop 0' % (a['MemFree'], a['AnonPages'], a['FilePages'], a['Shmem'], node(1)['MemFree'], len(mine), sum(size.values())))
NODE_CPUS = {0: set(range(6, 24)) | set(range(54, 72)), 1: set(range(30, 48)) | set(range(78, 96))}
if sys.argv[1:] == ['pin']:
    ses, count = {}, {0: 0, 1: 0}
    for p in mine:
        ses.setdefault(M.P[p][1], []).append(p)
    for g, v in ses.items():
        n = int(sum(on_node(p, 1) for p in v) >= sum(size[p] for p in v))
        count[n] += 1
        for p in v:
            try:
                for th in os.listdir(f'/proc/{p}/task'):
                    os.sched_setaffinity(int(th), NODE_CPUS[n])
            except OSError:
                pass
    print('runs per knoop:', count)
if sys.argv[1:] == ['move']:
    ses = {}
    for p in mine:
        ses.setdefault(M.P[p][1], []).append(p)
    load = {g: (sum(size[p] for p in v), sum(on_node(p, 1) for p in v)) for g, v in ses.items()}
    room = node(1)['MemFree'] - KEEP
    for g in sorted(ses, key=lambda g: -(load[g][1] - load[g][0] * 0.2)):      # sessions that already live on node 1 first
        to1 = load[g][0] <= room
        cpus = NODE_CPUS[int(to1)]
        for p in ses[g]:
            try:
                for th in os.listdir(f'/proc/{p}/task'):
                    os.sched_setaffinity(int(th), cpus)
            except OSError:
                pass
        if to1 and load[g][0] > 0.05:
            room -= load[g][0]
            for p in ses[g]:
                if size[p] > 0.02:
                    subprocess.run(['migratepages', str(p), '0', '1'], check=False)
        print('sessie %d: %.1f GB op knoop 0, %.1f GB op knoop 1 -> %s' % (g, *load[g], 'knoop 1' if to1 else 'blijft op knoop 0'))
    a = node(0)
    print('na verplaatsen: knoop 0 vrij %.1f GB, knoop 1 vrij %.1f GB, van mij nog %.1f GB op knoop 0' % (a['MemFree'], node(1)['MemFree'], sum(on_node(p, 0) for p in mine)))
