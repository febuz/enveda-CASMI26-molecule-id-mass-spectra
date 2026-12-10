"""V39cd/V39ce tail: V39ag clean top-100 reranker as the LAST ranking step of the 5mart notebooks (Claude, 10-12-2026).

Definition source: experiments/v39ag_gpu_top100_20261208/PREREG_V39AG.md and build_v39ag.py. The port is SPEC-DRIVEN (main
session 10-12): base features, exclude list, interaction base, fx_names, keep_idx, kept, ensemble members, nfold, k and rrf_w
are read from the mounted dataset's spec.json; the fold models are found by the V39ag filename pattern {member}_f{k}.{json|cbm|txt};
fx.py must match spec['fx_sha256']. Swapping in a retrained variant (e.g. pop_e1/coconut excluded) is a dataset change, not a
code change; every loaded file's sha256 is written to the audit.

Composition (Stage 11, right after finalize_cascade_and_late_dedup, on the final production order; main session 10-12):
  1. library shield: lib_max = the largest e5_dump `dmax` (max library spectral similarity, the quantity behind the driver's
     library_lock) over the dump rows of the production rank-1 cand_key; lib_max >= CFG['lib_shield_tau'] (0.80) keeps the
     production list unchanged (shadow counts log what V39ag would have changed);
  2. V39ag fused: production rank 1 locked, ranks 2-25 in V39ag order over its window (top-k by `baseline` + the dump-`prod`
     rank-1 row, the V39ag notebook cut); spec rrf_w None = model order (pre-registered), else the V39ag notebook's RRF;
  3. candidates outside the window follow in production order;
  4. grok28 hook (CFG grok28_on, default False): per-candidate scores from a parquet, fused into ranks 2+ by RRF. Not active.
E1U is out (main session 10-12: pop_e1 leak family, not a rank-1 gate, E1S-type LB regression risks).

Deviations (also in the README/receipt): CPU inference (prereg said GPU only); xgboost 3.0.0 from a shipped wheel in a private
--target dir; CatBoost evaluated in a child Python (catboost imports pandas unconditionally; the notebook process never imports
catboost or pandas; on child failure xgb+lgb only with a logged degraded flag); 5mart dump collapsed to one row per
(molecule_id, cand_key) = lowest ci (the driver keeps isomer rows); lock = the 5mart production rank 1 instead of the V39s dump
`prod`; prediction chunked by whole molecule groups (exact); library shield added (owner).
"""

# Shipping variant (main session 10-12): nopope1 = the nofix research run with EXCLUDE += pop_e1, coconut (63 base features).
V39AG_DATASET = 'develuse/casmi26-v39ag-nopope1-20261210'
V39AG_EVIDENCE = ('V39ag nopope1 rankers (XGBoost/CatBoost/LightGBM, 5 identity folds each; EXCLUDE = nofix + pop_e1 + coconut, 63 base '
                  'features) trained on the foldsafe e5full panels (develuse/casmi26-e5full-foldsafe, competition train.parquet); research '
                  'notebook sha256 87e55378 (= the run_a5000_nofix V39ag notebook + EXCLUDE pop_e1, coconut), node2 GPU1 run 10-12-2026, '
                  'spec sha256 20886800; FRESHDEV fused vs incumbent +0.0178 [0.0129, 0.0230]; no test data, no NIST, no third-party weights')
V39AG_DATASET_NOFIX = 'develuse/casmi26-v39ag-models'   # the original nofix models (spec d9713067), not mounted any more
RUNTIME_DATASET = 'develuse/casmi26-v39ag-runtime-20261210'
WHEEL = 'xgboost_cpu-3.0.0-py3-none-manylinux_2_28_x86_64.whl'
WHEEL_SHA = '54f80f521ad73f5b861d840ab8ddd8ea4855d582081646dbf8d7ed7fa89bc132'
EST_S = 900.0   # CPU cost estimate of Stage 10b for the time guard (see the build receipt for the smoke timings)


def registry(v39ag_dataset=V39AG_DATASET, v39ag_evidence=V39AG_EVIDENCE):
    return {
        v39ag_dataset: {'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra', 'develuse/casmi26-e5full-foldsafe'],
                        'evidence': v39ag_evidence, 'nist_status': 'excluded_by_documented_lineage'},
        RUNTIME_DATASET: {'dependencies': [],
                          'evidence': f'Runtime only: PyPI wheel {WHEEL} (XGBoost 3.0.0, Apache-2.0; sha256 {WHEEL_SHA}), the version that saved the V39ag xgb models; installed offline into a private --target dir. No data, no weights, no test data, no NIST.',
                          'nist_status': 'excluded_by_documented_lineage'},
    }


# --- time guard (first code cell, right after its imports) --------------------------------------------------------------
GUARD_OLD = 'import hashlib, json, os, subprocess, sys, time\n'
GUARD_NEW = GUARD_OLD + '''NB_T0 = time.monotonic()   # V39cd/V39ce wall-clock guard: notebook start
TIME_BUDGET_S, TIME_SKIPPED = 30600.0, {}   # 8.5 h of the 9 h Kaggle limit; optional stages are skipped, finalize always runs
def _time_ok(stage, est_cost_s):
    _el = time.monotonic() - NB_T0
    if _el + float(est_cost_s) > TIME_BUDGET_S:
        TIME_SKIPPED[stage] = {"elapsed_s": round(_el, 1), "est_cost_s": round(float(est_cost_s), 1)}
        print(json.dumps({"stage": stage, "skipped": "time_budget", "elapsed_s": round(_el, 1), "est_cost_s": round(float(est_cost_s), 1), "budget_s": TIME_BUDGET_S}))
        return False
    return True
'''
# Stage 8b estimate: 6.5 ms per candidate row on CPU (V39ca CPU kernel: 2942 s for 503k rows = 5.85 ms/row incl. l2tims scoring;
# +10% for the second scorer ltims on the shared fingerprints) + 300 s fixed. Safe ~1.1M rows -> ~7.45 ks; RiskOn ~1.2M -> ~8.1 ks.
GUARD_8B = 'if _time_ok("8b_l2tims_ltims", 0.0065 * CTX.candidates.height + 300.0):\n'
HUB_OLD, HUB_NEW = '    strict_fail_fast=True,\n', '    strict_fail_fast=("8b_l2tims_ltims" not in TIME_SKIPPED),   # V39cd/V39ce: only a time-guard skip of 8b may leave the hub empty\n'

MD = '''## Stage 10b — V39ag clean top-100 reranker (scores only; the composition runs in Stage 11 after finalize)
Pre-registered fused form (PREREG_V39AG.md, bus #2170): fold models (XGBoost / CatBoost / LightGBM) over each molecule's
top-100 by `baseline`, dump features only (no `pop`, `parent_pop`, `pc_*`). The mounted dataset decides the variant; its README
carries the lineage and FRESHDEV evidence (nopope1, without `pop_e1`/`coconut`: +0.0178 [0.0129, 0.0230]).
Spec-driven: features, expansion, kept columns, ensemble and folds come from the mounted `spec.json`; models by filename pattern.
In Stage 11, right after `finalize_cascade_and_late_dedup`: library shield (production rank 1 with `dmax` ≥
`CFG['lib_shield_tau']` keeps its list), otherwise the production rank 1 stays locked, ranks 2–25 follow the V39ag order over its
window, and candidates outside the window follow in production order. A `grok28` hook (CFG `grok28_on`, off) is inactive.
Every model feature must exist in the dump (hard assert, no zero fill). CPU inference; CatBoost runs in a child process because
it imports pandas, which never enters this notebook process.
'''

C1 = '''# Stage 10b (V39cd/V39ce): V39ag clean top-100 reranker. Scores only; the composition runs in Stage 11 after finalize.
V39AG_OK, V39AG, V39AG_ORDER = True, {}, {}
V39AG_EST_S = @EST_S@
def _v39ag_fail(e):
    global V39AG_OK
    V39AG_OK = False; V39AG['error'] = f'{type(e).__name__}: {str(e)[:400]}'
    print(json.dumps({'v39ag_error': V39AG['error'], 'rerun': IS_RERUN}))
    if not IS_RERUN:
        raise e
def tail_compose(by_mid):
    """Last ranking step, on the final production order (by_mid: molecule_id -> [(smiles, cand_key)] in rank order).
    1. Library shield: lib_max = the largest e5_dump `dmax` (max library spectral similarity, the quantity behind the driver's
       library_lock) over the dump rows of the production rank-1 cand_key; lib_max >= CFG['lib_shield_tau'] keeps the
       production list unchanged (shadow counts record what would have changed).
    2. Rank 1 = the production rank 1 (locked).
    3. Ranks 2-25 = V39ag order over its window, then candidates outside the window in production order (production order
       alone when V39ag is not available for the molecule).
    4. grok28 hook (CFG['grok28_on'], off by default): per-candidate scores (molecule_id, cand_key, grok28_score) from the first
       parquet matching CFG['grok28_glob'] in WORK, then INPUT; ranks 2+ re-sorted by 1/(3+r_base) + grok28_w/(3+r_grok)
       (r_base = position from step 3, r_grok = rank by grok28_score, unscored last); rank 1 stays."""
    tau = float(CFG['lib_shield_tau'])
    st = dict(molecules=0, lib_shield_tau=tau, lib_max_column='e5_dump.dmax (max over the rank-1 cand_key rows)', n_shielded=0,
              rank1_not_in_dump=0, v39ag_applied=0, top1_changed=0, lists_changed=0, n_reordered_2_25_sum=0,
              molecules_reordered_2_25=0, filled_from_production=0, window_keys_outside_production_top25=0,
              shadow_lists_changed=0, shadow_n_reordered_2_25_sum=0, shadow_molecules_reordered_2_25=0,
              shield_blocked_lists=0, shield_blocked_n_reordered_2_25_sum=0,
              grok28_on=bool(CFG.get('grok28_on', False)), grok28_molecules=0)
    g28, w28 = {}, float(CFG.get('grok28_w', 1.0))
    if st['grok28_on']:
        _gf = sorted(WORK.glob(CFG['grok28_glob'])) + sorted(INPUT.rglob(CFG['grok28_glob']))
        assert _gf, 'grok28_on but no parquet matches ' + CFG['grok28_glob']
        _G = (pl.read_parquet(_gf[0], columns=['molecule_id', 'cand_key', 'grok28_score'])
              .with_columns(pl.col('molecule_id').cast(pl.Utf8), pl.col('cand_key').cast(pl.Utf8), pl.col('grok28_score').cast(pl.Float64)))
        g28 = {(m, k): v for m, k, v in _G.iter_rows() if v is not None and np.isfinite(v)}
        st.update(grok28_file=str(_gf[0]), grok28_rows=_G.height, grok28_w=w28)
    r1 = [(str(m), str(l[0][1])) for m, l in by_mid.items() if l and l[0][1]]
    lib = (pl.read_parquet(WORK / 'e5_dump.parquet', columns=['molecule_id', 'cand_key', 'dmax'])
           .with_columns(pl.col('molecule_id').cast(pl.Utf8), pl.col('cand_key').cast(pl.Utf8), pl.col('dmax').cast(pl.Float64))
           .join(pl.DataFrame({'molecule_id': [m for m, _ in r1], 'cand_key': [k for _, k in r1]}, schema={'molecule_id': pl.Utf8, 'cand_key': pl.Utf8}),
                 on=['molecule_id', 'cand_key'], how='inner')
           .group_by(['molecule_id', 'cand_key']).agg(pl.col('dmax').max().alias('lib_max')))
    LIBMAX = {(m, k): (float(v) if v is not None and np.isfinite(v) else 0.0) for m, k, v in lib.iter_rows()}
    out, per = {}, []
    for mid, lst in by_mid.items():
        st['molecules'] += 1
        prod = [(s, k) for s, k in lst if s and k]
        if not prod:
            out[mid] = lst; continue
        lm = LIBMAX.get((str(mid), str(prod[0][1])))
        st['rank1_not_in_dump'] += int(lm is None); lm = 0.0 if lm is None else lm
        shielded = bool(lm >= tau)
        order = V39AG_ORDER.get(str(mid)) if V39AG_OK else None
        iso = {k: s for s, k in prod}   # the production isomer for every key the production list has
        base, seen = [], {prod[0][1]}
        for k, s in (order or []):
            if k and s and k not in seen:
                base.append((iso.get(k, s), k, 'w')); seen.add(k)
        for s, k in prod:
            if k not in seen:
                base.append((s, k, 'p')); seen.add(k)
        used28 = False
        if g28:
            gs = [g28.get((str(mid), k)) for _, k, _ in base]
            if any(v is not None for v in gs):
                rg = [0] * len(base)
                for j, i in enumerate(sorted(range(len(base)), key=lambda i: (gs[i] is None, -(gs[i] or 0.0)))):
                    rg[i] = j + 1 if gs[i] is not None else len(base) + 1
                sc = [1.0 / (4.0 + i) + w28 / (3.0 + rg[i]) for i in range(len(base))]
                base = [base[i] for i in sorted(range(len(base)), key=lambda i: -sc[i])]; used28 = True
        fused = [prod[0]] + [(s, k) for s, k, _ in base[:24]]
        outside = sum(1 for _, k, src in base[:24] if src == 'w' and k not in iso)
        filled = sum(1 for _, _, src in base[:24] if src == 'p') if order else 0
        n_re = sum(1 for i in range(1, 25) if (fused[i][1] if i < len(fused) else None) != (prod[i][1] if i < len(prod) else None))
        changed = [k for _, k in fused] != [k for _, k in prod]
        st['shadow_lists_changed'] += int(changed); st['shadow_n_reordered_2_25_sum'] += n_re; st['shadow_molecules_reordered_2_25'] += int(n_re > 0)
        if shielded:
            st['n_shielded'] += 1; st['shield_blocked_lists'] += int(changed); st['shield_blocked_n_reordered_2_25_sum'] += n_re
            out[mid] = lst
        else:
            st['v39ag_applied'] += int(bool(order)); st['lists_changed'] += int(changed)
            st['n_reordered_2_25_sum'] += n_re; st['molecules_reordered_2_25'] += int(n_re > 0)
            st['filled_from_production'] += filled; st['window_keys_outside_production_top25'] += outside; st['grok28_molecules'] += int(used28)
            out[mid] = fused
        st['top1_changed'] += int(out[mid][0] != lst[0])
        per.append({'molecule_id': str(mid), 'lib_max': round(lm, 5), 'shielded': shielded, 'v39ag': bool(order), 'grok28': used28,
                    'n_reordered_2_25': 0 if shielded else n_re, 'shadow_n_reordered_2_25': n_re, 'n_out': len(out[mid]), 'n_prod': len(prod)})
    assert st['top1_changed'] == 0, 'the production rank 1 must stay locked'
    (WORK / 'tail_compose_per_molecule.jsonl').write_text(''.join(json.dumps(r) + '\\n' for r in per), encoding='utf-8')
    st['v39ag_ok'] = bool(V39AG_OK)
    return out, st
if not _time_ok('10b_v39ag', V39AG_EST_S):
    V39AG_OK = False; V39AG['skipped'] = 'time_budget'
print(json.dumps({'stage': '10b_v39ag_start', 'v39ag_ok': V39AG_OK, 'lib_shield_tau': CFG['lib_shield_tau'], 'grok28_on': CFG.get('grok28_on', False),
                  'elapsed_s': round(time.monotonic() - NB_T0, 1)}))
'''.replace('@EST_S@', repr(EST_S))

C2 = '''_t10b = time.monotonic()
# Spec-driven: exactly one mounted V39ag spec.json (identified by its keys + an fx.py beside it); models by filename pattern
_SPEC_KEYS = {'k', 'base', 'interaction_base', 'fx_names', 'keep_idx', 'kept', 'ensemble', 'nfold', 'fx_sha256', 'rrf_w'}
_specs = []
for _p in sorted(INPUT.rglob('spec.json')):
    try:
        _j = json.loads(_p.read_text())
    except (ValueError, OSError, UnicodeDecodeError):
        continue
    if isinstance(_j, dict) and _SPEC_KEYS <= set(_j) and (_p.parent / 'fx.py').is_file():
        _specs.append(_p)
assert len(_specs) == 1, f'V39ag: expected exactly one mounted V39ag spec.json, found {[str(p) for p in _specs]}'
_vdir = _specs[0].parent
V39AG_SPEC = json.loads(_specs[0].read_text())
_B = V39AG_SPEC['base']
assert not [c for c in _B if c in ('pop', 'parent_pop') or c.startswith(('pc_', 'rep_'))], 'V39ag clean spec: no pop / parent_pop / pc_* / rep_*'
assert not set(_B) & set(V39AG_SPEC.get('exclude', [])), 'a base feature is on the spec exclude list'
assert [V39AG_SPEC['fx_names'][i] for i in V39AG_SPEC['keep_idx']] == V39AG_SPEC['kept']
_fx_bytes = (_vdir / 'fx.py').read_bytes()
assert hashlib.sha256(_fx_bytes).hexdigest() == V39AG_SPEC['fx_sha256'], 'fx.py sha256 differs from spec fx_sha256'
_EXT = lambda n: '.json' if n.startswith('xgb') else '.cbm' if n.startswith('cb') else '.txt'   # the V39ag file convention
_MF = {(n, k): _vdir / f'{n}_f{k}{_EXT(n)}' for n in V39AG_SPEC['ensemble'] for k in range(int(V39AG_SPEC['nfold']))}
_absent = [p.name for p in _MF.values() if not p.is_file()]
assert not _absent, f'V39ag fold models absent: {_absent}'
_sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
V39AG['loaded_sha256'] = {'spec.json': _sha(_specs[0]), 'fx.py': hashlib.sha256(_fx_bytes).hexdigest(), **{p.name: _sha(p) for p in _MF.values()}}
(PROJECT / 'v39ag_fx.py').write_bytes(_fx_bytes)
import importlib.util as _ilu
_fxs = _ilu.spec_from_file_location('v39ag_fx', PROJECT / 'v39ag_fx.py'); v39ag_fx = _ilu.module_from_spec(_fxs); _fxs.loader.exec_module(v39ag_fx)
assert v39ag_fx.self_test() == 'FX_SELF_TEST_OK'
_VM, _versions = {}, {}
if any(n.startswith('xgb') for n in V39AG_SPEC['ensemble']):
    # xgboost 3.0.0 = the version that saved the models; offline wheel into a private dir (Kaggle's own xgboost stays untouched)
    _whl = next(p for p in INPUT.rglob(@WHEEL@) if hashlib.sha256(p.read_bytes()).hexdigest() == @WHEEL_SHA@)
    if 'xgboost' not in sys.modules:
        _xdir = PROJECT / 'xgboost300'
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--quiet', '--target', str(_xdir), str(_whl)], check=True)
        sys.path.insert(0, str(_xdir))
    import xgboost as _vxgb
    assert _vxgb.__version__ == '3.0.0', 'V39ag xgb models need xgboost 3.0.0, got ' + _vxgb.__version__
    _versions['xgboost'] = _vxgb.__version__
if any(not n.startswith(('xgb', 'cb')) for n in V39AG_SPEC['ensemble']):
    import lightgbm as _vlgb
    _versions['lightgbm'] = _vlgb.__version__
# catboost imports pandas unconditionally (_catboost.pyx): it never enters this process (zero-pandas guard + export assert);
# CatBoost fold models are evaluated in a child Python (same interpreter and site-packages) on .npy chunk matrices (C4).
_CB_OK = True
if any(n.startswith('cb') for n in V39AG_SPEC['ensemble']):
    _cbp = subprocess.run([sys.executable, '-c', 'import catboost, json; print(json.dumps({"catboost": catboost.__version__}))'],
                          capture_output=True, text=True, timeout=600)
    _CB_OK = _cbp.returncode == 0
    _versions['catboost'] = (json.loads(_cbp.stdout.strip().splitlines()[-1])['catboost'] + ' (child process)') if _CB_OK else 'unavailable: ' + _cbp.stderr[-300:]
for (_n, _k), _p in _MF.items():
    if _n.startswith('xgb'):
        _m = _vxgb.XGBRanker(); _m.load_model(str(_p)); _VM[(_n, _k)] = _m   # predict(): stored best iteration, as in V39ag
    elif _n.startswith('cb'):
        _VM[(_n, _k)] = str(_p)
    else:
        _VM[(_n, _k)] = _vlgb.Booster(model_file=str(_p))
V39AG.update(models_dir=str(_vdir), spec_sha256=V39AG['loaded_sha256']['spec.json'], k=V39AG_SPEC['k'], base=len(_B),
             base_has_pop_e1='pop_e1' in _B, base_has_coconut='coconut' in _B, exclude=V39AG_SPEC.get('exclude'),
             kept=len(V39AG_SPEC['keep_idx']), ensemble=V39AG_SPEC['ensemble'], nfold=V39AG_SPEC['nfold'], rrf_w=V39AG_SPEC['rrf_w'],
             device='cpu', versions=_versions, catboost_child_ok=_CB_OK)
print(json.dumps({'stage': '10b_v39ag_models', **{k: V39AG[k] for k in ('models_dir', 'spec_sha256', 'base', 'base_has_pop_e1', 'base_has_coconut',
                                                                          'kept', 'ensemble', 'nfold', 'rrf_w', 'versions')}}))
'''.replace('@WHEEL@', repr(WHEEL)).replace('@WHEEL_SHA@', repr(WHEEL_SHA))

C3 = '''# Dump -> one row per (molecule, cand_key) -> presence assert -> parity log -> the V39ag cut (top-k by baseline + prod rank 1)
_BASE, _K = V39AG_SPEC['base'], int(V39AG_SPEC['k'])
_dump = WORK / 'e5_dump.parquet'
_need = ['molecule_id', 'ci', 'cand_key', 'output_smiles', 'baseline', 'prod'] + [c for c in _BASE if c not in ('baseline', 'prod')]
_miss = [c for c in _need if c not in pl.read_parquet_schema(_dump)]
assert not _miss, f'V39ag: absent from the dump, refusing to zero-fill: {_miss}'
_D = pl.read_parquet(_dump, columns=_need).with_columns(pl.col('molecule_id').cast(pl.Utf8))
_n_dump = _D.height
# The 5mart driver keeps isomer rows (dedup by key + SMILES); the panels and the V39s driver keep one row per key, the first
# inserted. Keep the lowest ci per (molecule_id, cand_key); filter keeps the dump order, so ordinal ties break as in V39ag.
_D = _D.filter(pl.col('ci') == pl.col('ci').min().over(['molecule_id', 'cand_key']))
assert _D.group_by(['molecule_id', 'cand_key']).len()['len'].max() == 1, 'duplicate (molecule_id, cand_key) rows after the collapse'
_par = {}
for _c in _BASE:
    _v = _D[_c].cast(pl.Float64).to_numpy(); _f = np.isfinite(_v)
    _par[_c] = dict(finite=round(float(_f.mean()), 4), q10_50_90=[round(float(x), 5) for x in np.percentile(_v[_f], [10, 50, 90])] if _f.any() else None,
                    constant=bool(_f.any() and np.nanmin(_v[_f]) == np.nanmax(_v[_f])))
_D = _D.with_columns(pl.col('baseline').rank('ordinal', descending=True).over('molecule_id').alias('_brank'),
                     pl.col('prod').rank('ordinal', descending=True).over('molecule_id').alias('_prank'))
_C = _D.filter((pl.col('_brank') <= _K) | (pl.col('_prank') == 1)).sort(['molecule_id', '_brank'])
_n_coll = _D.height; del _D
_G = _C.group_by('molecule_id', maintain_order=True).agg(pl.len().alias('n'))
_SIZES = _G['n'].to_numpy().astype(np.int64); _MIDS = [str(m) for m in _G['molecule_id'].to_list()]
V39AG.update(dump=dict(rows=_n_dump, rows_one_per_key=_n_coll, isomer_rows_collapsed=_n_dump - _n_coll, molecules=len(_MIDS)),
             cut=dict(rows=_C.height, prod_top1_outside_k=int(_C.filter(pl.col('_brank') > _K).height)), parity_log=_par)
print(json.dumps({'stage': '10b_v39ag_cut', **V39AG['dump'], **V39AG['cut'],
                  'constant_in_dump': [c for c, r in _par.items() if r['constant']], 'low_finite': [c for c, r in _par.items() if r['finite'] < 0.9]}))
'''

C4 = '''# fx expansion with the training spec + fold models, chunked by whole molecule groups (every block and z is group-wise: exact)
def _v39ag_zg(s, sizes):
    out, p = np.empty(len(s)), 0
    for n in sizes:
        v = s[p:p + n].astype(np.float64); sd = v.std(); out[p:p + n] = (v - v.mean()) / (sd if sd > 1e-12 else 1.0); p += n
    return out
_starts = np.concatenate([[0], np.cumsum(_SIZES)[:-1]]).astype(np.int64)
_ENS = list(V39AG_SPEC['ensemble']); _NF = int(V39AG_SPEC['nfold'])
_PRED = {n: np.empty(_C.height, np.float64) for n in _ENS}
_xkdir = PROJECT / 'v39ag_xk'; _xkdir.mkdir(exist_ok=True)
_CH, _g0 = [], 0
while _g0 < len(_SIZES):
    _g1, _rows = _g0, 0
    while _g1 < len(_SIZES) and (_rows < 50000 or _g1 == _g0):
        _rows += int(_SIZES[_g1]); _g1 += 1
    _r0, _sz = int(_starts[_g0]), _SIZES[_g0:_g1]
    _Xb = np.nan_to_num(_C.slice(_r0, _rows).select(_BASE).to_numpy().astype(np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    _X, _names = v39ag_fx.expand(_Xb, _sz, _BASE, inter=V39AG_SPEC['interaction_base'])
    assert _names == V39AG_SPEC['fx_names'], 'expansion names differ from the training spec'
    _XK = np.ascontiguousarray(_X[:, V39AG_SPEC['keep_idx']]); del _X
    _xkf = _xkdir / f'xk_{len(_CH)}.npy'; np.save(_xkf, _XK)
    for _name in _ENS:
        if _name.startswith('cb'):
            continue
        _zs = []
        for _k in range(_NF):
            _p = np.asarray(_VM[(_name, _k)].predict(_XK), np.float64)
            assert _p.shape == (_rows,) and np.isfinite(_p).all(), (_name, _k)
            _zs.append(_v39ag_zg(_p, _sz))
        _PRED[_name][_r0:_r0 + _rows] = np.mean(_zs, 0)
    _CH.append((_r0, _rows, _g0, _g1, str(_xkf))); _g0 = _g1
_USED, _DEGRADED = [n for n in _ENS if not n.startswith('cb')], None
_CB = [n for n in _ENS if n.startswith('cb')]
if _CB and not _CB_OK:
    _DEGRADED = 'catboost unavailable in the child interpreter: ensemble without ' + ','.join(_CB)
elif _CB:
    (PROJECT / 'v39ag_cb').mkdir(exist_ok=True); _cbw = PROJECT / 'v39ag_cb' / 'v39ag_cb_worker.py'   # own dir: nothing can shadow its imports
    _cbw.write_text('import json, sys\\nimport numpy as np\\nfrom catboost import CatBoostRanker\\na = json.loads(sys.argv[1])\\n'
                    'for name, paths in a["models"].items():\\n    for k, mp in enumerate(paths):\\n        m = CatBoostRanker(); m.load_model(mp)\\n'
                    '        for ci, f in enumerate(a["chunks"]):\\n            np.save(a["out"] + f"/{name}_{ci}_f{k}.npy", np.asarray(m.predict(np.load(f)), np.float64))\\n'
                    'print(json.dumps({"cb_worker": "ok", "chunks": len(a["chunks"]), "models": sum(len(v) for v in a["models"].values())}))\\n')
    _tcb = time.monotonic()
    _cbr = subprocess.run([sys.executable, str(_cbw), json.dumps({'models': {n: [_VM[(n, k)] for k in range(_NF)] for n in _CB},
                                                                  'chunks': [c[4] for c in _CH], 'out': str(_xkdir)})],
                          capture_output=True, text=True, timeout=7200)
    V39AG['catboost_child'] = dict(returncode=_cbr.returncode, seconds=round(time.monotonic() - _tcb, 1), stdout=_cbr.stdout.strip()[-300:], stderr=_cbr.stderr.strip()[-600:])
    if _cbr.returncode != 0:
        _DEGRADED = f'catboost child exit {_cbr.returncode}: ensemble without ' + ','.join(_CB)
    else:
        for _name in _CB:
            for _ci, (_r0, _rows, _g0, _g1, _f) in enumerate(_CH):
                _zs = []
                for _k in range(_NF):
                    _p = np.load(_xkdir / f'{_name}_{_ci}_f{_k}.npy')
                    assert _p.shape == (_rows,) and np.isfinite(_p).all(), (_name, _ci, _k)
                    _zs.append(_v39ag_zg(_p, _SIZES[_g0:_g1]))
                _PRED[_name][_r0:_r0 + _rows] = np.mean(_zs, 0)
        _USED = list(_ENS)
if _DEGRADED:
    print(json.dumps({'stage': '10b_v39ag_degraded', 'degraded': _DEGRADED}))
_ens = np.mean([_PRED[n] for n in _ENS if n in _USED], 0)
_W = V39AG_SPEC['rrf_w']   # None = model order (the pre-registered fused variant); else the V39ag notebook's RRF with the dump prod rank
_keys, _smis, _prodv = _C['cand_key'].to_list(), _C['output_smiles'].to_list(), _C['prod'].to_numpy().astype(np.float64)
for _mid, _n, _s0 in zip(_MIDS, _SIZES.tolist(), _starts.tolist()):
    _m = _ens[_s0:_s0 + _n]
    if _W is None:
        _o = np.argsort(-_m, kind='mergesort')
    else:
        _rb = np.argsort(np.argsort(-_prodv[_s0:_s0 + _n], kind='mergesort'), kind='mergesort') + 1
        _rm = np.argsort(np.argsort(-_m, kind='mergesort'), kind='mergesort') + 1
        _o = np.argsort(-(1.0 / (3.0 + _rb) + float(_W) / (3.0 + _rm)), kind='mergesort')
    V39AG_ORDER[_mid] = [(_keys[_s0 + i], _smis[_s0 + i]) for i in _o.tolist()]
_top1_same = sum(1 for _mid, _s0 in zip(_MIDS, _starts.tolist()) if V39AG_ORDER[_mid][0][0] == _keys[_s0])
CTX.stage_timings['10b_v39ag'] = round(time.monotonic() - _t10b, 2)
V39AG.update(chunks=len(_CH), molecules_scored=len(V39AG_ORDER), ensemble_used=_USED, degraded=_DEGRADED,
             model_top1_equals_baseline_top1=_top1_same, seconds=CTX.stage_timings['10b_v39ag'], pandas_imported='pandas' in sys.modules)
assert V39AG['pandas_imported'] is False
del _C, _Xb, _XK
print(json.dumps({'stage': '10b_v39ag_scored', 'molecules': len(V39AG_ORDER), 'chunks': len(_CH), 'ensemble_used': _USED, 'degraded': _DEGRADED,
                  'model_top1_equals_baseline_top1': _top1_same, 'seconds': V39AG['seconds'], 'pandas_imported': V39AG['pandas_imported']}))
'''

FIN_OLD = '    tail_diversity_slots_15_25=CFG["tail_diversity_slots_15_25"],\n)\n'
FIN_NEW = FIN_OLD + '''# V39cd/V39ce: last ranking step on the final production order (library shield, V39ag ranks 2-25, rest in production order)
_by_mid_production = _by_mid
try:
    _by_mid, _fin["tail_compose"] = tail_compose(_by_mid_production)
except Exception as _e_tail:
    if not IS_RERUN:
        raise
    _by_mid, _fin["tail_compose"] = _by_mid_production, {"error": f"{type(_e_tail).__name__}: {str(_e_tail)[:300]}"}
print(json.dumps({"stage": "11_tail_compose", **_fin["tail_compose"]}))
'''
AUDIT_OLD = '    "finalize": _fin,\n'
AUDIT_NEW = AUDIT_OLD + ('    "v39ag": dict(V39AG, applied=bool(V39AG_OK)),\n'
                         '    "time_guard": {"budget_s": TIME_BUDGET_S, "skipped": TIME_SKIPPED, "elapsed_s": round(time.monotonic() - NB_T0, 1)},\n')


def guarded(body):
    """Run the body only while V39AG_OK; an exception sets V39AG_OK False and is re-raised unless IS_RERUN (V39ag pattern)."""
    ind = ''.join('        ' + ln if ln.strip() else ln for ln in body.strip('\n').splitlines(True))
    return 'if V39AG_OK:\n    try:\n' + ind + '\n    except Exception as _e:\n        _v39ag_fail(_e)\n'


def cells():
    """Notebook cells (markdown + code sources) for Stage 10b, in order."""
    return [('markdown', MD), ('code', C1), ('code', guarded(C2)), ('code', guarded(C3)), ('code', guarded(C4))]
