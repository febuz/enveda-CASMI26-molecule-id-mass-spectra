#!/usr/bin/env python3
"""5mart phase 4: build Finalist-1-Safe-5mart / Finalist-2-RiskOn-5mart from Safe-Max (Claude, 10-12-2026; plan 00_PLAN_5mart.md).

Exact-once edits on the Safe-Max notebook (sha256 d4296d3a..., = Safe v3 + PopW + A2/A4/A3/A8 + signed ppm):
  casmi_final  catalog-fp channel (all window rows scored by FPNet prob-Tanimoto, top --catalog-k enter E5, flagged
               catalog_vt with expansion=False: the R3 novel-hide artefact is not inherited); every PubChem window row keeps
               its cheap score and rank in /kaggle/working/pubchem_window_ranks.parquet (no row silently dropped);
               K2 = CFG pubchem_k2 (owner: full window + accelerations; z(fp)+1.0*z(pop) at K1500 retains as much as the
               full window in V5).
  _MODULAR_LIBS  + feature_factory_500.py (the notebook feature factory, identical to training).
  CFG          pubchem_k2, catalog_k, allow_precomputed_vt0 True, e6_alpha, label (+ RiskOn knobs from RC9-10 for riskon).
  Stage 5      CATVT resolution with sha256 assert, --catalog-vt/--catalog-k.
  Stage 5b     NEW cell: E6 = feature factory + own xgboost model (H2O-tuned, native artefact, xgboost-cpu 3.0.0 wheel shipped in
               the E6 dataset); blend alpha*z(E6) + (1-alpha)*z(E5) overwrites the e5_unbiased channel (leader + fusion).
  Stage 8b     explicit bundle selection (l2tims by name), one fingerprint pass shared by l2tims and ltims (byte-identical
               tb_features.py), ltims scored and written to ltims_score.parquet.
  Stage 9      hub joins ltims_score as a neural channel.
RiskOn: cells 0, 3 and the hub header markdown from RC9-10 (81655c48), its CFG knobs (forward_topk, vt0, tail diversity,
OWN_ONLY False), then the same 5mart edits. Usage:
  build_5mart.py --profile safe|riskon --max MAX.ipynb --rc RC9-10.ipynb --catalog-sha SHA --e6-sha SHA --e6-alpha A --out OUT.ipynb
"""
import argparse, ast, hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'finalist_ma_c104_20261209'))
from catalog_on_max import CF as CAT_CF   # args, load, lists, channel (expansion=False), report
from remove_limits import module_dicts, once, rewrite_dict, sha

MAX_SHA, RC_SHA = 'd4296d3afc3b8f95', '81655c4883ef5df3'
SIDE_OLD = "                    _c3_mask = w['pop'].fill_null(0.).to_numpy() <= 0;"
SIDE_NEW = ("                    pcwin.append(pl.DataFrame({'molecule_id': [str(mid)] * w.height, 'smiles': w['smiles'].to_list(), "
            "'cheap_score': np.asarray(sc, dtype=np.float64), 'cheap_rank': np.argsort(np.argsort(-np.asarray(sc, dtype=np.float64), kind='stable'), kind='stable') + 1, "
            "'window_rows': [int(w.height)] * w.height}))   # 5mart: every window row keeps its cheap score and rank\n" + SIDE_OLD)
FP_OLD = ("def fingerprints(smiles, features_path, nbits, workers=4):\n    uniq = sorted(set(smiles))\n"
          "    with Pool(workers, initializer=_init, initargs=(str(features_path),)) as p:\n"
          "        return dict(p.imap_unordered(_fp, [(s, nbits) for s in uniq], chunksize=256))")
FP_NEW = ("_FP_CACHE = {}\n\n\ndef fingerprints(smiles, features_path, nbits, workers=4):\n"
          "    \"\"\"5mart: one fingerprint pass per unique SMILES for scorers sharing a byte-identical features module (l2tims + ltims).\"\"\"\n"
          "    import hashlib as _h\n    cache = _FP_CACHE.setdefault((_h.sha256(Path(features_path).read_bytes()).hexdigest(), nbits), {})\n"
          "    uniq = sorted(set(smiles)); todo = [s for s in uniq if s not in cache]\n    if todo:\n"
          "        with Pool(workers, initializer=_init, initargs=(str(features_path),)) as p:\n"
          "            cache.update(dict(p.imap_unordered(_fp, [(s, nbits) for s in todo], chunksize=256)))\n"
          "    return {s: cache[s] for s in uniq}")
E6_CELL = '''# Stage 5b (5mart): E6 = notebook feature factory (500 runtime features, identical to training) + own xgboost ranker
# (H2O-GPU-tuned on fold-safe R3 panels, native artefact), blended with E5; the blend becomes the e5_unbiased channel.
_t5b = time.monotonic()
import subprocess as _sp
_E6 = next(p.parent for p in INPUT.rglob('e6_model.json'))
assert hashlib.file_digest((_E6 / 'e6_model.json').open('rb'), 'sha256').hexdigest() == CFG['e6_model_sha256'], 'e6_model.json sha256'
for _w in sorted(_E6.rglob('xgboost_cpu-*.whl')):
    _sp.run([sys.executable, '-m', 'pip', 'install', '--no-deps', '--no-index', '--quiet', str(_w)], check=True)
import xgboost as _xgb
_e6cfg = json.loads((_E6 / 'e6_features.json').read_text())
import feature_factory_500 as _ff
_e5f = pl.read_parquet(WORK / 'e5_dump.parquet')
_st6 = _ff.struct_table(_e5f['cand_smiles'].unique().drop_nulls().to_list(), 4)
_qt6 = _ff.query_table(_test_df)
_F6, _cat6 = _ff.build(_e5f, _st6, _qt6)
_X6 = _F6.select([pl.col(c).cast(pl.Float32) for c in _e6cfg['features']]).to_numpy()
_bst6 = _xgb.Booster(); _bst6.load_model(str(_E6 / 'e6_model.json'))
_s6 = _bst6.predict(_xgb.DMatrix(_X6))
_map6 = dict(zip(zip(_F6['molecule_id'].to_list(), _F6['ci'].to_list()), _s6.tolist()))
_v6 = np.array([_map6.get(k, np.nan) for k in zip(CTX.candidates['molecule_id'].to_list(), CTX.candidates['ci'].to_list())], dtype=np.float64)
_miss6 = int(np.isnan(_v6).sum()); _v6 = np.where(np.isnan(_v6), np.nanmin(_v6) if np.isfinite(_v6).any() else 0.0, _v6)
_z6 = smr.znorm_group(_v6, CTX.gsizes); _z5 = smr.znorm_group(CTX.candidates[_e5_col].to_numpy(), CTX.gsizes)
CTX.add_evidence_channel("e5_raw", _z5, z_normalize=False)
CTX.add_evidence_channel("e5_unbiased", CFG['e6_alpha'] * _z6 + (1.0 - CFG['e6_alpha']) * _z5, z_normalize=True)
CTX.stage_timings["5b_e6"] = round(time.monotonic() - _t5b, 2)
print(json.dumps({"stage": "5b_e6", "xgboost": _xgb.__version__, "features": len(_e6cfg['features']), "rows": int(len(_v6)), "missing": _miss6,
                  "alpha": CFG['e6_alpha'], "seconds": CTX.stage_timings["5b_e6"]}))
'''
LT_OLD = "_l2_bundle_dir = _l2_hits[0].parent"
LT_NEW = "_l2_bundle_dir = next(p.parent for p in _l2_hits if 'l2tims' in str(p))   # 5mart: explicit (ltims is mounted too)"
LT_CALL_OLD = '_l2_out_path = WORK / "l2tims_score.parquet"\n_l2_out.write_parquet(_l2_out_path)'
LT_CALL_NEW = (LT_CALL_OLD + '\n_lt_hits = [p for p in _l2_hits if "ltims" in str(p) and "l2tims" not in str(p)]   # 5mart: second own scorer, shared fingerprints\n'
               'if _lt_hits:\n    _lt_out = l2tims_stage.score_candidates(_l2_cands, _test_df, _lt_hits[0].parent, workers=4, device=_l2_dev,\n'
               '                                           smiles_col="canonical_isomeric_smiles", key_col="cand_key")\n'
               '    _lt_out.rename({"l2tims_score": "ltims_score"}).write_parquet(WORK / "ltims_score.parquet")\n'
               '    print(json.dumps({"stage": "8b_ltims", "rows": _lt_out.height, "finite_scores": int(_lt_out["l2tims_score"].is_finite().sum())}))')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--profile', choices=['safe', 'riskon'], required=True); ap.add_argument('--max', type=Path, required=True)
    ap.add_argument('--rc', type=Path, required=True); ap.add_argument('--catalog-sha', required=True); ap.add_argument('--e6-sha', required=True)
    ap.add_argument('--e6-alpha', type=float, required=True); ap.add_argument('--k2', type=int, default=1500); ap.add_argument('--catalog-k', type=int, default=1700)
    ap.add_argument('--factory', type=Path, default=HERE.parent / 'features500_20261210' / 'feature_factory_500.py'); ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    raw = a.max.read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith(MAX_SHA); nb = json.loads(raw.decode()); base_nb = json.loads(raw.decode())
    rc = json.loads(a.rc.read_bytes().decode()); assert hashlib.sha256(a.rc.read_bytes()).hexdigest().startswith(RC_SHA)
    src_of = lambda i: ''.join(nb['cells'][i]['source']); set_src = lambda i, s: nb['cells'][i].__setitem__('source', s.splitlines(keepends=True))
    find = lambda needle: next(i for i, c in enumerate(nb['cells']) if needle in ''.join(c['source']))
    label = 'Finalist-1-Safe-5mart' if a.profile == 'safe' else 'Finalist-2-RiskOn-5mart'
    rec = {'profile': a.profile, 'label': label, 'max_sha256': hashlib.sha256(raw).hexdigest(), 'k2': a.k2, 'catalog_k': a.catalog_k, 'e6_alpha': a.e6_alpha}
    # 1. embedded modules
    i7 = find('_BASE_MODULES = {'); s7 = src_of(i7); dicts = module_dicts(s7)
    base = ast.literal_eval(dicts['_BASE_MODULES'].value); libs = ast.literal_eval(dicts['_MODULAR_LIBS'].value); cf0 = base['casmi_final.py']; cf = cf0
    for what, old, new in CAT_CF:
        cf = once(cf, old, new, 'catalog ' + what)
    cf = once(cf, 'pc_noprob = []; ncat = []', 'pc_noprob = []; ncat = []; pcwin = []', 'pcwin list')
    cf = once(cf, SIDE_OLD, SIDE_NEW, 'pubchem window sidecar')
    cf = once(cf, "    report = {'status': 'passed',", "    if pcwin:\n        pl.concat(pcwin, how='vertical_relaxed').write_parquet(a.out/'pubchem_window_ranks.parquet')\n    report = {'status': 'passed',", 'sidecar write')
    compile(cf, 'casmi_final.py', 'exec'); base['casmi_final.py'] = cf
    fac = a.factory.read_text(); compile(fac, 'feature_factory_500.py', 'exec'); libs['feature_factory_500.py'] = fac
    for n in sorted(dicts, key=lambda k: -dicts[k].lineno):
        s7 = rewrite_dict(s7, dicts[n], n, base if n == '_BASE_MODULES' else libs)
    compile(s7, 'modules', 'exec'); set_src(i7, s7); rec['casmi_final'] = [sha(cf0), sha(cf)]; rec['feature_factory_sha256'] = sha(fac)
    # 2. CFG (RiskOn: start from the RC9-10 CFG cell, then the same 5mart edits)
    icfg = find("CFG = {'candidate':")
    s = ''.join(rc['cells'][icfg]['source']) if a.profile == 'riskon' else src_of(icfg)
    old_k2 = next(ln.strip() for ln in s.splitlines() if "'pubchem_k2':" in ln)
    s = once(s, old_k2, f"'pubchem_k2': {a.k2},\n 'catalog_k': {a.catalog_k},\n 'e6_alpha': {a.e6_alpha},\n 'e6_model_sha256': {a.e6_sha!r},", 'CFG k2/catalog/e6')
    old_pw = next(ln.strip() for ln in s.splitlines() if "'pubchem_popw':" in ln); s = once(s, old_pw, "'pubchem_popw': 1.0,", 'CFG popw')
    if "'allow_precomputed_vt0': False," in s:
        s = once(s, "'allow_precomputed_vt0': False,", "'allow_precomputed_vt0': True,", 'CFG vt0')
    old_label = s[s.index("CFG = {'candidate':"):].split(',', 1)[0]; s = once(s, old_label, f"CFG = {{'candidate': {label!r}", 'CFG label')
    compile(s, 'cfg', 'exec'); set_src(icfg, s)
    if a.profile == 'riskon':
        for i in (0, find('OWN_ONLY=')):
            nb['cells'][i] = json.loads(json.dumps(rc['cells'][i]))
        ihub_md = next(i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'markdown' and 'Multi-Neural Ensemble Hub' in ''.join(c['source']))
        nb['cells'][ihub_md] = json.loads(json.dumps(rc['cells'][ihub_md])); rec['riskon_cells_from_rc'] = [0, find('OWN_ONLY='), ihub_md]
    # 3. Stage 5: catalog dir + args
    i5 = find('_cf_args = [')
    s5 = once(src_of(i5), '_cf_args = [',
              "CATVT = next(p.parent for p in INPUT.rglob('catalog_subset.parquet'))\n"
              f"assert hashlib.file_digest((CATVT / 'catalog_subset.parquet').open('rb'), 'sha256').hexdigest() == {a.catalog_sha!r}, 'catalog_subset sha256'\n"
              "_cf_args = [\n    \"--catalog-vt\", str(CATVT), \"--catalog-k\", str(CFG['catalog_k']),", 'stage-5 catalog args')
    compile(s5, 'stage5', 'exec'); set_src(i5, s5)
    # 4. Stage 8b: shared fingerprints + ltims (the l2tims stage source is a string literal with a sha assert)
    i8 = find('_l2_stage_src = '); s8 = src_of(i8)
    node = next(n for n in ast.parse(s8).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == '_l2_stage_src')
    lsrc0 = node.value.value; lsrc = once(lsrc0, FP_OLD, FP_NEW, 'l2 fingerprint cache'); compile(lsrc, 'l2tims_stage.py', 'exec')
    lines = s8.split('\n'); lines[node.lineno - 1:node.end_lineno] = [f'_l2_stage_src = {lsrc!r}']; s8 = '\n'.join(lines)
    s8 = once(s8, hashlib.sha256(lsrc0.encode('utf-8')).hexdigest(), hashlib.sha256(lsrc.encode('utf-8')).hexdigest(), 'l2 stage sha')
    s8 = once(s8, LT_OLD, LT_NEW, 'l2 bundle selection'); s8 = once(s8, LT_CALL_OLD, LT_CALL_NEW, 'ltims call')
    compile(s8, 'stage8b', 'exec'); set_src(i8, s8); rec['l2tims_stage_sha256'] = [hashlib.sha256(lsrc0.encode()).hexdigest(), hashlib.sha256(lsrc.encode()).hexdigest()]
    # 5. Stage 9 hub: ltims channel
    i9 = find('_scorer_parquets = {}'); s9 = src_of(i9)
    s9 = once(s9, '    ("l2tims_score", "*l2tims*score*.parquet"),', '    ("l2tims_score", "*l2tims*score*.parquet"),\n    ("ltims_score", "*ltims_score*.parquet"),', 'hub pattern')
    s9 = once(s9, '"l2tims_score", "dreams_score", "mist_score", "jestr_score", "extlib_cos"]', '"l2tims_score", "ltims_score", "dreams_score", "mist_score", "jestr_score", "extlib_cos"]', 'hub cols')
    compile(s9, 'stage9', 'exec'); set_src(i9, s9)
    # 6. Stage 5b: E6 cell right after Stage 5
    compile(E6_CELL, 'stage5b', 'exec')
    nb['cells'].insert(i5 + 1, {'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': E6_CELL.splitlines(keepends=True)})
    rec['e6_cell_index'] = i5 + 1; rec['cells'] = len(nb['cells'])
    a.out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); rec['out_notebook_sha256'] = hashlib.sha256(a.out.read_bytes()).hexdigest()
    print(json.dumps(rec, indent=1))


if __name__ == '__main__':
    main()
