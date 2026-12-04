#!/usr/bin/env python3
"""P12 diagnostic: spectrum-free 'elimination' baseline on the exact P12 eval groups.

For each arm, a candidate counts as *trained* if it was a training positive
(trainable identity with at least one usable spectrum, as in run_p12_headless.py).
The baseline ranks the untrained candidates first, in random order. Its expected
MRR@25 for a query is H(min(u, 25)) / u, where u is the number of untrained
candidates in the group (the query is always untrained). Also reports the share of
queries that are the only untrained member of their group.

If the baseline approaches the model's MRR, the internal metric is uninformative.
No model and no GPU are needed. Same inputs, hashes and splits as the runner.
"""
import os, sys, json, time, hashlib, subprocess, zipfile
from pathlib import Path

T0 = time.monotonic()
WORK = Path('/content/p12'); DATA = WORK / 'data'; DATA.mkdir(parents=True, exist_ok=True)
TRAIN_SHA = '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'
EXCL_SHA = '0c1b5b28ef380249c94b9616e3dcecd5a4008a81ce1ac181eb6a93d14e6182f5'


def log(**kw):
    kw['t'] = round(time.monotonic() - T0, 1); print(json.dumps(kw), flush=True)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for blk in iter(lambda: f.read(8 << 20), b''): h.update(blk)
    return h.hexdigest()


def h64(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')


subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars', 'pyarrow', 'rdkit==2026.3.3', 'kaggle==2.2.5'], check=True)
os.environ['KAGGLE_API_TOKEN'] = (Path.home() / '.kaggle/access_token').read_text().strip()
import numpy as np, polars as pl, pyarrow.parquet as pq
from rdkit import Chem, RDLogger
from rdkit.Chem import rdMolDescriptors
RDLogger.DisableLog('rdApp.*')

TRAIN_PQ = DATA / 'train.parquet'
if not TRAIN_PQ.exists():
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate()
    api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', 'train.parquet', path=str(DATA), quiet=True)
    for z in DATA.glob('*.zip'):
        zipfile.ZipFile(z).extractall(DATA); z.unlink()
assert sha256_file(TRAIN_PQ) == TRAIN_SHA
EXCL = WORK / 'fpnet_excluded_identities.json'
assert sha256_file(EXCL) == EXCL_SHA
manifest = set(json.loads(EXCL.read_text())); assert len(manifest) == 3110

meta = pl.read_parquet(TRAIN_PQ, columns=['inchikey14', 'normalized_smiles', 'ingest_lib', 'precursor_mz', 'instrument_type']).with_row_index('row_id')
meta = meta.filter(pl.col('inchikey14').is_not_null() & pl.col('normalized_smiles').is_not_null() & pl.col('precursor_mz').is_not_null())
ingest = set(meta.filter(pl.col('ingest_lib').is_in(['enveda-np-examples', 'enveda-180']))['inchikey14'].unique().to_list())
clean = meta.filter(~pl.col('inchikey14').is_in(list(manifest)))
ik_smi = clean.group_by('inchikey14').agg(pl.col('normalized_smiles').first()).sort('inchikey14')
keys, smis = ik_smi['inchikey14'].to_list(), ik_smi['normalized_smiles'].to_list()
forms = []
for s in smis:
    m = Chem.MolFromSmiles(s)
    forms.append(rdMolDescriptors.CalcMolFormula(m) if m is not None else None)
mol_keys = [k for k, f in zip(keys, forms) if f is not None]
mol_forms = [f for f in forms if f is not None]
ix = {k: i for i, k in enumerate(mol_keys)}; N = len(mol_keys)
log(stage='formulas', molecules=N, parse_fail=sum(f is None for f in forms))

val = np.zeros(N, bool); sel = np.zeros(N, bool); rep = np.zeros(N, bool); ing = np.zeros(N, bool)
for k, i in ix.items():
    if h64(k + 'fpval') % 100 < 3:
        val[i] = True
        (sel if h64(k + 'fpval_select_20261128') % 2 == 0 else rep)[i] = True
    if k in ingest: ing[i] = True


def instr_family(s):
    if s is None: return 4
    t = str(s).lower()
    if 'timstof' in t: return 0
    if 'orbitrap' in t or 'qft' in t or 'ftms' in t or 'exactive' in t: return 1
    if 'tof' in t: return 2
    if 'trap' in t or 'qq' in t: return 3
    return 4


def n_usable(mz, it, prec):
    mz = np.asarray(mz if mz is not None else [], np.float64); it = np.asarray(it if it is not None else [], np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz > 0) & (mz <= float(prec) + 1.5)
    it = it[ok]
    if not len(it): return 0
    return int(min((it >= 1e-3 * it.max()).sum(), 128))


clean = clean.filter(pl.col('inchikey14').is_in(mol_keys)).sort('row_id')
rows = clean['row_id'].to_numpy().astype(np.int64)
mol_row = np.fromiter((ix[k] for k in clean['inchikey14'].to_list()), np.int64, len(rows))
tims_row = np.fromiter((instr_family(s) == 0 for s in clean['instrument_type'].to_list()), bool, len(rows))
K = np.zeros(len(rows), np.int16); off = 0; j = 0
for b in pq.ParquetFile(TRAIN_PQ).iter_batches(batch_size=65536, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
    lo, hi = np.searchsorted(rows, off), np.searchsorted(rows, off + len(b))
    if hi > lo:
        bb = b.take(rows[lo:hi] - off)
        for m_, v_, p_ in zip(bb.column(0).to_pylist(), bb.column(1).to_pylist(), bb.column(2).to_pylist()):
            K[j] = n_usable(m_, v_, p_); j += 1
    off += len(b)
assert j == len(rows)
okrow = K >= 3
has_spec = np.zeros(N, bool); has_spec[mol_row[okrow]] = True
rep_q = np.zeros(N, bool); rep_q[mol_row[okrow & rep[mol_row]]] = True
rep_tims_q = np.zeros(N, bool); rep_tims_q[mol_row[okrow & rep[mol_row] & tims_row]] = True
log(stage='rows', rows=len(rows), usable=int(okrow.sum()))

groups = {}
for i, f in enumerate(mol_forms): groups.setdefault(f, []).append(i)
H = np.concatenate([[0.0], np.cumsum(1.0 / np.arange(1, 26))])


def baseline(trained, qmask):
    mrr, rnd, sole, us = [], [], [], []
    for i in np.flatnonzero(qmask):
        g = groups[mol_forms[i]]
        if len(g) < 2: continue
        u = sum(1 for c in g if not trained[c])
        mrr.append(H[min(u, 25)] / u); rnd.append(H[min(len(g), 25)] / len(g)); sole.append(u == 1); us.append(u)
    return {'n': len(mrr), 'elimination_mrr25': round(float(np.mean(mrr)), 4), 'random_mrr25': round(float(np.mean(rnd)), 4),
            'share_sole_untrained': round(float(np.mean(sole)), 4), 'median_untrained': float(np.median(us))}


res = {}
for arm, trainable in (('A_manifest', ~val), ('B_union', ~val & ~ing)):
    trained = trainable & has_spec
    res[arm] = {'report': baseline(trained, rep_q), 'report_timstof': baseline(trained, rep_tims_q)}
    log(stage='arm', arm=arm, **res[arm])
(WORK / 'p12_shortcut_diag.json').write_text(json.dumps(res, indent=2))
log(stage='done')
