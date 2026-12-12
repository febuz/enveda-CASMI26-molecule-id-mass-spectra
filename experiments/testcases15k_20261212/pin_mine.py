#!/usr/bin/env python3
"""Keep six whole cores per memory node free for the GPU training job that shares node2. (Claude 0440f7, 12-12-2026)

That job runs one busy main thread per GPU, pinned to a node (0-23,48-71 and 24-47,72-95). When my processes fill every core, it has
to share a core with them and its epochs get longer. This script limits only processes of this experiment: sessions led by
run_nb_cases.py, the queues, and the scoring and training scripts of testcases15k. Run it again after new runs were started."""
import os
import subprocess

ALLOWED = set(range(6, 24)) | set(range(54, 72)) | set(range(30, 48)) | set(range(78, 96))
MINE = ('run_nb_cases.py', 'queue_shards.sh', 'queue_batch2.sh', 'z4_queue.sh', 'z4_features.py', 'z4_train.py', 'l2_oof', 'run_jev_cases.py', 'queue_node1.sh', 'z4_queue_set.sh', 'leak_scan.py')


def info(p):
    try:
        with open(f'/proc/{p}/cmdline') as f:
            cmd = f.read().replace('\0', ' ')
        with open(f'/proc/{p}/stat') as f:
            sid = int(f.read().rsplit(')', 1)[1].split()[3])
        return cmd, sid, os.stat(f'/proc/{p}').st_uid
    except (OSError, ValueError):
        return '', -1, -1


def gpu_pids():
    """Processes that hold a GPU: the training this script protects. Every run of this experiment is CPU only, so none of them is in here."""
    r = subprocess.run(['nvidia-smi', '--query-compute-apps=pid', '--format=csv,noheader'], capture_output=True, text=True, check=True)
    return {int(x) for x in r.stdout.split() if x.isdigit()}


P = {int(p): info(p) for p in os.listdir('/proc') if p.isdigit()}
G = gpu_pids()
me = os.getuid()
heads = {sid for p, (cmd, sid, uid) in P.items() if uid == me and any(m in cmd for m in MINE) and 'pin_mine' not in cmd}
heads -= {P[p][1] for p in P if p in G or 'torchrun' in P[p][0]}      # never a session that holds a GPU


def main():
    n = t = 0
    for p, (cmd, sid, uid) in P.items():
        if uid == me and sid in heads and p not in G:
            try:
                for th in os.listdir(f'/proc/{p}/task'):
                    os.sched_setaffinity(int(th), ALLOWED)
                    t += 1
                n += 1
            except OSError:
                pass
    print(f'{n} processen, {t} draden beperkt tot {len(ALLOWED)} van {os.cpu_count()} processors; sessies {len(heads)}')


if __name__ == '__main__':      # importing this file (free_node0.py) must not change anything
    main()
