"""V3 check: recover the signed ppm error per candidate from |ppm| + candidate mass (shared query mass per molecule),
then compare the truth's signed error on the visible test (real timsTOF train spectra) with the +1.2 ppm prior."""
import json, sys
import numpy as np
import polars as pl
O, PC, OUT = sys.argv[1:4]
d = pl.read_parquet(f'{O}/e5_dump.parquet', columns=['molecule_id', 'cand_key', 'mass', 'mass_error_ppm'])
def recover(m, e):
    m = np.asarray(m, np.float64); e = np.asarray(e, np.float64) * 1e-6
    ok = np.isfinite(m) & np.isfinite(e) & (e < 50e-6)
    if ok.sum() == 0:
        return None, np.full(len(m), np.nan), None
    j = int(np.argmax(np.where(ok, e, -1)))
    best = None
    for M in (m[j] / (1 + e[j]), m[j] / (1 - e[j])):
        res = np.abs(np.abs(m[ok] - M) / M - e[ok]) * 1e6
        sc = float(np.median(res))
        if best is None or sc < best[0]:
            best = (sc, M)
    sc, M = best
    return M, (m - M) / M * 1e6, sc
rows, sp = [], []
for (mid,), g in d.group_by(['molecule_id'], maintain_order=True):
    M, s, sc = recover(g['mass'].to_list(), g['mass_error_ppm'].to_list())
    rows.append(dict(molecule_id=mid, M=M, resid_ppm=sc, n=g.height, n_neg=int(np.nansum(s < 0)) if M else 0))
    sp.append(g.select('molecule_id', 'cand_key').with_columns(pl.Series('signed_ppm', s)))
R = pl.DataFrame(rows); S = pl.concat(sp)
j = pl.read_parquet(PC).select('molecule_id', 'tkey').join(S, left_on=['molecule_id', 'tkey'], right_on=['molecule_id', 'cand_key'], how='left')
t = j['signed_ppm'].drop_nulls().to_numpy()
res = dict(molecules=R.height, recovered=int(R['M'].is_not_null().sum()),
           resid_ppm_q50_q99=[round(float(x), 4) for x in np.nanquantile(R['resid_ppm'].to_numpy().astype(float), [.5, .99])],
           frac_cands_negative=round(float(R['n_neg'].sum() / R['n'].sum()), 3),
           truth_n=int(len(t)), truth_signed_ppm_q10_q50_q90=[round(float(x), 2) for x in np.quantile(t, [.1, .5, .9])],
           truth_frac_negative=round(float((t < 0).mean()), 3), truth_mean=round(float(t.mean()), 2))
print(json.dumps(res)); open(OUT, 'w').write(json.dumps(res, indent=1))
