"""Mean GPU use over 40 s: a proxy for the speed of the other training (no contact with its processes)."""
import subprocess, time, sys
P = subprocess.Popen(['nvidia-smi', 'dmon', '-s', 'pu', '-d', '1', '-c', '40'], stdout=subprocess.PIPE, text=True)
a = {0: [], 1: []}
for l in P.stdout:
    f = l.split()
    if f and f[0] in '01' and l[0] != '#': a[int(f[0])].append((float(f[1]), float(f[4]), float(f[5])))
for g, v in a.items():
    n = len(v); print(f'GPU{g}: vermogen {sum(x[0] for x in v)/n:.0f} W, sm {sum(x[1] for x in v)/n:.0f}%, geheugen {sum(x[2] for x in v)/n:.1f}%  (n={n})')
