"""K1 parity for the V28b CAS9 overlay (Claude, 01-12; issue #15): overlay scores (CPU fp32, MHA fast path off) vs the training-path scores
(GPU autocast) stored in runs/L350F/cas9_pool_feats_FRESHDEV.npz (X3[:, 3]), on the first N FRESHDEV queries. Gate: median within-query Spearman >= 0.99."""
import json, sys, time
from pathlib import Path
import numpy as np
import polars as pl
import torch
sys.path.insert(0, str(Path(__file__).parent)); import cas9_overlay as C
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
L = Path('/mnt/pmem1/casmi26/runs/L350F'); SRC = Path('/mnt/pmem1/casmi26/src'); TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
z = np.load(L/'cas9_pool_feats_FRESHDEV.npz', allow_pickle=True); g = z['g']; c9 = z['X3'][:, 3]; qs = list(z['qs'])[:N]
P = pl.read_parquet(L/'prefilter'/'topk.parquet').filter(pl.col('src') == 1).with_columns(pl.col('mid').cast(pl.Utf8)).sort('mid', 'rank')
rows = {}
for f in ('groups_eval0.parquet', 'groups_eval1.parquet'):
    for r in pl.read_parquet(SRC/f).to_dicts():
        rows[str(r['mid'])] = [int(x) for x in r['rows']]
need = sorted({i for q in qs for i in rows[q]})
T = pl.read_parquet(TRAIN, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'ionization_mode', 'adduct', 'collision_energy_ev'])[need]
spec = dict(zip(need, T.iter_rows(named=True)))
torch.set_num_threads(16); dev = torch.device('cpu'); model = C.load(sys.argv[2] if len(sys.argv) > 2 else '/home/knight2/casmi26/runs/cas9_30M_ep8/out/cas9.pt', dev)
t0 = time.time(); rhos = []; allm, allr = [], []
from scipy.stats import spearmanr, pearsonr
for q in qs:
    sm = P.filter(pl.col('mid') == q)['smiles'].to_list(); ref = c9[g == q]
    assert len(sm) == len(ref), (q, len(sm), len(ref))
    mine = C.scores(model, [spec[i] for i in rows[q]], sm, dev); ok = np.isfinite(mine)
    rhos.append(float(spearmanr(mine[ok], ref[ok]).statistic)); allm += list(mine[ok]); allr += list(ref[ok])
rep = {'queries': len(qs), 'rows': len(allm), 'median_spearman': float(np.median(rhos)), 'min_spearman': float(np.min(rhos)),
       'pearson_all': float(pearsonr(allm, allr).statistic), 'max_abs_diff': float(np.max(np.abs(np.array(allm) - np.array(allr)))), 'seconds': round(time.time() - t0, 1)}
rep['gate_K1'] = rep['median_spearman'] >= 0.99
print(json.dumps(rep, indent=1)); (Path(__file__).parent/'cas9_k1_parity.json').write_text(json.dumps(rep, indent=1))
