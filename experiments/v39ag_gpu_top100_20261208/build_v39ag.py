#!/usr/bin/env python3
"""Build the V39ag submission notebook (Claude, 8 December 2026). PREREG_V39AG.md; GPU (owner: no CPU variants).

Base: V39ac v2 cells 0-5 (setup, casmi_final.py = the V39s driver with --e5-dump, integrity, source registry, driver run),
exactly as V39ba/V39bc inherited them, with two changes: GPU=True in block 0 (V39bb ran the same driver on GPU at 0.385),
and the models dataset added to the source registry. V39ac's cell 6 (UltraMS channel, AtlasFusion) is not used.
V39ag cells (one stage per cell):
  load spec + models (sha-pinned) -> fx module (sha-pinned) -> e5_dump with a hard presence assert (no zero fill) ->
  per-feature parity log -> incumbent orders + top-K cut by `baseline` (the panel definition) plus prod's rank 1 ->
  expansion with the training spec -> GPU rankers (fold models, per-group z) -> ensemble -> prod rank-1 lock + RRF with
  prod rank -> top-25 by unique cand_key -> submission.csv in the driver's molecule order -> audit.
Usage: python3 build_v39ag.py --models-dir DIR_WITH_SPEC_AND_MODELS --models-dataset develuse/NAME [--label V39ag-...]
"""
import argparse, ast, hashlib, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
V39AC_DIR = REPO / 'experiments/v39ac_dualret_20261207/kaggle/casmi26-v39ac-v39s-dualret-ums-atlas'
SLUG = 'casmi26-v39ag-top100-fx-gpu'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def md(s):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': s.strip('\n').splitlines(True)}


def code(s):
    return {'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': s.strip('\n').splitlines(True)}


def guarded(s):
    """Run the body only while V39AG_OK; an exception sets V39AG_OK=False and is re-raised unless IS_RERUN (block 0)."""
    body = ''.join('        ' + ln if ln.strip() else ln for ln in s.strip('\n').splitlines(True))
    return code('if V39AG_OK:\n    try:\n' + body + '\n    except Exception as _e:\n        _fail(_e)\n')


PORTS = ('pop', 'parent_pop', 'pc_pop', 'grp_dmax_max')

PORT_MD = '''## Dump and the ported features (V39ah; PREREG addendum 17:23 UTC, commit 8ef9107)
`pop`, `parent_pop` and `pc_pop` follow the panel definitions, computed from the driver's own inputs:
* `pop` = POP(cand_key), from the same own_pool_popularity.csv the driver reads.
* An expansion row is marked by the dump's `expansion` flag. A PubChem row is not expansion and has pop_e1 ≠ POP(cand_key).
* `parent_pop` = pop_e1 + 1 on expansion rows; `pc_pop` = pop_e1 on PubChem rows; 0 otherwise.
* `grp_dmax_max` = the largest `dmax` over all of a molecule's dump rows.

Checked on the e5full panels (r3_p00, 407,879 rows): `pop` = POP(cand_key) on 100% of rows of every type; parent_pop =
pop_e1 + 1 on expansion rows; pc_pop = pop_e1 on PubChem rows; grp_dmax_max = the group maximum of dmax on 100% of rows.
`fp_density_gap` is not ported. The panel builder computed it before dropping T2 rows whose parent is present, and in
71 of 479 groups the reference maximum is one of those dropped rows, so the dump cannot reproduce it. It is not in the
spec, and a spec that asks for it fails the presence check instead of getting an approximation.

The recovered row sources are checked against the driver's own report before anything is used. `rep_*` follows the cut.'''

PORT_CELL = r'''
PORT_POOL = [c for c in ('pop', 'parent_pop', 'pc_pop', 'grp_dmax_max') if c in BASE]
REP = [c for c in BASE if c.startswith('rep_')]
D = pl.read_parquet(WORK / 'e5_dump.parquet').with_columns(pl.col('molecule_id').cast(pl.Utf8))
pre = [c for c in PORT_POOL + REP if c in D.columns]
assert not pre, f'ported columns already in the dump: {pre}'
need = ['molecule_id', 'cand_key', 'cand_smiles', 'output_smiles', 'expansion', 'pop_e1', 'dmax', 'baseline', 'prod']
need += [c for c in BASE if c not in PORT_POOL + REP]
missing = [c for c in need if c not in D.columns]
assert not missing, f'V39ah: absent from the dump, refusing to zero-fill: {missing}'
assert D.group_by(['molecule_id', 'cand_key']).len()['len'].max() == 1, 'duplicate (molecule_id, cand_key) rows'
POPD = (pl.read_csv(OWN_POPF[0], columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64})
        .drop_nulls().group_by('inchikey14').agg(pl.col('pop').max().alias('_pop_csv')).rename({'inchikey14': 'cand_key'}))
D = (D.with_row_index('_ri').join(POPD, on='cand_key', how='left').sort('_ri').drop('_ri')
       .with_columns(pl.col('_pop_csv').fill_null(0.0)))
EPS, PARENT_DELTA = 1e-6, 1.0                      # the driver's --parent-prior-delta default (not overridden in the args)
D = D.with_columns(((~pl.col('expansion')) & ((pl.col('pop_e1') - pl.col('_pop_csv')).abs() > EPS)).alias('_is_pc'))
D = D.with_columns(pl.col('_pop_csv').alias('pop'),
                   pl.when(pl.col('expansion')).then(pl.col('pop_e1') + PARENT_DELTA).otherwise(0.0).alias('parent_pop'),
                   pl.when(pl.col('_is_pc')).then(pl.col('pop_e1')).otherwise(0.0).alias('pc_pop'),
                   pl.col('dmax').max().over('molecule_id').alias('grp_dmax_max')).drop('_pop_csv')
cnt = D.group_by('molecule_id').agg(pl.col('_is_pc').sum().alias('npc'), pl.col('expansion').sum().alias('nexp'))
npc, nexp = cnt['npc'].to_numpy(), cnt['nexp'].to_numpy()
drv = json.loads((WORK / 'submission_audit.json').read_text())
SRC = dict(pop_keys=POPD.height, driver_pop_keys=drv.get('pop_keys'),
           pubchem_median=float(np.median(npc)), pubchem_median_nonzero=float(np.median(npc[npc > 0])) if (npc > 0).any() else None,
           driver_pubchem_median=drv.get('pubchem_median_per_molecule'),
           expansion_median=float(np.median(nexp)), driver_expansion_median=drv.get('expansion_median_per_molecule'))
assert SRC['pop_keys'] == SRC['driver_pop_keys'], ('POP table differs from the one the driver read', SRC)
assert SRC['expansion_median'] == float(SRC['driver_expansion_median']), ('expansion rows differ from the driver', SRC)
assert float(SRC['driver_pubchem_median']) in (SRC['pubchem_median'], SRC['pubchem_median_nonzero']), ('PubChem rows differ from the driver', SRC)
V39AG['ported'] = dict(pool=PORT_POOL, rep=REP, source_check=SRC, pop_csv=str(OWN_POPF[0]))
V39AG['dump'] = dict(rows=D.height, molecules=D['molecule_id'].n_unique())
print(json.dumps({'dump': V39AG['dump'], 'source_check': SRC}))
'''

REP_MD = '''## Ported `rep_*` on the top-100 rows (fragment_contract_v3, the panels' module, sha 09a9b105)
`score_v3` per candidate × spectrum, averaged over the molecule's spectra, exactly as the driver computes it when one of its
rankers uses `rep_*`: on the record SMILES the driver also dumps as `cand_smiles`, with the spectra from `prepare_queries`. It runs in the driver's own isolated runtime (`python -S`, allowlisted packages, no pandas, the
pinned RDKit), as a worker in a subprocess. The value does not depend on the pool, so computing it on the top-100 rows only
changes nothing.'''

REP_WORKER = r'''"""V39ah rep_* worker: fragment_contract_v3 on given candidate rows, in the driver's isolated runtime (no pandas).
Args: PROJECT_DIR TEST_PARQUET ROWS_PARQUET(molecule_id, cand_smiles; contiguous per molecule) OUT_PARQUET"""
import json, sys
sys.path.insert(0, sys.argv[1])
import numpy as np
import polars as pl
from competition_safe_inference import prepare_queries
from fragment_contract_v3 import fragment_chunk_v3, NAMES_V3
test, rows_in, out = sys.argv[2:5]
q, _ = prepare_queries(test)
spec = {g['molecule_id'][0]: g.to_dicts() for g in q.partition_by('molecule_id', maintain_order=True)}
R = pl.read_parquet(rows_in); mids, smis = R['molecule_id'].to_list(), R['cand_smiles'].to_list()
V = np.zeros((R.height, len(NAMES_V3)), np.float32); i = 0
while i < len(mids):
    j = i
    while j < len(mids) and mids[j] == mids[i]:
        j += 1
    V[i:j] = fragment_chunk_v3((smis[i:j], spec[mids[i]])); i = j
pl.DataFrame({nm: V[:, k] for k, nm in enumerate(NAMES_V3)}).write_parquet(out)
print(json.dumps({'rep_worker_rows': R.height, 'molecules': len(set(mids))}))
'''

REP_CELL = r'''
import subprocess
_v3 = (PROJECT / 'fragment_contract_v3.py').read_bytes()
assert hashlib.sha256(_v3).hexdigest().startswith('09a9b10539cb'), 'fragment_contract_v3.py is not the panels module'
(PROJECT / 'v39ah_rep').mkdir(exist_ok=True); REPW = PROJECT / 'v39ah_rep' / 'v39ah_rep_worker.py'
REPW.write_text(''' + repr(REP_WORKER) + r''')
C.select(['molecule_id', 'cand_smiles']).write_parquet(WORK / 'v39ah_rep_in.parquet')
_t3 = time.monotonic()
subprocess.run([sys.executable, str(PROJECT / 'isolated_catalog_runtime.py'), '--worker', str(REPW), '--pinned', str(PINNED),
                '--extra-packages-json', json.dumps(['scipy']), '--timeout-seconds', '7200',
                '--args-json', json.dumps([str(PROJECT), str(TEST), str(WORK / 'v39ah_rep_in.parquet'), str(WORK / 'v39ah_rep_out.parquet')])], check=True)
RV = pl.read_parquet(WORK / 'v39ah_rep_out.parquet')
assert RV.height == C.height and set(REP) <= set(RV.columns), (RV.height, C.height, RV.columns)
C = C.with_columns([RV[c] for c in REP])
miss = [c for c in BASE if c not in C.columns]
assert not miss, f'V39ah: model features still absent after the ports: {miss}'
V39AG['ported'].update(rep_seconds=round(time.monotonic() - _t3, 1), rep_rows=C.height,
                       rep_q50={c: round(float(RV[c].median()), 5) for c in RV.columns})
print(json.dumps({'rep_seconds': V39AG['ported']['rep_seconds'], 'rep_q50': V39AG['ported']['rep_q50']}))
'''


def v39ag_cells(label, spec_sha, manifest, ported=False):
    C = [md(f'''
# {label}: top-100 learning-to-rank on top of the V39s driver (GPU)
The driver above wrote `e5_dump.parquet` (one row per candidate record, all features of its rankers) and its own
`submission.csv` (the incumbent order, `prod`). The cells below rerank each molecule's top-100 with GPU rankers trained on
the e5full panels (models: research run, spec pinned by sha256), keep the incumbent's rank 1, and write the top 25.
Every model feature must exist in the dump: there is no zero fill (the V39ba/V39bc failure mode).
''')]
    C.append(code('''
V39AG_OK, V39AG = True, {}
def _fail(e):
    global V39AG_OK
    V39AG_OK = False; V39AG['error'] = f'{type(e).__name__}: {str(e)[:400]}'
    print(json.dumps({'v39ag_error': V39AG['error'], 'rerun': IS_RERUN}))
    if not IS_RERUN:
        raise e
'''))
    C.append(guarded(f'''
import csv, hashlib, json, sys, time
from pathlib import Path
import numpy as np
import polars as pl
T0 = time.monotonic()
WORK = Path('/kaggle/working')
SPEC_SHA = {spec_sha!r}
MANIFEST = {json.dumps(manifest, sort_keys=True)}
MODEL_DIR = next(p.parent for p in Path('/kaggle/input').rglob('spec.json') if hashlib.sha256(p.read_bytes()).hexdigest() == SPEC_SHA)
for name, h in MANIFEST.items():
    assert hashlib.sha256((MODEL_DIR / name).read_bytes()).hexdigest() == h, name
SPEC = json.loads((MODEL_DIR / 'spec.json').read_text())
K, BASE, S_INTER, KEEP, ENS, W_RRF, NFOLD = SPEC['k'], SPEC['base'], SPEC['interaction_base'], SPEC['keep_idx'], SPEC['ensemble'], SPEC['rrf_w'], SPEC['nfold']
V39AG.update(label={label!r}, spec_sha256=SPEC_SHA, models=MANIFEST, k=K, base=len(BASE), kept=len(KEEP), ensemble=ENS, rrf_w=W_RRF)
print(json.dumps(V39AG))
'''))
    C.append(guarded('''
FX_SRC = (MODEL_DIR / 'fx.py').read_text()
assert hashlib.sha256(FX_SRC.encode()).hexdigest() == SPEC['fx_sha256']
(WORK / 'fx.py').write_text(FX_SRC); sys.path.insert(0, str(WORK))
import fx
print(fx.self_test())
'''))
    C.append(md('## Dump: presence of every model feature (hard assert, no zero fill)'))
    C.append(guarded('''
D = pl.read_parquet(WORK / 'e5_dump.parquet')
need = ['molecule_id', 'cand_key', 'output_smiles', 'baseline', 'prod'] + BASE
missing = [c for c in need if c not in D.columns]
assert not missing, f'V39ag: absent from the dump, refusing to zero-fill: {missing}'
D = D.with_columns(pl.col('molecule_id').cast(pl.Utf8))
assert D.group_by(['molecule_id', 'cand_key']).len()['len'].max() == 1, 'duplicate (molecule_id, cand_key) rows'
V39AG['dump'] = dict(rows=D.height, molecules=D['molecule_id'].n_unique())
print(json.dumps(V39AG['dump']))
'''))
    C.append(guarded('''
# per-feature parity log (label-free): finite share, quantiles, constant flag; written to the audit, not used to change anything
par = {}
for c in BASE:
    v = D[c].cast(pl.Float64).to_numpy(); f = np.isfinite(v)
    q = np.percentile(v[f], [10, 50, 90]).round(5).tolist() if f.any() else None
    par[c] = dict(finite=round(float(f.mean()), 4), q10_50_90=q, constant=bool(f.any() and np.nanmin(v[f]) == np.nanmax(v[f])))
V39AG['parity_log'] = par
print(json.dumps({'constant_in_dump': [c for c, r in par.items() if r['constant']], 'low_finite': [c for c, r in par.items() if r['finite'] < 0.9]}))
'''))
    C.append(md('## Incumbent orders and the top-100 cut'))
    C.append(guarded('''
D = D.with_columns(pl.col('baseline').rank('ordinal', descending=True).over('molecule_id').alias('brank'),
                   pl.col('prod').rank('ordinal', descending=True).over('molecule_id').alias('prank'))
C = D.filter((pl.col('brank') <= K) | (pl.col('prank') == 1)).sort(['molecule_id', 'brank'])
G = C.group_by('molecule_id', maintain_order=True).agg(pl.len().alias('n'))
SIZES = G['n'].to_numpy().astype(np.int64); MIDS = G['molecule_id'].to_list()
V39AG['cut'] = dict(rows=C.height, molecules=len(MIDS), prod_top1_outside_k=int(C.filter(pl.col('brank') > K).height))
print(json.dumps(V39AG['cut']))
'''))
    C.append(md('## Feature expansion with the training spec (fx.py, no divisions)'))
    C.append(guarded('''
Xb = np.nan_to_num(C.select(BASE).to_numpy().astype(np.float64), nan=0.0, posinf=0.0, neginf=0.0)
X, names = fx.expand(Xb, SIZES, BASE, inter=S_INTER)
assert names == SPEC['fx_names'], 'expansion names differ from the training spec'
XK = np.ascontiguousarray(X[:, KEEP]); del X
assert [names[i] for i in KEEP] == SPEC['kept']
print(json.dumps({'expanded': len(names), 'kept': XK.shape[1], 'rows': XK.shape[0]}))
'''))
    C.append(md('## GPU rankers: fold models, per-group z, ensemble'))
    C.append(guarded('''
import xgboost as xgb, catboost as cb, lightgbm as lgb
def zgroup(s, sizes):
    out, p = np.empty(len(s)), 0
    for n in sizes:
        v = s[p:p + n].astype(np.float64); sd = v.std(); out[p:p + n] = (v - v.mean()) / (sd if sd > 1e-12 else 1.0); p += n
    return out
PRED = {}
for name in ENS:
    zs = []
    for k in range(NFOLD):
        if name.startswith('xgb'):
            m = xgb.XGBRanker(); m.load_model(str(MODEL_DIR / f'{name}_f{k}.json')); m.set_params(device='cuda'); p = m.predict(XK)
        elif name.startswith('cb'):
            m = cb.CatBoostRanker(); m.load_model(str(MODEL_DIR / f'{name}_f{k}.cbm')); p = m.predict(XK)
        else:
            p = lgb.Booster(model_file=str(MODEL_DIR / f'{name}_f{k}.txt')).predict(XK)
        assert np.isfinite(p).all(), (name, k)
        zs.append(zgroup(p, SIZES))
    PRED[name] = np.mean(zs, 0)
ENS_SCORE = np.mean([PRED[n] for n in ENS], 0)
V39AG['rankers'] = {n: dict(folds=NFOLD) for n in ENS}
print(json.dumps({'ensemble': ENS, 'rows': len(ENS_SCORE)}))
'''))
    C.append(md('## Incumbent fusion: prod rank 1 locked, RRF of prod rank and model rank, top 25 by unique cand_key'))
    C.append(guarded('''
prod = C['prod'].to_numpy().astype(np.float64); keys = C['cand_key'].to_list(); smis = C['output_smiles'].to_list()
TOP, p, changed = {}, 0, 0
for mid, n in zip(MIDS, SIZES):
    b, m = prod[p:p + n], ENS_SCORE[p:p + n]
    rb = np.argsort(np.argsort(-b, kind='mergesort'), kind='mergesort') + 1
    rm = np.argsort(np.argsort(-m, kind='mergesort'), kind='mergesort') + 1
    r = (-rm.astype(float)) if W_RRF is None else (1.0 / (3.0 + rb) + W_RRF / (3.0 + rm))
    r[rb == 1] = 1e9
    out, seen = [], set()
    for i in np.argsort(-r, kind='mergesort'):
        k, s = keys[p + i], smis[p + i]
        if k and s and k not in seen:
            seen.add(k); out.append((s, k))
            if len(out) == 25:
                break
    inc = [keys[p + i] for i in np.argsort(-b, kind='mergesort')][:25]
    changed += int([k for _, k in out] != inc[:len(out)])
    TOP[mid] = out; p += n
V39AG['fusion'] = dict(molecules=len(TOP), lists_changed=changed, rrf_w=W_RRF)
print(json.dumps(V39AG['fusion']))
'''))
    C.append(md("## Write submission.csv in the driver's molecule order, plus the audit"))
    C.append(code('''
import csv as _csv
audit = json.loads((WORK / 'submission_audit.json').read_text())
if V39AG_OK:
    with (WORK / 'submission.csv').open(encoding='utf-8') as fh:
        rows = list(_csv.DictReader(fh))
    order = [r['molecule_id'] for r in rows]; orig = {r['molecule_id']: r['smiles'] for r in rows}
    kept_driver = [mid for mid in order if not TOP.get(mid)]
    lock_ok = sum(1 for mid in order if TOP.get(mid) and TOP[mid][0][0] == orig[mid].split(';')[0])
    with (WORK / 'submission.csv').open('w', newline='', encoding='utf-8') as fh:
        w = _csv.writer(fh); w.writerow(['molecule_id', 'smiles'])
        for mid in order:
            w.writerow([mid, ';'.join(s for s, _ in TOP[mid]) if TOP.get(mid) else orig[mid]])
    (WORK / 'molecule_detail.jsonl').write_text(''.join(json.dumps({'molecule_id': mid, 'smiles': [s for s, _ in TOP[mid]], 'keys': [k for _, k in TOP[mid]]}) + '\\n' for mid in order if TOP.get(mid)))
    V39AG.update(seconds=round(time.monotonic() - T0, 1), incumbent_top1_kept=lock_ok, molecules=len(order), driver_rows_kept=len(kept_driver))
    audit['submission_sha256'] = hashlib.sha256((WORK / 'submission.csv').read_bytes()).hexdigest()
audit['v39ag'] = dict(V39AG, applied=V39AG_OK)
(WORK / 'submission_audit.json').write_text(json.dumps(audit, indent=1) + '\\n')
print(json.dumps({'status': 'V39AG_DONE' if V39AG_OK else 'V39AG_FALLBACK_DRIVER', 'submission_sha256': audit['submission_sha256'],
                  'incumbent_top1_kept': V39AG.get('incumbent_top1_kept'), 'error': V39AG.get('error')}))
'''))
    C.append(md('''
## Limits
* The rankers were trained on reconstructed panels; this notebook uses only features present in the production dump.
* The visible test is a train-copy placeholder; the leaderboard is the only quality read.
'''))
    if ported:   # V39ah: the dump cell computes the pool-level ports; rep_* follows the cut; V39ag output stays byte-identical
        src = lambda c: ''.join(c['source'])
        i = next(j for j, c in enumerate(C) if c['cell_type'] == 'markdown' and src(c).startswith('## Dump: presence of every model feature'))
        assert "D = pl.read_parquet(WORK / 'e5_dump.parquet')" in src(C[i + 1])
        C[i:i + 2] = [md(PORT_MD), guarded(PORT_CELL)]
        j = next(j for j, c in enumerate(C) if '# per-feature parity log' in src(c))
        assert src(C[j]).count('for c in BASE:') == 1
        C[j] = code(src(C[j]).replace('for c in BASE:', 'for c in [c for c in BASE if c in D.columns]:'))
        k = next(j for j, c in enumerate(C) if "V39AG['cut'] = dict(" in src(c))
        C[k + 1:k + 1] = [md(REP_MD), guarded(REP_CELL)]
    return C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--models-dir', type=Path, required=True)
    ap.add_argument('--models-dataset', required=True)
    ap.add_argument('--label', default='V39ag-Top100-FX-GPU')
    ap.add_argument('--slug', default=SLUG)
    a = ap.parse_args()
    spec_b = (a.models_dir / 'spec.json').read_bytes(); spec = json.loads(spec_b)
    ported = any(c in spec['base'] for c in PORTS) or any(c.startswith('rep_') for c in spec['base'])
    files = ['fx.py'] + [f'{n}_f{k}.{"json" if n.startswith("xgb") else "cbm" if n.startswith("cb") else "txt"}' for n in spec['ensemble'] for k in range(spec['nfold'])]
    manifest = {f: sha((a.models_dir / f).read_bytes()) for f in files}
    nb = json.loads((V39AC_DIR / 'notebook.ipynb').read_text())
    base = nb['cells'][:6]
    c2 = ''.join(base[2]['source']); assert c2.count('GPU=False;') == 1 and c2.count("'candidate':'V39ac-V39s-DualRet-UMS-Atlas'") == 1
    c2 = c2.replace('GPU=False;', 'GPU=True;').replace("'candidate':'V39ac-V39s-DualRet-UMS-Atlas'", f"'candidate':'{a.label}'")
    base[2]['source'] = c2.splitlines(True)
    lines = ''.join(base[4]['source']).splitlines()
    assert lines[0].startswith('source_registry = ')
    reg = ast.literal_eval(lines[0][len('source_registry = '):])
    reg[a.models_dataset] = {'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra', 'develuse/casmi26-e5full-foldsafe'],
                             'evidence': 'V39ag GPU rankers (XGBoost/CatBoost/LightGBM) trained on the foldsafe e5full panels; generator notebook develuse/v39ag-fx-research (same code, node2 A5000 run for this version)',
                             'nist_status': 'excluded_by_documented_lineage'}
    lines[0] = 'source_registry = ' + json.dumps(reg, sort_keys=True)
    for i, ln in enumerate(lines):
        if 'sp.validate_sources(' in ln:
            s0, s1 = ln.index('['), ln.rindex(']') + 1; lst = ast.literal_eval(ln[s0:s1])
            if a.models_dataset not in lst:
                lst.append(a.models_dataset)
            lines[i] = ln[:s0] + repr(lst) + ln[s1:]
            break
    else:
        raise SystemExit('validate_sources call not found')
    base[4]['source'] = [ln + '\n' for ln in lines]
    nb['cells'] = base + v39ag_cells(a.label, sha(spec_b), manifest, ported)
    out = HERE / 'kaggle' / a.slug; out.mkdir(parents=True, exist_ok=True)
    b = (json.dumps(nb, indent=1) + '\n').encode(); (out / 'notebook.ipynb').write_bytes(b)
    meta = json.loads((V39AC_DIR / 'kernel-metadata.json').read_text())
    meta.update(id=f'develuse/{a.slug}', title=a.slug, enable_gpu=True)
    if a.models_dataset not in meta['dataset_sources']:
        meta['dataset_sources'].append(a.models_dataset)
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    reg_full = json.loads((V39AC_DIR / 'source_registry.json').read_text()); reg_full[a.models_dataset] = reg[a.models_dataset]
    rb = (json.dumps(reg_full, indent=2, sort_keys=True) + '\n').encode(); (out / 'source_registry.json').write_bytes(rb)
    man = dict(candidate=a.label, kernel=meta['id'], builder='claude', parent='V39af (Gemini) via V39ba/V39bc structure; base V39ac v2 cells 0-5',
               notebook_sha256=sha(b), registry_sha256=sha(rb), spec_sha256=sha(spec_b), models=manifest, enable_gpu=True, cells=len(nb['cells']))
    (out / 'build_manifest.json').write_text(json.dumps(man, indent=2, sort_keys=True) + '\n')
    print(json.dumps(dict(status='BUILT', notebook_sha256=man['notebook_sha256'], cells=man['cells'], spec_sha256=man['spec_sha256'])))


if __name__ == '__main__':
    main()
