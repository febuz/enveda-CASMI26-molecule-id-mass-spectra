"""Registered stratified read for the Track B arms (PREREG_TRACKB.md, Claude, 7 December 2026).

For one arm (bundle with best_validation_model.pt + config.json, plus the prepared work dir it was trained on):
* recovers, for every accepted spectrum, its train.parquet row (adduct string, instrument). The kit's spectra.parquet
  keeps neither, and train.parquet has no spectrum id. Alignment: prepare.py keeps rows in file order and only drops
  rows (invalid structure / precursor, fewer than min_peaks valid peaks, exact duplicates), so a two-pointer walk over the
  train rows, matching identity key, float32 metadata vector and float16 processed peaks exactly (the parts of prepare's
  dedup digest), recovers the mapping. Every accepted
  spectrum must be matched, else the script stops;
* strata over the competition spectra of the validation identities:
  * A: the 4 remapped test adducts;
  * B: the other 6 test adducts;
  * T: timsTOF with a test adduct;
  * ALL: every spectrum;
* per stratum, each identity with >= 1 spectrum in the stratum is scored with the kit's formula on its kit candidate set
  (validation_candidates.npz), mean over its stratum spectra; MRR25 with pessimistic ties (kit rule);
* extended read: the same strata on ALL validation identities (kit candidate sets cover only 1,000);
* train gap: the same ALL read on 2,000 seeded train identities with candidate sets built by the kit rule (hard_pools),
  against the extended ALL read.
Usage: python3 tb_eval_strata.py ARM_DIR WORK_DIR KIT_STAGED OUT_JSON [CONFIG_JSON]   (ARM_DIR holds best_validation_model.pt)
"""
import json, os, pickle, sys, time
from pathlib import Path

import numpy as np
import polars as pl
import torch

ARMS = [Path(x) for x in sys.argv[1].split(',')]; ARM = ARMS[0]; WORK, STAGED, OUT = map(Path, sys.argv[2:5])
TRAIN = '/home/knight2/casmi26/data/train.parquet'
CACHE = sorted(Path('/media/knight2/claude-data/knight1/trackb_20261207/cache').glob('structure_cache_*.pkl'))
A = ['[M+CH2O2-H]-', '[M-H2O+H]+', '[M-2H2O+H]+', '[M-H2O-H]-']
B = ['[M+H]+', '[M+NH4]+', '[M+Na]+', '[M+K]+', '[M-H]-', '[M+Cl]-']
t0 = time.time(); log = lambda *a: print(f'{time.time() - t0:7.1f}s', *a, flush=True)
sys.path.insert(0, str(STAGED))
import train as K   # noqa: E402 - the arm's staged kit (its features/model/Data)
from model import SpectrumCandidateModel   # noqa: E402
from features import metadata as kit_metadata, peaks as kit_peaks   # noqa: E402

CFGP = Path(sys.argv[5]) if len(sys.argv) > 5 else (ARM / 'config.json' if (ARM / 'config.json').exists() else ARM / 'config_used.json')
cfg = json.loads(CFGP.read_text())   # optional 5th arg: config for a run whose bundle config is not written yet
cfg['work'] = str(WORK)
data = K.Data(cfg)
spec = pl.read_parquet(WORK / 'spectra.parquet', columns=['key', 'source', 'mol_idx', 'split'])
n = spec.height; meta = np.asarray(data.meta)

# --- alignment of accepted spectra to train rows (cached per work dir in trackb_spectrum_meta.parquet) ------------------
SM = WORK / 'trackb_spectrum_meta.parquet'
if SM.exists():
    sm = pl.read_parquet(SM); assert sm.height == n; row_of = sm['row'].to_numpy(); add = None
    s_add = np.array(sm['adduct'].to_list(), dtype=object); s_tims = (sm['instrument'] == 'timsTOF').fill_null(False).to_numpy()   # null instrument -> not timsTOF; log('ALIGN_REUSE', SM.name)
else:
    assert len(CACHE) == 1, CACHE
    cache = pickle.loads(CACHE[0].read_bytes()); key_of = {s: (v[0] if v is not None else None) for s, v in cache.items()}
    tr = pl.scan_parquet(TRAIN).select('normalized_smiles', 'adduct', 'instrument_type', 'ionization_mode', 'precursor_mz',
                                       'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities').collect()
    smi = tr['normalized_smiles'].cast(pl.String).to_list(); add = tr['adduct'].to_list(); mode = tr['ionization_mode'].to_list()
    prec = tr['precursor_mz'].to_list(); ce = tr['collision_energy_ev'].to_list(); inst = tr['instrument_type'].to_list()
    mzs = tr['ms2_mzs'].to_list(); its = tr['ms2_normalized_intensities'].to_list(); X = data.x
    skeys = spec['key'].to_list(); row_of = np.full(n, -1, np.int64); j = 0
    for i in range(tr.height):   # exact match on key, then metadata, then processed peaks (prepare's dedup digest parts)
        if j >= n:
            break
        if key_of.get(str(smi[i])) != skeys[j]:
            continue
        try:
            mt, _ = kit_metadata(prec[i], add[i] or '', mode[i] or '', ce[i])
            if not np.array_equal(mt.astype('<f4'), meta[j]):
                continue
            pk, _ = kit_peaks(mzs[i], its[i], prec[i], cfg['max_peaks'])
        except (ValueError, TypeError, OverflowError):
            continue
        if np.array_equal(pk.astype('<f2'), np.asarray(X[j])):
            row_of[j] = i; j += 1
    assert j == n and (row_of >= 0).all(), f'alignment failed: matched {j} of {n}'
    log('ALIGNED', n, 'spectra')
    s_add = np.array([add[i] for i in row_of], dtype=object); s_tims = np.array([inst[i] == 'timsTOF' for i in row_of])
    _t = SM.with_name(SM.name + f'.tmp{os.getpid()}')   # atomic: two evals may share one work dir
    pl.DataFrame({'row': row_of, 'adduct': [add[i] for i in row_of], 'instrument': [inst[i] for i in row_of]}).write_parquet(_t); _t.replace(SM)
src = spec['source'].to_numpy(); comp = src == 0
strata = {'A': comp & np.isin(s_add, A), 'B': comp & np.isin(s_add, B), 'T': comp & s_tims & np.isin(s_add, A + B), 'ALL': comp}

# --- model(s) -----------------------------------------------------------------------------------------------------------
# ARM may be a comma-separated list (added 07-12 08:40 UTC): then each identity's candidates are scored by every model,
# z-scored over the candidate set and averaged with equal weights (the public stack's 0.5*z + 0.5*z rule). One arm: plain
# scores (z-scoring is monotone per identity, so the ranking is identical).
dev = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
MODELS = []
for ad in ARMS:
    c_ = json.loads(((ad / 'config.json') if (ad / 'config.json').exists() else (ad / 'config_used.json')).read_text()) if ad != ARM or len(sys.argv) <= 5 else cfg
    m_ = SpectrumCandidateModel(c_).to(dev)
    m_.load_state_dict(torch.load(ad / 'best_validation_model.pt', map_location=dev, weights_only=True)['state_dict']); m_.eval()
    MODELS.append((m_, c_))
model = MODELS[0][0]
cands = {int(k): v for k, v in np.load(ARM / 'validation_candidates.npz').items()}
mol_of = spec['mol_idx'].to_numpy()
by_mol = {}
for r_, m_ in enumerate(mol_of):
    by_mol.setdefault(int(m_), []).append(r_)


@torch.inference_mode()
def mrr(cand_sets, mask):
    rr = []
    for i, ids in cand_sets.items():
        sr = np.array([r_ for r_ in by_mol.get(i, []) if mask[r_]], np.int64)
        if not len(sr):
            continue
        fp = torch.tensor(np.asarray(data.fp[ids]), device=dev, dtype=torch.float32); tot = 0.
        for mdl, mc in MODELS:
            zs, ps = [], []
            for st in range(0, len(sr), cfg['batch_size']):
                z, p = mdl.encode_spectra(*data.batch(sr[st:st + cfg['batch_size']], dev)); zs.append(z); ps.append(p)
            z = torch.cat(zs).mean(0); p = torch.cat(ps).mean(0)
            sc = ((mdl.encode_molecules(fp) @ z) / mc['temperature'] + mc['fp_score_weight'] * (fp @ p) / mc['fp_bits']).cpu().numpy().astype(np.float64)
            tot = tot + (sc if len(MODELS) == 1 else (sc - sc.mean()) / (sc.std() + 1e-9))
        s = tot
        rank = 1 + int(np.sum(s[1:] >= s[0])); rr.append(1 / rank if rank <= 25 else 0.)
    return (float(np.mean(rr)) if rr else None), len(rr)


res = {'arm': ','.join(map(str, ARMS)), 'work': str(WORK), 'checkpoint': 'best_validation_model.pt', 'strata': {}}
for name, mask in strata.items():
    m, k = mrr(cands, mask); res['strata'][name] = {'mrr25': m, 'identities': k, 'spectra': int(mask.sum())}; log(name, m, k)
pools = K.hard_pools(data.mol, np.arange(len(data.mol)), cfg['val_candidates'] - 1)
# Extended read (PREREG amendment 07-12): every validation identity, candidate sets by the kit rule (true + hard pool).
ext = {int(i): np.r_[i, pools[int(i)]] for i in data.val}; res['strata_ext'] = {}
for name, mask in strata.items():
    m, k = mrr(ext, mask); res['strata_ext'][name] = {'mrr25': m, 'identities': k}; log('EXT', name, m, k)
rng = np.random.default_rng(20261207); tr_ids = rng.choice(data.train, 2000, replace=False)
tm, tk = mrr({int(i): np.r_[i, pools[int(i)]] for i in tr_ids}, comp)
v = res['strata_ext']['ALL']['mrr25']   # same candidate rule as the train sample
res['gap'] = {'train_mrr25': tm, 'train_identities': tk, 'val_mrr25': v, 'gap_pct': round(100 * (tm - v) / tm, 2) if tm else None}
log('GAP', res['gap']); OUT.write_text(json.dumps(res, indent=1))
