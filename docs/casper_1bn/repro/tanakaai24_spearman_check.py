import csv, sys
from pathlib import Path
D = Path(sys.argv[1])
ranks = list(csv.DictReader(open(D/"ranks.csv")))
meth = {r["method"]: r for r in csv.DictReader(open(D/"methods.csv"))}
names = [c for c in ranks[0] if c != "molecule_id"]
n = len(ranks)
loc = {m: sum((1.0/int(r[m]) if int(r[m]) > 0 else 0.0) for r in ranks)/n for m in names}

def avg_ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0]*len(v); i = 0
    while i < len(o):
        j = i
        while j+1 < len(o) and v[o[j+1]] == v[o[i]]: j += 1
        for k in range(i, j+1): r[o[k]] = (i+j)/2 + 1
        i = j+1
    return r
def spearman(a, b):
    ra, rb = avg_ranks(a), avg_ranks(b); m = len(a)
    ma, mb = sum(ra)/m, sum(rb)/m
    cov = sum((x-ma)*(y-mb) for x, y in zip(ra, rb))
    return cov/((sum((x-ma)**2 for x in ra)*sum((y-mb)**2 for y in rb))**0.5)

print(f"moleculen={n}  methoden={len(names)}  (ontbrekend in methods.csv: {[m for m in names if m not in meth]})")
ms = [m for m in names if m in meth]
L = [loc[m] for m in ms]; PU = [float(meth[m]["public_mrr"]) for m in ms]; PR = [float(meth[m]["private_mrr"]) for m in ms]
print(f"Spearman lokaal  <-> privé : {spearman(L, PR):+.3f}   (hun claim +0,962)")
print(f"Spearman publiek <-> privé : {spearman(PU, PR):+.3f}   (hun claim -0,572)")
print(f"Spearman lokaal  <-> publiek: {spearman(L, PU):+.3f}")
print("\nmethode   lokaal  publiek  privé  geselecteerd")
for m in sorted(ms, key=lambda m: -loc[m]):
    print(f"{m:8s} {loc[m]:7.3f} {meth[m]['public_mrr']:>7s} {meth[m]['private_mrr']:>7s}   {meth[m]['selected']}")
