#!/usr/bin/env python3
"""Bug sweep on V33a (2026-12-04, owner: "zoek nog eens naar fouten"). Colab CPU, read-only diagnostics.

Check 1, mechanics on the visible test. The visible test.parquet is a copy of enveda-180 train
(AUDIT A:1945, A:5895), so truths are known. Used ONLY to detect mechanical defects, never to
tune or select (AGENTS.md):
  - map each test molecule to its train identity by exact spectrum fingerprint;
  - score V33a's committed submission.csv with freshly computed metric keys (no structure cache);
  - count lists shorter than 25, duplicate fresh keys, cached-vs-fresh key mismatches, misses and
    rank > 1 despite an exact library spectrum, and whether the truth key is in the candidate catalogue.
Check 2, fingerprint representation. FPNet labels are Morgan-4096 bits of train normalized_smiles;
  inference scores candidates on the tautomer-canonical, stereo-stripped feature SMILES. Measure on a
  hashed sample of train identities how often the bits differ and by how much (Tanimoto raw vs canon).
"""
import os, sys, json, time, hashlib, subprocess, zipfile
from pathlib import Path
from collections import Counter
T0 = time.monotonic()
W = Path('/content/bugsweep'); D = W / 'data'; D.mkdir(parents=True, exist_ok=True)


def log(**k):
    k['t'] = round(time.monotonic() - T0, 1); print(json.dumps(k), flush=True)


subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars', 'pyarrow', 'rdkit==2026.3.3', 'kaggle==2.2.5'], check=True)
os.environ['KAGGLE_API_TOKEN'] = (Path.home() / '.kaggle/access_token').read_text().strip()
import numpy as np, polars as pl, pyarrow.parquet as pq
from rdkit import Chem, RDLogger, DataStructs
from rdkit.Chem import rdFingerprintGenerator
from rdkit.Chem.MolStandardize import rdMolStandardize
RDLogger.DisableLog('rdApp.*')
from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi(); api.authenticate()
for fn in ('train.parquet', 'test.parquet'):
    if not (D / fn).exists():
        api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', fn, path=str(D), quiet=True)
for z in D.glob('*.zip'):
    zipfile.ZipFile(z).extractall(D); z.unlink()
OUT = W / 'v33a_out'; OUT.mkdir(exist_ok=True)
if not (OUT / 'submission.csv').exists():
    api.kernels_output('develuse/casmi26-v33a-v26e-bio5-m23', path=str(OUT), force=True, quiet=True)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
log(stage='inputs', train=sha(D / 'train.parquet')[:12], test=sha(D / 'test.parquet')[:12],
    sub=sha(OUT / 'submission.csv')[:12], outputs=sorted(p.name for p in OUT.iterdir())[:20])

TAUT = rdMolStandardize.TautomerEnumerator()


def fresh(s):
    m = Chem.MolFromSmiles(s) if s else None
    if m is None: return None
    Chem.RemoveStereochemistry(m); c = TAUT.Canonicalize(m)
    k = Chem.MolToInchiKey(c)
    return (k[:14], Chem.MolToSmiles(c, isomericSmiles=False)) if k else None


# ---------------- check 1: visible-test mechanics
test = pl.read_parquet(D / 'test.parquet')
log(stage='test', rows=test.height, molecules=test['molecule_id'].n_unique(), columns=test.columns)


def sig(prec, mz):
    mz = sorted(round(float(x), 4) for x in (mz or []))
    return (round(float(prec), 4), len(mz), tuple(mz[:6]))


tsig = {}
for r in test.select('molecule_id', 'precursor_mz', 'ms2_mzs').iter_rows():
    tsig[sig(r[1], r[2])] = r[0]
cols = ['inchikey14', 'normalized_smiles', 'ingest_lib', 'precursor_mz']
meta = pl.read_parquet(D / 'train.parquet', columns=cols).with_row_index('row_id')
cand_rows = meta.filter(pl.col('ingest_lib') == 'enveda-180')
rows = cand_rows['row_id'].to_numpy()
hit = {}  # molecule_id -> Counter of (ik14, smiles)
off = 0; ik = cand_rows['inchikey14'].to_list(); smi = cand_rows['normalized_smiles'].to_list()
for b in pq.ParquetFile(D / 'train.parquet').iter_batches(batch_size=65536, columns=['precursor_mz', 'ms2_mzs']):
    lo, hi = int(np.searchsorted(rows, off)), int(np.searchsorted(rows, off + len(b)))
    if hi > lo:
        bb = b.take(rows[lo:hi] - off)
        for t, (p_, m_) in enumerate(zip(bb.column(0).to_pylist(), bb.column(1).to_pylist())):
            mid = tsig.get(sig(p_, m_))
            if mid is not None:
                hit.setdefault(mid, Counter())[(ik[lo + t], smi[lo + t])] += 1
    off += len(b)
truth = {mid: c.most_common(1)[0][0] for mid, c in hit.items()}
log(stage='mapping', molecules_mapped=len(truth), ambiguous=sum(1 for c in hit.values() if len(c) > 1))

sub = pl.read_csv(OUT / 'submission.csv', schema_overrides={'molecule_id': pl.String, 'smiles': pl.String})
detail = {}
dp = OUT / 'molecule_detail.jsonl'
if dp.exists():
    for line in dp.read_text().splitlines():
        d = json.loads(line); detail[str(d['molecule_id'])] = d
cat_keys = None
res = Counter(); rr = []; examples = {'miss': [], 'rank_gt1': [], 'cache_mismatch': [], 'dup': []}
for mid, s in sub.iter_rows():
    outs = s.split(';') if s else []
    fk = [fresh(x) for x in outs]; keys = [k[0] if k else None for k in fk]
    res['lists'] += 1
    if len(outs) < 25: res['short_lists'] += 1
    if None in keys: res['unparsable_outputs'] += 1
    if len(set(k for k in keys if k)) < len([k for k in keys if k]):
        res['dup_fresh_keys'] += 1; examples['dup'].append(mid)
    if mid in detail and detail[mid].get('keys'):
        mm = sum(1 for a, b in zip(detail[mid]['keys'], keys) if a != b)
        if mm: res['cache_vs_fresh_mismatch_lists'] += 1; res['cache_vs_fresh_mismatch_items'] += mm; examples['cache_mismatch'].append(mid)
    if mid not in truth: res['unmapped'] += 1; continue
    tk = fresh(truth[mid][1]); tkey = tk[0] if tk else None
    if tkey != truth[mid][0]: res['truth_fresh_key_ne_train_ik14'] += 1
    r = keys.index(tkey) + 1 if tkey in keys else 0
    rr.append(1.0 / r if r else 0.0)
    if r == 0: res['miss'] += 1; examples['miss'].append(mid)
    elif r > 1: res['rank_gt1'] += 1; examples['rank_gt1'].append((mid, r))
    if detail.get(mid, {}).get('library_lock'): res['locked'] += 1
log(stage='check1', mrr25=round(float(np.mean(rr)), 4) if rr else None, n=len(rr), counts=dict(res),
    examples={k: v[:8] for k, v in examples.items()})

# ---------------- check 2: fingerprint representation
gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
ids = meta.group_by('inchikey14').agg(pl.col('normalized_smiles').first()).sort('inchikey14')
samp = [(k, s) for k, s in ids.iter_rows() if int(hashlib.sha256((k + 'fprep').encode()).hexdigest()[:8], 16) % 20 == 0]
tani = []; changed = 0; n = 0
for k, s in samp:
    m = Chem.MolFromSmiles(s); f = fresh(s)
    if m is None or f is None: continue
    m2 = Chem.MolFromSmiles(f[1])
    if m2 is None: continue
    a, b = gen.GetFingerprint(m), gen.GetFingerprint(m2); t = DataStructs.TanimotoSimilarity(a, b)
    tani.append(t); n += 1; changed += t < 1.0
tani = np.asarray(tani)
log(stage='check2', sampled=n, share_bits_changed=round(changed / max(n, 1), 4),
    tanimoto_raw_vs_canon={'mean': round(float(tani.mean()), 4), 'p10': round(float(np.quantile(tani, .10)), 4),
                           'p25': round(float(np.quantile(tani, .25)), 4), 'median': round(float(np.median(tani)), 4)},
    share_below_0_8=round(float((tani < 0.8).mean()), 4))
(W / 'bugsweep_report.json').write_text(json.dumps({'check1': dict(res), 'mrr25_visible': float(np.mean(rr)) if rr else None,
                                                     'check2_share_changed': changed / max(n, 1)}, indent=2))
log(stage='done')
