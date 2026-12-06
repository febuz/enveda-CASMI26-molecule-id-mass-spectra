"""End-to-end parity: the Kaggle channel path (ums_channel.py: UltraMS CPU fp32 from raw peaks -> U-head) reproduces the pool-test
U scores (row-aligned TF32/fp16 table -> U-head) on FRESHDEV queries. Engineering check; uses no labels.
Usage (node2): python test_channel_parity.py POOL_DIR HEAD_DATASET_DIR ULTRAMS_DIR(model.pt + wheel) BPI_PY [N_QUERIES]"""
import json, sys, tempfile
from pathlib import Path
import numpy as np, pyarrow as pa, pyarrow.parquet as pq, polars as pl

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / 'src')]
import ums_channel as C

POOL, HEAD, UMS, BPI_PY = map(Path, sys.argv[1:5]); NQ = int(sys.argv[5]) if len(sys.argv) > 5 else 40
TRAIN = '/home/knight2/casmi26/data/train.parquet'; SRCD = Path('/mnt/pmem1/casmi26/src')
F = np.load(POOL / 'ums_pool_feats_FRESHDEV.npz'); g, u, sm = F['g'], F['u'], F['smiles']
groups = {}
for f in ('groups_eval0.parquet', 'groups_eval1.parquet'):
    for r in pl.read_parquet(SRCD / f).to_dicts():
        groups[str(r['mid'])] = [int(x) for x in r['rows']]
qs = [q for q in np.unique(g) if q in groups][:NQ]
rows = sorted({r for q in qs for r in groups[q]}); mid_of = {r: q for q in qs for r in groups[q]}
names = pq.read_schema(TRAIN).names
cols = ['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'ionization_mode', 'adduct'] + (['collision_energy_ev'] if 'collision_energy_ev' in names else [])
t = pq.read_table(TRAIN, columns=cols).take(pa.array(rows))
t = t.append_column('molecule_id', pa.array([mid_of[r] for r in rows]))
tmp = Path(tempfile.mkdtemp(prefix='claude_ums_parity_')); pq.write_table(t, tmp / 'test.parquet')

import torch
cfg = json.loads((HEAD / 'head_config.json').read_text())
from ums_head_model import make_uhead


class ResBlock(torch.nn.Module):
    def __init__(self, d, dropout=0.15):
        super().__init__()
        self.net = torch.nn.Sequential(torch.nn.LayerNorm(d), torch.nn.Linear(d, d), torch.nn.GELU(), torch.nn.Dropout(dropout), torch.nn.Linear(d, d), torch.nn.Dropout(dropout))

    def forward(self, x):
        return x + self.net(x)


head = make_uhead(cfg['meta_dim'], cfg['mol_dim'], cfg['nbits_fp'], ResBlock); head.load_state_dict(torch.load(HEAD / 'uhead.pt', map_location='cpu', weights_only=True)); head.eval()
import importlib.util
spec = importlib.util.spec_from_file_location('build_pc_index', BPI_PY); BPI = importlib.util.module_from_spec(spec); spec.loader.exec_module(BPI)
ums = C.load_ultrams(UMS); col = ums.batch_converter(); torch.set_num_threads(16)
mids, spectra, META, npk, ok = C.read_test(tmp / 'test.parquet', cfg['adducts'])
Z = np.zeros((len(spectra), 512), np.float32); idx = np.flatnonzero(ok)
with torch.inference_mode():
    for s in range(0, len(idx), 32):
        ii = idx[s:s + 32]; b = col([{'mz': spectra[i][0], 'intensity': spectra[i][1], 'precursor_mz': float(spectra[i][2])} for i in ii])
        Z[ii] = head.encode_uspec(ums(b['peaks'], b['attention_mask'], b['precursor_mz']), torch.from_numpy(META[ii])).numpy()
by = {}
for j, m in enumerate(mids):
    if ok[j]:
        by.setdefault(m, []).append(j)
sel = np.isin(g, qs); smis = sorted(set(sm[sel].tolist()))
_, _, r2, r3, mc, de, fok = BPI.feats(smis)
X = np.c_[np.unpackbits(r2, axis=1)[:, :4096], np.unpackbits(r3, axis=1)[:, :2048], np.unpackbits(mc, axis=1)[:, :167], de.astype(np.float32)].astype(np.float32)
with torch.inference_mode():
    EM = head.encode_mol(torch.from_numpy(X)).numpy()
emb = dict(zip(smis, EM))
diff, rank_agree = [], []
for q in qs:
    i = np.flatnonzero(g == q)
    if q not in by:
        continue
    js = by[q]; w = np.log1p(np.maximum(npk[js], 1.)); w = w / w.sum(); zq = w @ Z[js]
    mine = np.array([float(zq @ emb[s]) for s in sm[i]]); ref = u[i]
    diff.append(np.abs(mine - ref).max()); rank_agree.append(float(np.mean(np.argsort(-mine, kind='stable')[:25] == np.argsort(-ref, kind='stable')[:25])))
out = {'queries': len(diff), 'max_abs_score_diff': float(np.max(diff)), 'mean_top25_position_agreement': float(np.mean(rank_agree)),
       'pass': bool(np.max(diff) < 2e-3)}
print(json.dumps(out)); sys.exit(0 if out['pass'] else 1)
