"""V3 offline: replicate smr.apply_bruker_timstof_error_correction on an e5_dump with abs (current) vs signed ppm variants.
Reports the truth's mass-channel MRR and the label-free count of rank-1 changes in z(e5) + w*z(cal)."""
import json, sys
import numpy as np
import polars as pl
O, PC, OUT = sys.argv[1:4]
d = pl.read_parquet(f'{O}/e5_dump.parquet', columns=['molecule_id', 'cand_key', 'mass', 'mass_error_ppm', '_e5'])
mids, starts = [], []
prev = None
for i, m in enumerate(d['molecule_id'].to_list()):
    if m != prev: mids.append(m); starts.append(i); prev = m
assert len(mids) == d['molecule_id'].n_unique(), 'e5_dump not contiguous per molecule'
starts.append(d.height); gs = np.diff(starts)
mass = d['mass'].to_numpy().astype(np.float64); ab = d['mass_error_ppm'].to_numpy().astype(np.float64); e5 = d['_e5'].to_numpy().astype(np.float64)
keys = d['cand_key'].to_list()
signed = np.full(d.height, np.nan)
for s, n in zip(starts[:-1], gs):
    m, e = mass[s:s+n], ab[s:s+n] * 1e-6
    ok = np.isfinite(m) & np.isfinite(e) & (e < 50e-6)
    if not ok.any(): continue
    j = int(np.argmax(np.where(ok, e, -1))); best = None
    for M in (m[j] / (1 + e[j]), m[j] / (1 - e[j])):
        r = float(np.median(np.abs(np.abs(m[ok] - M) / M - e[ok])))
        if best is None or r < best[0]: best = (r, M)
    signed[s:s+n] = (m - best[1]) / best[1] * 1e6
signed = np.nan_to_num(signed, nan=0.0)
def cal(ppm, bias, sigma, shrink, lo, hi, topn=15, wmax=0.5):
    out = np.zeros(len(ppm))
    for s, n in zip(starts[:-1], gs):
        sl, b = ppm[s:s+n], e5[s:s+n]; eb = bias
        if shrink:
            w = sl[np.argsort(-b, kind='mergesort')[:min(topn, n)]]; w = w[(w >= lo) & (w <= hi)]
            if len(w) >= 3:
                we = min(len(w) / 15.0, wmax); eb = (1 - we) * bias + we * float(np.median(w))
        c = sl - eb; es = np.where(c >= 0, sigma * 1.15, sigma * 0.95)
        out[s:s+n] = np.exp(-0.5 * (c / es) ** 2)
    return out
def zg(x):
    o = np.zeros(len(x))
    for s, n in zip(starts[:-1], gs):
        v = x[s:s+n]; sd = v.std(); o[s:s+n] = (v - v.mean()) / sd if sd > 1e-12 else 0.0
    return o
tk = dict(zip(*pl.read_parquet(PC).select('molecule_id', 'tkey').to_dict(as_series=False).values()))
def truth_ranks(score):
    r = []
    for mid, s, n in zip(mids, starts[:-1], gs):
        idx = [s + i for i in range(n) if keys[s + i] == tk.get(mid)]
        if not idx: r.append(None); continue
        best = max(score[i] for i in idx)
        r.append(1 + int(np.sum(score[s:s+n] > best)))
    return r
def mrr(r): return round(sum(1 / x for x in r if x and x <= 25) / len(r), 4)
V = {'A_current_abs': cal(ab, 1.2, 2.4, True, -6, 8),
     'B_signed_m2.0_s1.1_shrink': cal(signed, -2.0, 1.1, True, -8, 6),
     'C_signed_m2.0_s1.1': cal(signed, -2.0, 1.1, False, 0, 0),
     'D_signed_m2.0_s1.5': cal(signed, -2.0, 1.5, False, 0, 0),
     'E_signed_p1.2_s2.4_shrink(naive)': cal(signed, 1.2, 2.4, True, -6, 8)}
ze5 = zg(e5); res = {'molecules': len(mids)}
top_base = {w: [int(np.argmax(ze5[s:s+n] + w * zg(V['A_current_abs'])[s:s+n])) for s, n in zip(starts[:-1], gs)] for w in (0.07, 0.15)}
for k, v in V.items():
    zc = zg(v + 1e-9 * ze5)
    row = {'mass_only_mrr25': mrr(truth_ranks(v + 1e-6 * ze5)), 'mass_only_top1': sum(1 for x in truth_ranks(v + 1e-6 * ze5) if x == 1)}
    for w in (0.07, 0.15):
        sc = ze5 + w * zg(v); tr = truth_ranks(sc)
        row[f'w{w}_mrr25'] = mrr(tr); row[f'w{w}_top1'] = sum(1 for x in tr if x == 1)
        row[f'w{w}_rank1_changed_vs_A'] = sum(1 for (s, n), t0 in zip(zip(starts[:-1], gs), top_base[w]) if int(np.argmax(sc[s:s+n])) != t0)
    res[k] = row
print(json.dumps(res, indent=1)); open(OUT, 'w').write(json.dumps(res, indent=1))
