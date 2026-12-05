#!/usr/bin/env python3
"""Leak audit of our own validation (Claude, 04-12; owner: "ik wil dat je checked of we zelf dergelijke fouten ook maken").

A. Elimination shortcut in the Pad57/CAS9 "blind isomer MRR" (experiments/cas9/cas9_pilot.py):
   splits by h64(ik14+'fpval') % 100: train >= 3, dev_sel == 0, blind in {1, 2}; candidates = every fold-safe identity
   with the same molecular_formula (train column). Spectrum-free baseline: rank never-trained candidates first (random among
   them), so the expected RR = H(min(u, 25)) / u, where u = untrained candidates in the group. Compared with the random
   baseline H(min(n, 25)) / n.
B. FRESHDEV top-60 proxy (v35_base.parquet): label rows whose cand_key is not the query key, and label structures that
   are non-manifest train identities (seen by FPNet v7 / the library).
Colab CPU; read-only; no model.
"""
import os, sys, json, hashlib, subprocess, zipfile, time
from pathlib import Path
T0 = time.monotonic(); W = Path('/content/leak'); D = W/'data'; D.mkdir(parents=True, exist_ok=True)
log = lambda **k: print(json.dumps({**k, 't': round(time.monotonic()-T0, 1)}), flush=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars', 'pyarrow', 'kaggle==2.2.5'], check=True)
os.environ['KAGGLE_API_TOKEN'] = (Path.home()/'.kaggle/access_token').read_text().strip()
import numpy as np, polars as pl, pyarrow.parquet as pq
from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi(); api.authenticate()
if not (D/'train.parquet').exists():
    api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', 'train.parquet', path=str(D), quiet=True)
    for z in D.glob('*.zip'):
        zipfile.ZipFile(z).extractall(D); z.unlink()
if not any((D/'proxy').rglob('v35_base.parquet')):
    (D/'proxy').mkdir(exist_ok=True); api.dataset_download_files('develuse/casmi26-bio-ice-interaction-inputs-20261201', path=str(D/'proxy'), unzip=True, quiet=True)
h64 = lambda s: int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')
manifest = set(json.loads((W/'fpnet_excluded_identities.json').read_text())); assert len(manifest) == 3110
H = np.concatenate([[0.0], np.cumsum(1.0/np.arange(1, 26))])

# ---------------- A
meta = pl.read_parquet(D/'train.parquet', columns=['inchikey14', 'molecular_formula', 'normalized_smiles', 'ms2_mzs'])
meta = meta.with_columns(pl.col('ms2_mzs').list.len().alias('npk')).drop('ms2_mzs')
ids = (meta.filter(pl.col('inchikey14').is_not_null() & pl.col('normalized_smiles').is_not_null() & ~pl.col('inchikey14').is_in(list(manifest)))
       .group_by('inchikey14').agg(pl.col('molecular_formula').first(), (pl.col('npk') >= 3).any().alias('has_peak')))
keys = ids['inchikey14'].to_list(); form = ids['molecular_formula'].to_list(); hp = ids['has_peak'].to_list()
r = [h64(k + 'fpval') % 100 for k in keys]
groups = {}
for i, f in enumerate(form):
    if f is not None:
        groups.setdefault(f, []).append(i)
trained = np.array([rr >= 3 and p for rr, p in zip(r, hp)])
res = {}
for name, sel in (('dev_sel', [i for i, rr in enumerate(r) if rr == 0 and hp[i]]), ('blind', [i for i, rr in enumerate(r) if rr in (1, 2) and hp[i]])):
    el, rnd, sole, n = [], [], 0, 0
    for i in sel:
        g = groups.get(form[i], [])
        if len(g) < 2:
            continue
        u = sum(1 for c in g if not trained[c]); n += 1; sole += (u == 1)
        el.append(H[min(u, 25)]/u); rnd.append(H[min(len(g), 25)]/len(g))
    res[name] = {'n': n, 'elimination_mrr25': round(float(np.mean(el)), 4), 'random_mrr25': round(float(np.mean(rnd)), 4),
                 'share_sole_untrained': round(sole/max(n, 1), 4)}
    log(stage='A', set=name, **res[name])

# ---------------- B
base = pl.read_parquet(next((D/'proxy').rglob('v35_base.parquet')))
lab = base.filter(pl.col('label') == 1)
train_ids = set(meta['inchikey14'].drop_nulls().unique().to_list())
mism = lab.filter(pl.col('cand_key') != pl.col('key'))
nonman_train = lab.filter(pl.col('cand_key').is_in(list(train_ids - manifest)))
b = {'label_rows': lab.height, 'groups': base['gid'].n_unique(), 'label_cand_key_ne_key': mism.height,
     'label_struct_is_nonmanifest_train_identity': nonman_train.height,
     'example': nonman_train.select('key', 'cand_key', 'cls').head(6).rows()}
log(stage='B', **b)
(W/'leak_audit.json').write_text(json.dumps({'A_shortcut': res, 'B_freshdev_labels': b}, indent=2)); log(stage='done')
