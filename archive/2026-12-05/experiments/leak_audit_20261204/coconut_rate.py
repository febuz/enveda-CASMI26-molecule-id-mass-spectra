#!/usr/bin/env python3
"""COCONUT membership rate of truths per held-out panel, and R4 gain re-mapping (Claude, 04-12; follows class_leak_audit).

Decision input: if TIMSDEV (most test-like: enveda-np-examples, timsTOF) truths are ~90%+ in COCONUT, the `coconut` prior
matches the domain. If clearly lower, a coconut-free ranker variant is justified.
Match: standard InChIKey14 of train normalized_smiles == COCONUT catalogue standard InChIKey14 (raw_key or computed).
Colab CPU, read-only.
"""
import os, sys, json, subprocess, time, zipfile
from pathlib import Path
T0 = time.monotonic(); W = Path('/content/coco'); D = W/'data'; D.mkdir(parents=True, exist_ok=True)
log = lambda **k: print(json.dumps({**k, 't': round(time.monotonic()-T0, 1)}, default=str), flush=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars', 'pyarrow', 'kaggle==2.2.5', 'rdkit==2026.3.3', 'lightgbm'], check=True)
os.environ['KAGGLE_API_TOKEN'] = (Path.home()/'.kaggle/access_token').read_text().strip()
import numpy as np, polars as pl, lightgbm as lgb
from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*')
from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi(); api.authenticate()
if not (D/'train.parquet').exists():
    api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', 'train.parquet', path=str(D), quiet=True)
    for z in D.glob('*.zip'):
        zipfile.ZipFile(z).extractall(D); z.unlink()
for f in ('coconut_catalog.parquet',):
    if not (D/f).exists():
        api.dataset_download_file('develuse/casmi26-ensemble-assets', f, path=str(D), quiet=True)
        for z in D.glob('*.zip'):
            zipfile.ZipFile(z).extractall(D); z.unlink()
if not any((D/'proxy').rglob('v35_base.parquet')):
    (D/'proxy').mkdir(exist_ok=True); api.dataset_download_files('develuse/casmi26-bio-ice-interaction-inputs-20261201', path=str(D/'proxy'), unzip=True, quiet=True)
coco = pl.read_parquet(D/'coconut_catalog.parquet'); log(stage='coconut', rows=coco.height, cols=coco.columns)
if 'raw_key' in coco.columns:
    ckeys = set(coco['raw_key'].drop_nulls().to_list())
else:
    ckeys = set()
    for s in coco['smiles'].to_list():
        m = Chem.MolFromSmiles(s) if s else None
        if m is not None: ckeys.add(Chem.MolToInchiKey(m)[:14])
manifest = set(json.loads((W/'fpnet_excluded_identities.json').read_text()))
np_keys = {k[:14] for k in json.loads((W/'t9_np_dev_keys.json').read_text())}
fd_keys = set(pl.read_parquet(next((D/'proxy').rglob('v35_base.parquet')), columns=['key'])['key'].to_list())
meta = pl.read_parquet(D/'train.parquet', columns=['inchikey14', 'normalized_smiles', 'ingest_lib', 'instrument_type'])
ids = meta.group_by('inchikey14').agg(pl.col('normalized_smiles').first(), pl.col('ingest_lib').unique().alias('libs'))
smi = dict(zip(ids['inchikey14'].to_list(), ids['normalized_smiles'].to_list()))
libs = dict(zip(ids['inchikey14'].to_list(), ids['libs'].to_list()))
def std(k):
    m = Chem.MolFromSmiles(smi.get(k) or '')
    return Chem.MolToInchiKey(m)[:14] if m is not None else None
panels = {'TIMSDEV': sorted({k for k in manifest if 'enveda-np-examples' in (libs.get(k) or [])}),
          'NPDEV': sorted(np_keys & manifest), 'FRESHDEV': sorted(fd_keys & manifest),
          'ENVEDA180_sample': sorted(k for k, l in libs.items() if l == ['enveda-180'])[:2000],
          'NP_EXAMPLES_all': sorted(k for k, l in libs.items() if 'enveda-np-examples' in l),
          'TRAIN_all_sample': sorted(libs)[::50]}
res = {}
for p, ks in panels.items():
    sk = [std(k) for k in ks]; ok = [s for s in sk if s]
    res[p] = {'n': len(ks), 'in_coconut': round(sum(1 for s in ok if s in ckeys)/max(len(ok), 1), 4)}
    log(stage='rate', panel=p, **res[p])
# R4 gain with positional mapping
W2 = Path('/content/cleak_r4'); W2.mkdir(exist_ok=True)
if not any(W2.rglob('features.json')):
    api.kernels_output('develuse/casmi26-h2g-regularized-ranker', path=str(W2), force=True, quiet=True)
for fj in sorted(W2.rglob('features.json')):
    if 'R4_extratrees' not in str(fj): continue
    feats = json.loads(fj.read_text()); gain = np.zeros(len(feats))
    for m in sorted(fj.parent.glob('classmixed_ranker_seed*.txt')):
        b = lgb.Booster(model_file=str(m)); gi = b.feature_importance('gain'); names = b.feature_name()
        for i, n in enumerate(names):
            j = feats.index(n) if n in feats else (i if len(names) == len(feats) else None)
            if j is not None: gain[j] += gi[i]
    tot = gain.sum() or 1.0
    top = sorted(((f, round(float(gain[i]/tot), 4)) for i, f in enumerate(feats)), key=lambda x: -x[1])[:6]
    res[str(fj.parent.name)] = {'coconut_gain_share': round(float(gain[feats.index('coconut')]/tot), 4) if 'coconut' in feats else None, 'top6': top,
                                'booster_names_sample': names[:3]}
    log(stage='r4', ranker=fj.parent.name, **res[str(fj.parent.name)])
(W/'coconut_rate.json').write_text(json.dumps(res, indent=1)); log(stage='done')
