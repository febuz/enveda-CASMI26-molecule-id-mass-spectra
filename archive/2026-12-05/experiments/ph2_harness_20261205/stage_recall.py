#!/usr/bin/env python3
"""PH2 0.2 stage recall per source (Claude, 05-12 plan; issue #15). Extends the PubChem window filter recall screen (Claude, 04-12; owner: "Fix de pubchem venster filter"; issue #15). Colab CPU.

Panels, all inside the FPNet-v7 exclusion manifest (FPNet v7 never trained on them):
  FRESHDEV (300 keys from v35_base.parquet), NP-DEV (324 keys, t9_np_dev_keys.json), TIMSDEV (manifest identities with
  enveda-np-examples spectra; timsTOF spectra only).
Per query, as in the V33a/V39m driver:
  - mass: median production neutral_mass over the query's spectra;
  - window: own PubChem layer, +-10 ppm (tol = max(0.003 Da, 10 ppm));
  - FPNet v7 'ens' probabilities, probability-Tanimoto on Morgan-4096 of the raw layer SMILES.
Truth match: standard InChIKey14 of the train normalized_smiles == layer ik14.
Policies (rank of the truth inside the window, 1 = best):
  POP   production V33a: cap 30k by pop, then z(fp) + 0.3*pop
  FP    V39n: cap 150k by pop, then fp only
  CSI   cap 150k, 0.5*fp + 0.5*CSI log-odds (rescaled to fp's mean/std, clipped), as the driver's final-score blend
Report: truth-in-window share, cap losses, recall@K for K in {150, 300, 500, 1000, 2000} per policy and panel.
"""
import os, sys, json, time, glob, hashlib, subprocess, zipfile, re
from pathlib import Path
T0 = time.monotonic()
W = Path('/content/stagerecall'); D = W/'data'; D.mkdir(parents=True, exist_ok=True)


def log(**k):
    k['t'] = round(time.monotonic()-T0, 1); print(json.dumps(k), flush=True)


subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars', 'pyarrow', 'rdkit==2026.3.3', 'kaggle==2.2.5'], check=True)
os.environ['KAGGLE_API_TOKEN'] = (Path.home()/'.kaggle/access_token').read_text().strip()
import numpy as np, polars as pl
from multiprocessing import Pool
from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi(); api.authenticate()
if not (D/'train.parquet').exists():
    api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', 'train.parquet', path=str(D), quiet=True)
    for z in D.glob('*.zip'):
        zipfile.ZipFile(z).extractall(D); z.unlink()
for kind, ref, sub in (('ds', 'develuse/casmi26-fpnet-v7-node2-a5000-20261128', 'fpnet'),
                       ('ds', 'develuse/casmi26-bio-ice-interaction-inputs-20261201', 'proxy'),
                       ('k', 'develuse/casmi26-own-pubchem', 'layer'), ('k', 'develuse/casmi26-np-expansion-full', 'expansion')):
    dst = D/sub; dst.mkdir(exist_ok=True)
    if not any(dst.rglob('*')):
        log(stage='download', ref=ref)
        if kind == 'ds':
            api.dataset_download_files(ref, path=str(dst), unzip=True, quiet=True)
        else:
            api.kernels_output(ref, path=str(dst), force=True, quiet=True)
shards = sorted(D.glob('layer/**/pubchem_own_0*.parquet')); assert shards, 'no layer shards'
if not (D/'coconut_catalog.parquet').exists():
    api.dataset_download_file('develuse/casmi26-ensemble-assets', 'coconut_catalog.parquet', path=str(D), quiet=True)
    for z in D.glob('*.zip'):
        zipfile.ZipFile(z).extractall(D); z.unlink()
COCO = pl.read_parquet(D/'coconut_catalog.parquet', columns=['smiles', 'mass', 'raw_key']).filter(pl.col('mass').is_finite()).sort('mass')
COCOM = COCO['mass'].to_numpy(); COCOK = COCO['raw_key'].to_list()
EXPF = sorted(D.glob('expansion/**/np_expansion_*.parquet'))
EXP = pl.concat([pl.read_parquet(f, columns=['smiles', 'mass']) for f in EXPF]).filter(pl.col('mass').is_finite()).sort('mass') if EXPF else None
EXPM = EXP['mass'].to_numpy() if EXP is not None else None

log(stage='inputs', shards=len(shards), layer_gb=round(sum(p.stat().st_size for p in shards)/1e9, 2), shard_cols=list(pl.read_parquet_schema(shards[0]).keys()))
sys.path.insert(0, str(W))
from rdkit import Chem, RDLogger
from rdkit.Chem import rdFingerprintGenerator
RDLogger.DisableLog('rdApp.*')

# ---- panels
manifest = set(json.loads((W/'fpnet_excluded_identities.json').read_text())); assert len(manifest) == 3110
fd_keys = set(pl.read_parquet(next(D.glob('proxy/**/v35_base.parquet')), columns=['key'])['key'].to_list())
np_keys = {k[:14] for k in json.loads((W/'t9_np_dev_keys.json').read_text())}
meta = pl.read_parquet(D/'train.parquet', columns=['inchikey14', 'normalized_smiles', 'ingest_lib', 'instrument_type', 'adduct', 'ionization_mode',
                                                   'precursor_mz', 'collision_energy_ev']).with_row_index('row_id')
tims_keys = set(meta.filter(pl.col('ingest_lib') == 'enveda-np-examples')['inchikey14'].unique().to_list()) & manifest
panels = {'FRESHDEV': sorted(fd_keys & manifest), 'NPDEV': sorted(np_keys & manifest), 'TIMSDEV': sorted(tims_keys)}
log(stage='panels', **{k: len(v) for k, v in panels.items()}, fd_total=len(fd_keys), np_total=len(np_keys))

# ---- spectra per query (TIMSDEV: timsTOF rows only)
from numeric_contract_lite import neutral_mass
allq = sorted(set().union(*panels.values()))
q = meta.filter(pl.col('inchikey14').is_in(allq))
if isinstance(q.schema['collision_energy_ev'], (pl.List, pl.Array)):
    q = q.with_columns(pl.col('collision_energy_ev').list.mean())
q = q.with_columns(pl.col('ionization_mode').cast(pl.String).str.to_lowercase(), pl.col('collision_energy_ev').cast(pl.Float64, strict=False).alias('ce'))
rows = q['row_id'].to_numpy(); import pyarrow.parquet as pq
peaks = {}; off = 0
for b in pq.ParquetFile(D/'train.parquet').iter_batches(batch_size=65536, columns=['ms2_mzs', 'ms2_normalized_intensities']):
    lo, hi = int(np.searchsorted(rows, off)), int(np.searchsorted(rows, off+len(b)))
    if hi > lo:
        bb = b.take(rows[lo:hi]-off)
        for t, (m_, v_) in enumerate(zip(bb.column(0).to_pylist(), bb.column(1).to_pylist())):
            peaks[int(rows[lo+t])] = (m_, v_)
    off += len(b)
spectra = {}; truth_smi = {}
for r in q.iter_rows(named=True):
    k = r['inchikey14']
    if k in tims_keys and k not in fd_keys and k not in np_keys and 'timstof' not in str(r['instrument_type']).lower():
        continue
    m_, v_ = peaks[r['row_id']]
    spectra.setdefault(k, []).append({'ms2_mzs': m_, 'ms2_normalized_intensities': v_, 'precursor_mz': r['precursor_mz'],
                                      'ionization_mode': r['ionization_mode'], 'adduct': r['adduct'], 'ce': r['ce']})
    truth_smi.setdefault(k, r['normalized_smiles'])
for k in spectra:   # cap at 8 spectra per query (hidden test ~3.75), deterministic
    spectra[k] = spectra[k][:8]
log(stage='spectra', queries=len(spectra), spectra=sum(len(v) for v in spectra.values()))

# ---- FPNet v7 ens probabilities (same code path as casmi_final.fp_probabilities)
import torch
from fpnet_train import MLP, PeakTransformer, SpecCNN, peaks_of, NPEAK
fdir = next(p.parent for p in D.glob('fpnet/**/fpnet_config.json'))
cfg = json.loads((fdir/'fpnet_config.json').read_text()); ad = {x: i for i, x in enumerate(cfg['adducts'])}
models = []
for name, cls in (('mlp', MLP), ('tf', PeakTransformer)):
    m = cls(cfg['meta_dim'], **(cfg.get('arch') or {}).get(name, {})); m.load_state_dict(torch.load(fdir/f'fpnet_{name}.pt', map_location='cpu', weights_only=True)); models.append((name, m.eval()))
probs = {}
with torch.inference_mode():
    for k, sp in spectra.items():
        n = len(sp); M = np.zeros((n, NPEAK), np.float32); V = np.zeros_like(M); P = np.zeros(n, np.float32); X = np.zeros((n, cfg['meta_dim']), np.float32); NPk = np.zeros(n, np.float32)
        for i, s in enumerate(sp):
            pm, pv = peaks_of(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']); M[i, :len(pm)] = pm; V[i, :len(pv)] = pv; NPk[i] = float(len(pm))
            ce = s['ce']; ce = float(ce) if ce is not None and np.isfinite(ce) else np.nan
            P[i] = s['precursor_mz']; X[i, :4] = [P[i]/1000., 1. if s['ionization_mode'] == 'positive' else -1., 0. if np.isnan(ce) else ce/100., float(np.isnan(ce))]
            X[i, 4+ad.get(s['adduct'], len(cfg['adducts']))] = 1.
        keep = V.max(1) > 0
        if not keep.any():
            continue
        t = [torch.from_numpy(x[keep]) for x in (M, V, X, P)]
        w = np.log1p(np.maximum(NPk[keep], 1.0)).astype(np.float32); w = w/(w.sum()+1e-12); wt = torch.from_numpy(w)[:, None]
        per = [(torch.sigmoid(m(*t))*wt).sum(0).numpy() for _, m in models]
        probs[k] = (per[0]+per[1])/2.0
log(stage='fpnet', queries=len(probs))

# ---- CSI bit priors (as the driver: 25k unique train-library SMILES, Morgan-4096, alpha 1)
gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
uniq = sorted(set(meta.filter(~pl.col('inchikey14').is_in(list(manifest)))['normalized_smiles'].drop_nulls().unique().to_list()))
rng = np.random.default_rng(42); sel = [uniq[int(i)] for i in rng.choice(len(uniq), size=25000, replace=False)]
cnt = np.zeros(4096); nok = 0
for s in sel:
    mm = Chem.MolFromSmiles(s)
    if mm is not None:
        cnt[list(gen.GetFingerprint(mm).GetOnBits())] += 1; nok += 1
pi = np.clip((cnt+1)/(nok+2), 1e-4, .999); lpi, l1pi = np.log(pi), np.log(1-pi)


def onbits(smis):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*'); g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False); out = []
    for s in smis:
        mm = Chem.MolFromSmiles(s) if s else None
        out.append(np.asarray(list(g.GetFingerprint(mm).GetOnBits()), np.int32) if mm is not None else None)
    return out


def std_key(s):
    mm = Chem.MolFromSmiles(s) if s else None
    return Chem.MolToInchiKey(mm)[:14] if mm is not None else None


SH = {}
def window(mass):
    tol = max(.003, mass*10e-6); parts = []
    for lo in sorted({int((mass-tol)//50*50), int((mass+tol)//50*50)}):
        if lo not in SH:
            f = next((p for p in shards if p.name == f'pubchem_own_{lo:04d}.parquet'), None)
            if f is None:
                continue
            if len(SH) >= 3:
                SH.pop(next(iter(SH)))
            SH[lo] = pl.read_parquet(f, columns=['smiles', 'mono_mass', 'pop', 'ik14']).sort('mono_mass')
        fr = SH[lo]; mm = fr['mono_mass'].to_numpy(); i0, i1 = int(np.searchsorted(mm, mass-tol)), int(np.searchsorted(mm, mass+tol, side='right'))
        parts.append(fr.slice(i0, i1-i0))
    return pl.concat(parts) if parts else None


KS = (150, 300, 500, 1000, 2000)
recs = []
order = sorted(probs, key=lambda k: float(np.median([neutral_mass(s['precursor_mz'], s['adduct']) for s in spectra[k]])))
pool = Pool(8)
for qi, k in enumerate(order):
    masses = [x for x in (neutral_mass(s['precursor_mz'], s['adduct']) for s in spectra[k]) if np.isfinite(x) and x > 0]
    if not masses:
        recs.append({'key': k, 'status': 'no_mass'}); continue
    mass = float(np.median(masses)); w = window(mass); tk = std_key(truth_smi[k])
    if w is None or not w.height:
        recs.append({'key': k, 'status': 'empty_window', 'mass': mass}); continue
    ik = w['ik14'].to_list(); pos = [i for i, x in enumerate(ik) if x == tk]
    rec = {'key': k, 'mass': mass, 'n_win': w.height, 'in_window': bool(pos)}
    tol30 = max(.003, abs(mass)*30e-6)
    i0, i1 = int(np.searchsorted(COCOM, mass-tol30)), int(np.searchsorted(COCOM, mass+tol30, side='right'))
    rec['n_coco_win'] = i1-i0; rec['in_coconut_window'] = tk in set(COCOK[i0:i1])
    if EXP is not None:
        e0, e1 = int(np.searchsorted(EXPM, mass-tol30)), int(np.searchsorted(EXPM, mass+tol30, side='right'))
        rec['n_exp_win'] = e1-e0; rec['in_expansion_window'] = tk in {std_key(x) for x in EXP['smiles'][e0:e1].to_list()} if e1-e0 <= 20000 else None

    if pos:
        popv = w['pop'].fill_null(0.).to_numpy().astype(np.float64)
        pop_rank = np.argsort(np.argsort(-popv, kind='stable'), kind='stable')
        smis = w['smiles'].to_list(); chunks = [smis[i:i+2000] for i in range(0, len(smis), 2000)]
        bits = [b for part in pool.map(onbits, chunks) for b in part]
        pr = probs[k]; psum = float(pr.sum()); lr = (np.log(np.clip(pr, 1e-4, 1-1e-4))-np.log(1-np.clip(pr, 1e-4, 1-1e-4)))-(lpi-l1pi)
        fp = np.zeros(len(bits)); llr = np.zeros(len(bits)); bad = np.zeros(len(bits), bool)
        for i, b in enumerate(bits):
            if b is None:
                bad[i] = True; continue
            inter = float(pr[b].sum()); fp[i] = inter/(psum+len(b)-inter+1e-6); llr[i] = float(lr[b].sum())
        def rank_of(score, mask):
            idx = np.flatnonzero(mask); s = score[idx]; tpos = [p for p in pos if mask[p]]
            if not tpos:
                return None
            best = min(int((s > score[p]).sum())+1 for p in tpos); return best
        m30 = pop_rank < 30000; m150 = pop_rank < 150000
        fz = np.where(bad, -1., fp)
        def zpop(mask):
            s = fz.copy(); sm = s[mask]; z = (s-sm.mean())/(sm.std()+1e-9); return z+0.3*popv
        rec['rank_POP'] = rank_of(zpop(m30), m30)
        rec['rank_FP'] = rank_of(np.where(bad, 0., fp), m150)
        mu, sd = fp[m150 & ~bad].mean(), fp[m150 & ~bad].std()+1e-6; zl = (llr-llr[m150 & ~bad].mean())/(llr[m150 & ~bad].std()+1e-6)
        rec['rank_CSI'] = rank_of(np.where(bad, 0., 0.5*fp+0.5*np.clip(mu+sd*zl, 0, 1)), m150)
        rec['cap30_lost'] = all(pop_rank[p] >= 30000 for p in pos); rec['truth_pop'] = float(popv[pos[0]])
        rec['truth_pop_pct'] = float((popv > popv[pos[0]]).mean())
    recs.append(rec)
    if qi % 50 == 0:
        log(stage='progress', done=qi+1, of=len(order))
pool.close()
pl.DataFrame(recs).write_parquet(W/'stage_recall_records.parquet')
rep = {}
for pn, keys in panels.items():
    ks = set(keys); R = [r for r in recs if r['key'] in ks]
    n = len(R); inw = [r for r in R if r.get('in_window')]
    d = {'n': n, 'in_window': round(len(inw)/max(n, 1), 4), 'median_window': float(np.median([r['n_win'] for r in R if 'n_win' in r])) if R else None,
         'windows_gt30k': sum(1 for r in R if r.get('n_win', 0) > 30000), 'cap30_lost': sum(1 for r in inw if r.get('cap30_lost')),
         'truth_pop_pct_above_median': round(float(np.median([r['truth_pop_pct'] for r in inw])), 4) if inw else None}
    d['in_coconut_window'] = round(sum(1 for r in R if r.get('in_coconut_window'))/max(n, 1), 4)
    d['in_expansion_window'] = round(sum(1 for r in R if r.get('in_expansion_window'))/max(n, 1), 4)
    d['median_coco_window'] = float(np.median([r['n_coco_win'] for r in R if 'n_coco_win' in r])) if R else None
    for pol in ('POP', 'FP', 'CSI'):
        d[f'union_coconut_or_{pol}@300'] = round(sum(1 for r in R if r.get('in_coconut_window') or (r.get(f'rank_{pol}') is not None and r[f'rank_{pol}'] <= 300))/max(n, 1), 4)
        d[f'pubchem_only_gain_{pol}@600'] = round(sum(1 for r in R if not r.get('in_coconut_window') and r.get(f'rank_{pol}') is not None and r[f'rank_{pol}'] <= 600)/max(n, 1), 4)
    for pol in ('POP', 'FP', 'CSI'):
        d[pol] = {f'recall@{K}': round(sum(1 for r in inw if r.get(f'rank_{pol}') is not None and r[f'rank_{pol}'] <= K)/max(n, 1), 4) for K in KS}
    rep[pn] = d; log(stage='panel', panel=pn, **d)
(W/'stage_recall_report.json').write_text(json.dumps(rep, indent=2)); log(stage='done')
