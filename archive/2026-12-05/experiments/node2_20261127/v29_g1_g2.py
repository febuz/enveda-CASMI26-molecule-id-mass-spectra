"""V29 gates G1 (asset) and G2 (feature shift) - Claude 30-11, docs/V29_BESLISPROBE_ONTWERP_2026-11-30.md section 5.
G1: hashes, config identity (arch/adducts/meta_dim/nbits/npeak/morgan), excluded identities byte-equal to v7.
G2: on FRESHDEV and BLIND queries, the production fp feature (ensemble probability-Tanimoto, as panel fp_mlp after the
tf/mlp mean) over the L350-F pool candidates: mean, std, truth value, p_ens sum, and the within-query Spearman correlation
between v7 and LW-v2. Flag: |mean shift| > 2 * std(v7) or median Spearman < 0.5."""
import argparse, hashlib, json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, polars as pl
sys.path.insert(0, '/mnt/pmem1/casmi26/src')
import q350_test as Q
V7 = Path('/home/knight2/casmi26/runs/fpnet_v7/out'); LW = Path('/home/knight2/casmi26/runs/fpnet_v7_lwft2/out'); L = Path('/mnt/pmem1/casmi26/runs/L350F'); SRC = Path('/mnt/pmem1/casmi26/src')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
c7, cl = json.loads((V7/'fpnet_config.json').read_text()), json.loads((LW/'fpnet_config.json').read_text())
g1 = {'hashes': {f: {'v7': sha(V7/f), 'lw2': sha(LW/f)} for f in ('fpnet_tf.pt', 'fpnet_mlp.pt', 'fpnet_config.json', 'fpnet_excluded_identities.json')},
      'config_equal': {k: c7.get(k) == cl.get(k) for k in ('arch', 'adducts', 'meta_dim', 'nbits', 'npeak', 'morgan', 'frag_bins', 'loss_bins', 'peaks')},
      'config_extra_keys_lw2': sorted(set(cl) - set(c7)), 'lwft': cl.get('lwft')}
g1['excluded_identical'] = g1['hashes']['fpnet_excluded_identities.json']['v7'] == g1['hashes']['fpnet_excluded_identities.json']['lw2']
g1['pass'] = bool(all(g1['config_equal'].values()) and g1['excluded_identical'])
print(json.dumps({'G1': g1}), flush=True)
def spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b)); return float(np.corrcoef(ra, rb)[0, 1]) if len(a) > 2 else np.nan
g2 = {}
for name, gfiles, pdir in (('FRESHDEV', ['groups_eval0.parquet', 'groups_eval1.parquet'], 'prefilter'), ('BLIND', ['groups_blind.parquet'], 'prefilter_blind')):
    P = pl.read_parquet(L/pdir/'topk.parquet').filter(pl.col('src') == 1).with_columns(pl.col('mid').cast(pl.Utf8))
    smis = sorted(set(P['smiles'].to_list()))
    with Pool(48, initializer=Q._winit) as pool:
        bits = dict(zip(smis, [x for part in pool.map(Q.onbits, [smis[i:i + 2000] for i in range(0, len(smis), 2000)]) for x in part]))
    pr = {}
    for mk, md in (('v7', V7), ('lw2', LW)):
        qa = argparse.Namespace(v6=md, train=Path('/home/knight2/casmi26/data/train.parquet'), fpnet_src=SRC, groups=[SRC/g for g in gfiles])
        pr[mk] = {mid: p for mid, (_, _, p) in Q.query_fps(qa).items()}
    P = P.filter(pl.col('mid').is_in(list(pr['v7']))).sort('mid', 'rank'); vals = {'v7': [], 'lw2': []}; tru = {'v7': [], 'lw2': []}; rho = []; psum = {'v7': [], 'lw2': []}
    for mid, grp in P.group_by('mid', maintain_order=True):
        mid = mid[0]; sm = grp['smiles'].to_list(); y = grp['is_truth'].to_numpy(); sc = {}
        for mk in ('v7', 'lw2'):
            p = pr[mk][mid]; psum[mk].append(float(p.sum())); s = np.array([(lambda b: (p[b].sum()/(p.sum()+len(b)-p[b].sum()+1e-6)) if len(b) else 0.)(np.asarray(bits[x], np.int64)) for x in sm])
            sc[mk] = s; vals[mk].append(s)
            if y.any(): tru[mk].append(float(s[y.astype(bool)][0]))
        rho.append(spearman(sc['v7'], sc['lw2']))
    st = {mk: {'mean': float(np.concatenate(vals[mk]).mean()), 'std': float(np.concatenate(vals[mk]).std()), 'truth_mean': float(np.mean(tru[mk])), 'psum_mean': float(np.mean(psum[mk]))} for mk in vals}
    shift = abs(st['lw2']['mean'] - st['v7']['mean']) / (st['v7']['std'] + 1e-9)
    g2[name] = {'stats': st, 'mean_shift_in_v7_std': round(shift, 3), 'median_spearman_v7_lw2': float(np.nanmedian(rho)), 'large_shift': bool(shift > 2 or np.nanmedian(rho) < .5)}
    print(json.dumps({'G2': {name: g2[name]}}), flush=True)
out = {'G1': g1, 'G2': g2}; Path('/home/knight2/casmi26/runs/fpnet_v7_lwft2/v29_g1_g2.json').write_text(json.dumps(out, indent=1))
