#!/usr/bin/env python3
"""Build V39cp = V39co-RiskOn-NoL2-K1500 (LB 0.384, Kaggle pull 11-12) + Stage 10c zoo reranker Z3/A2 over ALL candidates.

Claude 0440f7, 11-12-2026, owner: "Implementeer het voor een submissie experiment vandaag". Changes against V39co, nothing else:
  1. CFG: candidate label, full_limit_commit 12 -> 0 (the guard needs a full 400-molecule commit), zoo_on / zoo_chunk_molecules /
     zoo_timeout_s;
  2. source registry + validated reference list: the zoo dataset (references = metadata order, as the guard computes them);
  3. new Stage 10c (markdown + code) before Stage 11: scores in a child process (xgboost 3.0.0 CUDA wheel, device cuda);
  4. Stage 11: zoo_compose right after finalize_cascade_and_late_dedup; its counters go into _fin (export line + audit);
  5. kernel-metadata: new slug, enable_gpu true (owner 11-12: inference on GPU), the zoo dataset attached.
Writes NOTEBOOK, kernel-metadata.json, source_registry.json and build_manifest.json into --out. No pandas.
"""
import argparse, copy, datetime, hashlib, json, re
from pathlib import Path

ZOO_DS = 'develuse/casmi26-zoo-z3a2-20261211'
VARIANTS = {'locked': ('v39cp-zoo-z3a2', 'V39cp-Zoo-Z3A2-AllCand', True, False),
            'unlocked': ('v39cq-zoo-z3a2-unlocked', 'V39cq-Zoo-Z3A2-AllCand-Unlocked', False, False),
            'mixfilter': ('v39cq-zoo-z3a2-mixfilter', 'V39cq-Zoo-Z3A2-AllCand-MixFilter', True, True)}
SLUG, LABEL = VARIANTS['locked'][:2]

MD0 = (f"> **V39cp (claude 0440f7, 11-12-2026, eigenaarsopdracht ~17:00Z: \"Implementeer het voor een submissie experiment vandaag\").** "
       "Eén experimentele wijziging ten opzichte van V39co-RiskOn-NoL2-K1500 (LB 0,384, sha256 van de Kaggle-pull in build_manifest.json): "
       "**Stage 10c, zoo-reranker Z3/A2 over ALLE kandidaten** (xgboost 3.0.0 rank:ndcg, 69 e5_dump- + 455 feature_factory_500-kolommen, "
       "final refit op de 679 R3DEV-views met identiteitsfolds (665.504 kandidaatrijen; geen R3TRAIN-rijen), PREREG_ZOO_20261211 + Z3-addendum cf6117e4), inferentie op de GPU in een kindproces; Stages 1–11 zien geen GPU (`CUDA_VISIBLE_DEVICES=''` in de eerste cel), dus de basis rekent het CPU-pad van V39co. "
       "Rang 1 blijft de productierang 1; de rest volgt de zoo-volgorde (zie Stage 10c). Daarnaast alleen `full_limit_commit` 12 → 0, "
       "omdat de canonieke guard een volledige commit van 400 moleculen eist. Eigenaarsbesluiten 11-12: rerank-stage in Track A, alle "
       "kandidaten (geen top-100-venster), inferentie op GPU.\n\n")

MD10C = """## Stage 10c — Zoo reranker Z3/A2 over ALL candidates (xgboost `rank:ndcg`, GPU child process; composition in Stage 11)
Owner decisions 11-12: a rerank stage in Track A, over **all** candidates of a molecule (no top-100 window), inference on GPU.
Boosters: final refit of arm A2 of run Z3 (`zoo_ranker_h2.py`, PREREG_ZOO_20261211.md + PREREG_ZOO_Z3_ADDENDUM.md sha16 cf6117e4) on the
679 R3DEV views with identity folds of the frame `inputs_prodpool` (665,504 candidate rows; harness pool, PubChem k2 1500; A2 adds no R3TRAIN rows). Features: the 69 `e5_dump` columns (b0) and 455
`feature_factory_500` columns computed here at runtime (b1), in the exact training order; every feature must exist (hard assert, no zero fill).
The child repeats the training path: `e5_contract.restore` (prod := baseline, one row per key with the highest baseline), `rank_e5` by `_e5`,
`feature_factory_500.build` over all rows of each molecule (chunks of whole molecules are exact), mean raw margin of the boosters on CUDA.
Offline parity on node2: 20 R3DEV views through the training path and through this child give identical matrices and predictions (max abs 0).
In Stage 11, right after `finalize_cascade_and_late_dedup`: rank 1 = the production rank 1 (locked); every other position takes the next key in
zoo order, except production entries the zoo did not score (not in the Stage-5 dump), which keep their production position; keys no longer in
`CTX.candidates` are never brought back. Stages 1-11 run with `CUDA_VISIBLE_DEVICES=''` (set in the first cell: the V39co CPU path, LB 0.384), only this child
sees the GPU. The commit run requires CUDA; the scoring rerun may predict on CPU (same trees, max abs 1e-6), but any other zoo failure
stops the notebook in both runs: a silent fallback to the V39co lists would be read as a zoo result on the leaderboard."""

CODE10C = r'''# Stage 10c (V39cp): zoo reranker Z3/A2 over ALL candidates. Scores only, in a child process on CUDA; the composition runs in Stage 11.
import os, subprocess, hashlib, time
ZOO_OK, ZOO, ZOO_ORDER, ZOO_KEYS = bool(CFG.get('zoo_on', False)), {}, {}, {}
def _zoo_fail(e):
    global ZOO_OK
    ZOO_OK = False; ZOO['error'] = f'{type(e).__name__}: {str(e)[:400]}'
    print(json.dumps({'zoo_error': ZOO['error'], 'rerun': IS_RERUN}))
    raise RuntimeError('zoo Stage 10c failed (commit and rerun alike: a silent V39co fallback would be read as a zoo LB result): ' + ZOO['error']) from None
def zoo_compose(by_mid):
    """Stage 11, right after finalize (by_mid: molecule_id -> [(smiles, cand_key)] in rank order). Per molecule with zoo scores:
    rank 1 = the production rank 1 when CFG zoo_lock_rank1 (else the zoo decides rank 1 too); every other position takes the next key in
    zoo order (CFG zoo_mixfilter: SMILES with '.' skipped), except production entries the zoo did not score (not in the Stage-5 dump),
    which keep their production position. Keys no longer in CTX.candidates are never brought
    back. SMILES: the production isomer for keys the production list has, else the output_smiles of the restored dump row."""
    _ck = (CTX.candidates.select(pl.col('molecule_id').cast(pl.Utf8), pl.col('cand_key').cast(pl.Utf8)).unique()
           .group_by('molecule_id').agg(pl.col('cand_key')))
    CK = {m: set(k) for m, k in _ck.iter_rows()}
    lock, mixf = bool(CFG.get('zoo_lock_rank1', True)), bool(CFG.get('zoo_mixfilter', False))
    st = dict(molecules=0, applied=0, lock_rank1=lock, mixfilter=mixf, lists_changed=0, top1_changed=0, unscored_kept_in_place=0,
              promoted_from_outside_production=0, zoo_keys_not_in_ctx=0, mixtures_skipped=0, len_production_sum=0, len_new_sum=0,
              mean_overlap_with_production=None)
    out, ov = {}, []
    for mid, lst in by_mid.items():
        st['molecules'] += 1
        prod = [(s, k) for s, k in lst if s and k]
        order = ZOO_ORDER.get(str(mid)) if ZOO_OK else None
        if not prod or not order:
            out[mid] = lst; continue
        scored, allowed = ZOO_KEYS[str(mid)], CK.get(str(mid), set())
        iso = {k: s for s, k in prod}
        fixed = {i: prod[i] for i in range(1 if lock else 0, len(prod)) if prod[i][1] not in scored}
        if lock:
            fixed[0] = prod[0]
        used = {p[1] for p in fixed.values()}
        stream = []
        for k, s in order:
            if k in used:
                continue
            if k not in allowed:
                st['zoo_keys_not_in_ctx'] += 1; continue
            sm = iso.get(k, s)
            if mixf and '.' in sm:
                st['mixtures_skipped'] += 1; continue
            stream.append((sm, k))
        new, j = [], 0
        for i in range(25):
            if i in fixed:
                new.append(fixed[i])
            elif j < len(stream):
                new.append(stream[j]); j += 1
        if not new:
            out[mid] = lst; continue
        nk = [k for _, k in new]
        assert len(nk) == len(set(nk)) <= 25 and (not lock or nk[0] == prod[0][1]), f'zoo_compose contract violated for {mid}'
        st['top1_changed'] += int(nk[0] != prod[0][1])
        pk = {k for _, k in prod}
        st['applied'] += 1; st['lists_changed'] += int(nk != [k for _, k in prod]); st['unscored_kept_in_place'] += len(fixed)
        st['promoted_from_outside_production'] += len(set(nk) - pk); st['len_production_sum'] += len(prod); st['len_new_sum'] += len(new)
        ov.append(len(set(nk) & pk) / max(1, len(pk)))
        out[mid] = new
    st['mean_overlap_with_production'] = round(sum(ov) / len(ov), 4) if ov else None
    return out, st
if ZOO_OK:
    try:
        _t10c = time.monotonic()
        _zspecs = [p for p in sorted(INPUT.rglob('zoo_spec.json')) if (p.parent / 'zoo_stage10c.py').is_file()]
        assert len(_zspecs) == 1, f'zoo: expected exactly one mounted zoo_spec.json, found {[str(p) for p in _zspecs]}'
        _zdir = _zspecs[0].parent; ZOO_SPEC = json.loads(_zspecs[0].read_text())
        _zsha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        _bad = sorted(n for n, h in ZOO_SPEC['files_sha256'].items() if _zsha(_zdir / n) != h)
        assert not _bad, f'zoo: sha256 mismatch {_bad}'
        _zcode = PROJECT / 'zoo10c'; _zcode.mkdir(exist_ok=True)
        for _n in ('zoo_stage10c.py', 'feature_factory_500.py', 'e5_contract.py'):
            (_zcode / _n).write_bytes((_zdir / _n).read_bytes())
        _xgb_dir = PROJECT / 'xgb300cuda'
        if not (_xgb_dir / 'xgboost').is_dir():
            subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--quiet', '--target', str(_xgb_dir),
                            str(_zdir / ZOO_SPEC['wheel'])], check=True)
        try:
            _smi = subprocess.run(['nvidia-smi', '-L'], capture_output=True, text=True, timeout=60); ZOO['nvidia_smi'] = (_smi.stdout or _smi.stderr).strip()[:300]
        except Exception as _e_smi:
            ZOO['nvidia_smi'] = f'unavailable: {type(_e_smi).__name__}'
        _cfgz = {'dump': str(WORK / 'e5_dump.parquet'), 'test': str(TEST), 'code_dir': str(_zcode),
                 'models': [str(_zdir / m) for m in ZOO_SPEC['models']], 'features': str(_zdir / ZOO_SPEC['features']),
                 'out': str(WORK / 'zoo'), 'device': CFG.get('zoo_device', 'cuda'), 'allow_cpu': bool(IS_RERUN) or CFG.get('zoo_device') == 'cpu', 'workers': os.cpu_count() or 4,
                 'chunk_molecules': int(CFG.get('zoo_chunk_molecules', 40))}
        (PROJECT / 'zoo10c_config.json').write_text(json.dumps(_cfgz, indent=1))
        _env = dict(os.environ, CUDA_VISIBLE_DEVICES=ZOO_CHILD_CVD,
                    PYTHONPATH=os.pathsep.join([str(_xgb_dir), str(_zcode)] + [p for p in sys.path if p and 'xgboost300' not in p]))
        _r = subprocess.run([sys.executable, str(_zcode / 'zoo_stage10c.py'), str(PROJECT / 'zoo10c_config.json')],
                            capture_output=True, text=True, env=_env, timeout=int(CFG.get('zoo_timeout_s', 10800)))
        print(_r.stdout[-6000:])
        if _r.returncode != 0:
            raise RuntimeError(f'zoo child exit {_r.returncode}: ' + _r.stderr[-1500:].replace('Traceback', 'Trace-back'))
        ZOO['child'] = json.loads((WORK / 'zoo' / 'zoo_report.json').read_text())
        _Z = pl.read_parquet(WORK / 'zoo' / 'zoo_scores.parquet').sort(['molecule_id', 'zoo_rank'])
        for (_m,), _g in _Z.group_by(['molecule_id'], maintain_order=True):
            _s = [(k, o if isinstance(o, str) and o.strip() else c)
                  for k, o, c in zip(_g['cand_key'].to_list(), _g['output_smiles'].to_list(), _g['cand_smiles'].to_list())]
            ZOO_ORDER[str(_m)] = _s; ZOO_KEYS[str(_m)] = {k for k, _ in _s}
        ZOO.update(molecules=len(ZOO_ORDER), rows=_Z.height, seconds=round(time.monotonic() - _t10c, 1), loaded_sha256=ZOO_SPEC['files_sha256'])
        CTX.stage_timings['10c_zoo'] = ZOO['seconds']
        print(json.dumps({'stage': '10c_zoo_scored', 'molecules': ZOO['molecules'], 'rows': ZOO['rows'], 'device': ZOO['child'].get('device'),
                          'device_after_predict': ZOO['child'].get('device_after_predict'), 'xgboost': ZOO['child']['versions'].get('xgboost'),
                          'cpu_vs_gpu_max_abs': ZOO['child'].get('cpu_vs_gpu_max_abs_first_chunk'), 'nvidia_smi': ZOO.get('nvidia_smi'),
                          'zoo_top1_equals_e5_top1': ZOO['child'].get('zoo_top1_equals_e5_top1'), 'seconds': ZOO['seconds']}))
    except Exception as _e:
        _zoo_fail(_e)
'''

MD1Z = '''## Stage 1z — Zoo GPU-preflight (V39cp): snel falen
Controleert de gemounte zoo-dataset (sha256), installeert het xgboost-3.0.0-CUDA-wiel en voorspelt 2.000 synthetische rijen op CUDA in een kindproces, met dezelfde omgeving als Stage 10c. Een fout stopt de commit hier, binnen minuten in plaats van na Stage 5. In de scoringsrerun wordt een fout alleen vastgelegd; Stage 10c beslist dan.
'''

CODE1Z = r'''# Stage 1z (V39cp): zoo GPU preflight, fail fast (commit run). Same child environment as Stage 10c; Stages 1-11 keep CUDA hidden.
ZOO_PRE = {'on': bool(CFG.get('zoo_on'))}
_ZOO_PROBE = """
import json, sys, time
import numpy as np, polars, rdkit, xgboost as xgb
import zoo_stage10c as Z, feature_factory_500, e5_contract
spec, d, dev_req = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
assert xgb.__version__ == '3.0.0', ('xgboost', xgb.__version__)
assert rdkit.__version__ == '2026.03.3', ('rdkit', rdkit.__version__)
feats = json.load(open(d + '/' + spec['features']))['A2']
paths = [d + '/' + m for m in spec['models']]
bs = Z.load_boosters(paths, dev_req)
assert all(b.num_features() == len(feats) == 524 for b in bs), [b.num_features() for b in bs]
X = np.random.default_rng(20261211).standard_normal((2000, len(feats))).astype(np.float32); X[::7, ::5] = np.nan
dm = xgb.DMatrix(X, missing=np.nan); t = time.monotonic()
g = np.mean([b.predict(dm) for b in bs], axis=0); tg = time.monotonic() - t
dev = Z.booster_device(bs[0])
assert dev_req != 'cuda' or 'cuda' in str(dev), ('device', dev)
c = np.mean([b.predict(dm) for b in Z.load_boosters(paths, 'cpu')], axis=0)
assert np.isfinite(g).all() and float(np.abs(g - c).max()) < 1e-3
print(json.dumps({'xgboost': xgb.__version__, 'device_after_predict': str(dev), 'rdkit': rdkit.__version__, 'polars': polars.__version__,
                  'models': len(bs), 'n_features': len(feats), 'cpu_vs_gpu_max_abs': float(np.abs(g - c).max()), 'gpu_predict_s': round(tg, 3)}))
"""
if ZOO_PRE['on']:
    _tz = time.monotonic()
    try:
        _zs = [p for p in sorted(INPUT.rglob('zoo_spec.json')) if (p.parent / 'zoo_stage10c.py').is_file()]
        assert len(_zs) == 1, f'zoo preflight: expected exactly one mounted zoo_spec.json, found {[str(p) for p in _zs]}'
        _zd = _zs[0].parent; _zspec = json.loads(_zs[0].read_text())
        _bad = sorted(n for n, h in _zspec['files_sha256'].items() if hashlib.sha256((_zd / n).read_bytes()).hexdigest() != h)
        assert not _bad, f'zoo preflight: sha256 mismatch {_bad}'
        _zc = PROJECT / 'zoo10c'; _zc.mkdir(parents=True, exist_ok=True)
        for _n in ('zoo_stage10c.py', 'feature_factory_500.py', 'e5_contract.py'):
            (_zc / _n).write_bytes((_zd / _n).read_bytes())
        _xd = PROJECT / 'xgb300cuda'
        if not (_xd / 'xgboost').is_dir():
            subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--quiet', '--target', str(_xd), str(_zd / _zspec['wheel'])], check=True)
        _envz = dict(os.environ, CUDA_VISIBLE_DEVICES=ZOO_CHILD_CVD,
                     PYTHONPATH=os.pathsep.join([str(_xd), str(_zc)] + [p for p in sys.path if p and 'xgboost300' not in p]))
        _rz = subprocess.run([sys.executable, '-c', _ZOO_PROBE, str(_zs[0]), str(_zd), str(CFG.get('zoo_device', 'cuda'))], capture_output=True, text=True, env=_envz, timeout=900)
        if _rz.returncode != 0:
            raise RuntimeError(f'probe exit {_rz.returncode}: ' + _rz.stderr[-1500:].replace('Traceback', 'Trace-back'))
        ZOO_PRE.update(json.loads(_rz.stdout.strip().splitlines()[-1]), ok=True, cuda_visible_child=ZOO_CHILD_CVD, seconds=round(time.monotonic() - _tz, 1))
    except Exception as _e:
        ZOO_PRE.update(ok=False, error=f'{type(_e).__name__}: {_e}'[:1800].replace('Traceback', 'Trace-back'))
        print(json.dumps({'stage': '1z_zoo_preflight', **ZOO_PRE, 'rerun': IS_RERUN}))
        if not IS_RERUN:
            raise RuntimeError('zoo preflight failed in the commit run: ' + ZOO_PRE['error']) from None
    if ZOO_PRE.get('ok'):
        print(json.dumps({'stage': '1z_zoo_preflight', **ZOO_PRE, 'pandas_imported': 'pandas' in sys.modules}))
'''

COMPOSE11 = '''
# V39cp Stage 10c composition (see Stage 10c): rank 1 locked, zoo order for the rest; counters into _fin (export line + audit)
if ZOO_OK:
    _by_mid, _fin['zoo_compose'] = zoo_compose(_by_mid)
    print(json.dumps({'stage': '11_zoo_compose', **_fin['zoo_compose']}))
_fin['zoo'] = {'applied': bool(ZOO_OK), **{k: v for k, v in ZOO.items() if k != 'loaded_sha256'}}
'''


def sha(b):
    return hashlib.sha256(b).hexdigest()


def src(cell):
    return ''.join(cell.get('source', ''))


def set_src(cell, text):
    cell['source'] = text.splitlines(keepends=True)
    if cell.get('cell_type') == 'code':
        cell['outputs'] = []; cell['execution_count'] = None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--base', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--zoo-evidence', required=True); ap.add_argument('--registry-path', required=True)
    ap.add_argument('--variant', choices=sorted(VARIANTS), default='locked')
    ap.add_argument('--device', choices=['cuda', 'cpu'], default='cuda')   # cpu: Kaggle weekly GPU quota exhausted on 11-12 (push refused)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    global SLUG, LABEL, LOCK, MIXF
    SLUG, LABEL, LOCK, MIXF = VARIANTS[a.variant]
    nbp = next(a.base.glob('*.ipynb')); base_bytes = nbp.read_bytes(); nb = json.loads(base_bytes)
    meta = json.loads((a.base / 'kernel-metadata.json').read_text())
    cells = nb['cells']
    # 1. header + CFG
    assert '**V39co' in src(cells[0]) and src(cells[2]).startswith('## Stage 1'), 'unexpected base layout'
    md0 = MD0.replace('V39cp (claude', LABEL.split('-')[0] + ' (claude')
    if not LOCK:
        md0 = md0.replace('Rang 1 blijft de productierang 1; de rest volgt de zoo-volgorde', 'Variant: rang 1 VRIJ, de zoo bepaalt ook rang 1 (Z1: A2_unlocked +0,0625 op klasse 2/3); de rest volgt de zoo-volgorde')
    if MIXF:
        md0 = md0.replace('Rang 1 blijft de productierang 1;', 'Variant: mengselfilter (SMILES met \'.\' niet in de zoo-stroom); rang 1 blijft de productierang 1;')
    set_src(cells[0], md0 + src(cells[0]))
    c1 = src(cells[1])
    assert c1.count("'candidate': 'V39co-RiskOn-NoL2-K1500'") == 1 and c1.count("'full_limit_commit': 12,") == 1
    c1 = c1.replace("'candidate': 'V39co-RiskOn-NoL2-K1500'", f"'candidate': '{LABEL}'")
    imp = 'import hashlib, json, os, subprocess, sys, time\n'
    assert c1.count(imp) == 1
    c1 = c1.replace(imp, imp + "ZOO_CHILD_CVD = os.environ.get('CUDA_VISIBLE_DEVICES') or '0'   # V39cp: the GPU belongs to the Stage 10c child only\n"
                    "os.environ['CUDA_VISIBLE_DEVICES'] = ''   # V39cp: Stages 1-11 see no GPU = the V39co CPU path (LB 0.384), so the probe isolates the zoo\n", 1)
    c1 = c1.replace("'full_limit_commit': 12,", "'full_limit_commit': 0,\n 'zoo_on': True,\n 'zoo_chunk_molecules': 40,\n 'zoo_timeout_s': 10800,\n"
                    f" 'zoo_lock_rank1': {LOCK},\n 'zoo_mixfilter': {MIXF},\n 'zoo_device': '{a.device}',")
    set_src(cells[1], c1)
    # 2. registry + reference list (metadata order, as submit_own computes them)
    new_meta = copy.deepcopy(meta)
    if a.device == 'cuda':
        new_meta.update(id=f'develuse/{SLUG}', title=SLUG, code_file=f'{SLUG}.ipynb', enable_gpu=True, enable_internet=False,
                        docker_image=None, machine_shape='NvidiaTeslaT4')   # as the GPU kernels that ran (v39bc/bd/be fastv5-gpu); the base pin is a CPU-run image
    else:   # CPU: keep the V39co image pin, so Stages 1-11 run in the exact V39co environment
        new_meta.update(id=f'develuse/{SLUG}', title=SLUG, code_file=f'{SLUG}.ipynb', enable_gpu=False, enable_internet=False)
    new_meta.pop('id_no', None)   # the base id_no is V39co's numeric kernel id: kaggle push would send it as request.id and version V39co itself
    assert 'id_no' not in new_meta and new_meta['id'] == f'develuse/{SLUG}'
    assert ZOO_DS not in new_meta['dataset_sources']
    new_meta['dataset_sources'] = new_meta['dataset_sources'] + [ZOO_DS]
    new_meta['keywords'] = sorted(set(new_meta.get('keywords', [])) | {'casmi26', 'zoo'})
    refs = new_meta['dataset_sources'] + new_meta['kernel_sources'] + ['competition:' + c for c in new_meta['competition_sources']]
    c5 = src(cells[5]); lines = c5.split('\n')
    ri = [i for i, l in enumerate(lines) if l.startswith('source_registry = {')]; assert len(ri) == 1
    reg = json.loads(lines[ri[0]][len('source_registry = '):])
    deps = ['competition:enveda-CASMI26-molecule-id-mass-spectra'] + [d for d in (
        'develuse/casmi26-library-asset', 'develuse/casmi26-library-asset-all', 'develuse/casmi26-own-pubchem', 'develuse/casmi26-np-expansion-full',
        'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-fpnet-v7-node2-a5000-20261128') if d in reg]
    reg[ZOO_DS] = {'dependencies': deps, 'evidence': a.zoo_evidence, 'nist_status': 'excluded_by_documented_lineage'}
    lines[ri[0]] = 'source_registry = ' + json.dumps(reg)
    c5 = '\n'.join(lines)
    m = re.search(r"source_policy_report = sp\.validate_sources\((\[[^\]]*\])", c5); assert m
    old = json.loads(m.group(1).replace("'", '"'))
    assert set(old) | {ZOO_DS} == set(refs), (sorted(set(refs) ^ (set(old) | {ZOO_DS})))
    c5 = c5.replace(m.group(1), json.dumps(refs).replace('"', "'"))
    set_src(cells[5], c5)
    # 2b. Stage 1z GPU preflight right after the RDKit/assets block (cell 3), before the Stage 2 markdown
    assert src(cells[3]).startswith('# Block 1: offline software') and src(cells[4]).startswith('## Stage 2'), 'unexpected base layout (1z)'
    md1z = {'cell_type': 'markdown', 'metadata': {}, 'source': []}; set_src(md1z, MD1Z)
    code1z = {'cell_type': 'code', 'metadata': {}, 'source': [], 'outputs': [], 'execution_count': None}; set_src(code1z, CODE1Z)
    cells[4:4] = [md1z, code1z]
    # 3. Stage 10c before the Stage 11 markdown
    i11 = [i for i, c in enumerate(cells) if c['cell_type'] == 'markdown' and src(c).startswith('## Stage 11')]; assert len(i11) == 1
    md = {'cell_type': 'markdown', 'metadata': {}, 'source': []}; set_src(md, MD10C)
    code = {'cell_type': 'code', 'metadata': {}, 'source': [], 'outputs': [], 'execution_count': None}; set_src(code, CODE10C)
    cells[i11[0]:i11[0]] = [md, code]
    # 4. Stage 11 composition right after finalize
    c11 = cells[i11[0] + 3]; s11 = src(c11)
    anchor = 'tail_diversity_slots_15_25=CFG["tail_diversity_slots_15_25"],\n)\n'
    assert s11.startswith('import csv\n_by_mid, _fin = CTX.finalize_cascade_and_late_dedup(') and s11.count(anchor) == 1
    set_src(c11, s11.replace(anchor, anchor + COMPOSE11, 1))
    for c in cells:
        if c['cell_type'] == 'code':
            c['outputs'] = []; c['execution_count'] = None
    out_nb = (json.dumps(nb, indent=1, ensure_ascii=False) + '\n').encode()
    assert b'import pandas' not in out_nb and b'from pandas' not in out_nb
    (a.out / f'{SLUG}.ipynb').write_bytes(out_nb)
    (a.out / 'kernel-metadata.json').write_text(json.dumps(new_meta, indent=1) + '\n')
    reg_bytes = (json.dumps(reg, indent=2, sort_keys=True) + '\n').encode(); (a.out / 'source_registry.json').write_bytes(reg_bytes)
    manifest = {'generated_notebook_sha256': sha(out_nb), 'registry_sha256': sha(reg_bytes), 'registry_path': a.registry_path,
                'builder_agent': 'claude', 'builder_session': '0440f7', 'label': LABEL, 'kernel': new_meta['id'], 'variant': a.variant, 'zoo_device': a.device,
                'base': {'kernel': meta['id'], 'notebook': nbp.name, 'sha256': sha(base_bytes), 'public_lb': 0.384, 'submission': 59674354},
                'changes': ['CFG candidate label, full_limit_commit 12 -> 0, zoo_on/zoo_chunk_molecules/zoo_timeout_s', "first cell: CUDA_VISIBLE_DEVICES='' for Stages 1-11 (V39co CPU path), original value kept for the Stage 10c child",
                            f'source registry + reference list: {ZOO_DS}', 'Stage 1z GPU preflight (markdown + code) after the assets block: fail fast in the commit run', 'Stage 10c markdown + code before Stage 11',
                            'Stage 11: zoo_compose right after finalize_cascade_and_late_dedup', ('kernel-metadata: slug, enable_gpu true, zoo dataset; docker_image pin of the CPU run (kaggle-private-byod fc720c15) removed, machine_shape NvidiaTeslaT4 (as the GPU kernels v39bc/bd/be)' if a.device == 'cuda' else 'kernel-metadata: slug, CPU kernel (Kaggle weekly GPU quota exhausted 11-12), V39co docker image pin kept, zoo dataset; zoo predict on CPU (CPU vs GPU max abs 7e-7 on node2)')],
                'make_v39cp_sha256': sha(Path(__file__).read_bytes()), 'built_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
    (a.out / 'build_manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
    print(json.dumps({'notebook_sha256': manifest['generated_notebook_sha256'], 'registry_sha256': manifest['registry_sha256'], 'cells': len(cells),
                      'refs': len(refs), 'zoo_deps': deps}))


if __name__ == '__main__':
    main()
