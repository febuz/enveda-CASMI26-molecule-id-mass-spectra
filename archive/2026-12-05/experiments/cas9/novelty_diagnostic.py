"""Novelty diagnostic (Claude 30-11; AUDIT, open hypothesis from #2/#1c): is the BLIND-vs-NP gap explained by structural novelty?
For every pool query (BLIND 2,000 / FRESHDEV 297 / NP-DEV 324): the maximum Tanimoto (Morgan r2 4096, includeChirality False) of
the truth to the training identities (all train.parquet identities minus the 3,110 exclusions and the fpval cohort, i.e. what
FPNet v7 and CAS9 trained on). Then the #1d blend gain (z(RAW)+z(CAS9) - RAW, per query RR@25) is stratified by similarity band.
Reading: if BLIND queries in the NP-like similarity band gain about as little as the NP sets, novelty explains the gap; if they
still gain much more, the gap lies in pool construction or library specifics. Descriptive, no gate."""
import hashlib, json, sys
from multiprocessing import Pool
import numpy as np, polars as pl, torch
L = '/mnt/pmem1/casmi26/runs/L350F'; SRC = '/mnt/pmem1/casmi26/src'; TRAIN = '/home/knight2/casmi26/data/train.parquet'
EXCL = set(json.load(open('/home/knight2/casmi26/runs/fpnet_v7/out/fpnet_excluded_identities.json')))
fpval = lambda k: int.from_bytes(hashlib.sha256((k + 'fpval').encode()).digest()[:8], 'big') % 100 < 3
def fps(smis):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*'); g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False); out = np.zeros((len(smis), 512), np.uint8)
    for i, s in enumerate(smis):
        m = Chem.MolFromSmiles(s) if s else None
        if m is not None:
            b = np.zeros(4096, np.uint8); b[list(g.GetFingerprint(m).GetOnBits())] = 1; out[i] = np.packbits(b)
    return out
def packed_fps(smis):
    with Pool(48) as p:
        return np.concatenate(p.map(fps, [smis[i:i + 4000] for i in range(0, len(smis), 4000)]))
t = pl.read_parquet(TRAIN, columns=['inchikey14', 'normalized_smiles']).unique('inchikey14')
tr = t.filter(~pl.col('inchikey14').is_in(list(EXCL)) & ~pl.col('inchikey14').map_elements(fpval, return_dtype=pl.Boolean))
Ftr = torch.from_numpy(packed_fps(tr['normalized_smiles'].to_list())).cuda()
sh = torch.arange(7, -1, -1, device='cuda', dtype=torch.uint8)
unpack = lambda x: ((x[..., None] >> sh) & 1).reshape(x.shape[0], -1).half()
Btr = unpack(Ftr); ntr = Btr.sum(1).float()
smi_of = dict(zip(t['inchikey14'].to_list(), t['normalized_smiles'].to_list()))
res = {}
for name, gfiles in (('BLIND', ['groups_blind.parquet']), ('FRESHDEV', ['groups_eval0.parquet', 'groups_eval1.parquet']), ('NP-DEV', ['groups_npdev.parquet'])):
    d = np.load(f'{L}/cas9_pool_feats_{name}.npz', allow_pickle=True); qs = d['qs']; g = d['g']; y = d['y']
    key = {}
    for f in gfiles:
        for r in pl.read_parquet(f'{SRC}/{f}').select('mid', 'key').to_dicts():
            key[str(r['mid'])] = r['key']
    Q = torch.from_numpy(packed_fps([smi_of.get(key[str(q)], '') for q in qs])).cuda(); Bq = unpack(Q); nq_ = Bq.sum(1).float(); mx = torch.zeros(len(qs), device='cuda')
    for s in range(0, Btr.shape[0], 65536):
        inter = (Bq @ Btr[s:s + 65536].T).float(); tan = inter / (nq_[:, None] + ntr[None, s:s + 65536] - inter + 1e-6); mx = torch.maximum(mx, tan.max(1).values)
    mx = mx.cpu().numpy()
    def rr(s):
        out = np.zeros(len(qs))
        for k, q in enumerate(qs):
            i = np.flatnonzero(g == q)
            if y[i].sum() == 0: continue
            o = i[np.argsort(-s[i], kind='stable')]; r_ = int(np.flatnonzero(y[o] == 1)[0]) + 1; out[k] = 1 / r_ if r_ <= 25 else 0.
        return out
    raw = d['raw']; blend = d['X3'][:, 1] + d['X3'][:, 4]; c9 = d['X3'][:, 3]
    Rr, Rb, Rc = rr(raw), rr(blend), rr(c9); nq = int(d['nq'])
    bands = [(0, .4), (.4, .6), (.6, .8), (.8, 1.01)]
    res[name] = {'n_scored': int(len(qs)), 'maxtan_quartiles': [round(float(x), 3) for x in np.quantile(mx, [.25, .5, .75])],
                 'bands': {f'{a}-{b}': {'n': int(((mx >= a) & (mx < b)).sum()), 'raw': round(float(Rr[(mx >= a) & (mx < b)].mean()), 4) if ((mx >= a) & (mx < b)).any() else None,
                                        'blend_minus_raw': round(float((Rb - Rr)[(mx >= a) & (mx < b)].mean()), 4) if ((mx >= a) & (mx < b)).any() else None,
                                        'cas9_solo_minus_raw': round(float((Rc - Rr)[(mx >= a) & (mx < b)].mean()), 4) if ((mx >= a) & (mx < b)).any() else None} for a, b in bands}}
    print(json.dumps({name: res[name]}), flush=True)
json.dump(res, open(f'{L}/novelty_diagnostic.json', 'w'), indent=1)
