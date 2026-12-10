#!/usr/bin/env python3
"""5mart v2: build V39cd-Safe-5mart / V39ce-RiskOn-5mart from Safe-Max (Claude, 10-12-2026; PREREG_5MART.md amendment 1).

Exact-once edits on the Safe-Max notebook (sha256 d4296d3a..., = Safe v3 + PopW + A2/A4/A3/A8 + signed ppm):
  casmi_final  catalog-fp channel (all window rows scored by FPNet prob-Tanimoto, top --catalog-k enter E5, flagged
               catalog_vt with expansion=False: the R3 novel-hide artefact is not inherited); every PubChem window row keeps
               its cheap score and rank in /kaggle/working/pubchem_window_ranks.parquet (no row silently dropped);
               K2 = CFG pubchem_k2 (owner: full window + accelerations; z(fp)+1.0*z(pop) at K1500 retains as much as the
               full window in V5).
  CFG          pubchem_k2, catalog_k, allow_precomputed_vt0 True, tail_arms, lib_shield_tau 0.80, grok28 hook knobs (off), label
               (+ RiskOn knobs from RC9-10 for riskon);
               first code cell also gets the wall-clock time guard (NB_T0, TIME_BUDGET_S 30600 s, _time_ok).
  Stage 2      embedded source registry + in-notebook validate_sources list gain the new tail datasets.
  Stage 5      CATVT resolution with sha256 assert, --catalog-vt/--catalog-k.
  Stage 8b     explicit bundle selection (l2tims by name), one fingerprint pass shared by l2tims and ltims (byte-identical
               tb_features.py), ltims scored and written to ltims_score.parquet; whole stage under the time guard.
  Stage 9      hub joins ltims_score as a neural channel; strict fail-fast unless 8b was skipped by the time guard.
  Stage 10b    NEW cells (v39ag_port.py): V39ag clean top-100 reranker scores (spec d9713067, 15 fold models, CPU).
  Stage 11     tail composition right after finalize_cascade_and_late_dedup (library shield CFG lib_shield_tau 0.80 on the
               production rank 1's dmax; else production rank 1 locked, V39ag ranks 2-25, rest in production order; grok28 hook
               off) + audit fields. E1U is out (main session 10-12).
E6 (Stage 5b, feature factory + own xgboost) is removed (PREREG_5MART amendment 1: bus #2170 class-3 pop_e1 leak).
RiskOn: cells 0, 3 and the hub header markdown from RC9-10 (81655c48), its CFG knobs (forward_topk, vt0, tail diversity,
OWN_ONLY False), then the same 5mart edits. Usage:
  build_5mart.py --profile safe|riskon --max MAX.ipynb --rc RC9-10.ipynb --catalog-sha SHA [--v39ag-dataset SLUG --v39ag-evidence TXT]
                 --out OUT.ipynb --receipt R.json
"""
import argparse, ast, hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'finalist_ma_c104_20261209'))
sys.path.insert(0, str(HERE))
from catalog_on_max import CF as CAT_CF   # args, load, lists, channel (expansion=False), report
from remove_limits import module_dicts, once, rewrite_dict, sha
import v39ag_port as VP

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
LT_OLD = "_l2_bundle_dir = _l2_hits[0].parent"
LT_NEW = "_l2_bundle_dir = next(p.parent for p in _l2_hits if 'l2tims' in str(p))   # 5mart: explicit (ltims is mounted too)"
LT_CALL_OLD = '_l2_out_path = WORK / "l2tims_score.parquet"\n_l2_out.write_parquet(_l2_out_path)'
LT_CALL_NEW = (LT_CALL_OLD + '\n_lt_hits = [p for p in _l2_hits if "ltims" in str(p) and "l2tims" not in str(p)]   # 5mart: second own scorer, shared fingerprints\n'
               'if _lt_hits:\n    _lt_out = l2tims_stage.score_candidates(_l2_cands, _test_df, _lt_hits[0].parent, workers=4, device=_l2_dev,\n'
               '                                           smiles_col="canonical_isomeric_smiles", key_col="cand_key")\n'
               '    _lt_out.rename({"l2tims_score": "ltims_score"}).write_parquet(WORK / "ltims_score.parquet")\n'
               '    print(json.dumps({"stage": "8b_ltims", "rows": _lt_out.height, "finite_scores": int(_lt_out["l2tims_score"].is_finite().sum())}))')
REG_LIST_OLD = "'develuse/casmi26-tb-scorer-l2tims'], source_registry)"
LIB_SHIELD_TAU = 0.8   # owner 10-12 ("reduce noise"): production list kept when its rank 1 has e5_dump dmax >= tau (public 0.532 stack lib_shield_tau)


def csha(cell):
    return hashlib.sha256(''.join(cell['source']).encode('utf-8')).hexdigest()


def mk(kind, src):
    c = {'cell_type': kind, 'metadata': {}, 'source': src.splitlines(keepends=True)}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


def wrap_guard(src, head):
    """Indent a whole cell under `head` (an if-line); proven exact by comparing the statement ASTs."""
    body = ''.join('    ' + ln if ln.strip() else ln for ln in src.splitlines(True))
    out = head + body + ('' if body.endswith('\n') else '\n')
    old = [ast.dump(n, include_attributes=False) for n in ast.parse(src).body]
    new = [ast.dump(n, include_attributes=False) for n in ast.parse(out).body[0].body]
    assert old == new, 'time-guard wrap changed the cell semantics'
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--profile', choices=['safe', 'riskon'], required=True); ap.add_argument('--max', type=Path, required=True)
    ap.add_argument('--rc', type=Path, required=True); ap.add_argument('--catalog-sha', required=True)
    ap.add_argument('--k2', type=int, default=1500); ap.add_argument('--catalog-k', type=int, default=1700)
    ap.add_argument('--v39ag-dataset', default=VP.V39AG_DATASET); ap.add_argument('--v39ag-evidence', default=VP.V39AG_EVIDENCE)
    ap.add_argument('--out', type=Path, required=True); ap.add_argument('--receipt', type=Path, default=None)
    a = ap.parse_args()
    raw = a.max.read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith(MAX_SHA); nb = json.loads(raw.decode())
    base_cells = json.loads(raw.decode())['cells']
    rc = json.loads(a.rc.read_bytes().decode()); assert hashlib.sha256(a.rc.read_bytes()).hexdigest().startswith(RC_SHA)
    src_of = lambda i: ''.join(nb['cells'][i]['source']); set_src = lambda i, s: nb['cells'][i].__setitem__('source', s.splitlines(keepends=True))
    find = lambda needle: next(i for i, c in enumerate(nb['cells']) if needle in ''.join(c['source']))
    label = 'V39cd-Safe-5mart' if a.profile == 'safe' else 'V39ce-RiskOn-5mart'
    arms = ['v39ag']
    rec = {'profile': a.profile, 'label': label, 'tail_arms': arms, 'v39ag_dataset': a.v39ag_dataset, 'max_sha256': hashlib.sha256(raw).hexdigest(),
           'rc_sha256': hashlib.sha256(a.rc.read_bytes()).hexdigest(), 'k2': a.k2, 'catalog_k': a.catalog_k, 'cells_changed': {}}
    changed = rec['cells_changed']

    def note(i, what, before_src):
        changed[f'{i}:{what}'] = {'sha256_before': hashlib.sha256(before_src.encode('utf-8')).hexdigest(), 'sha256_after': csha(nb['cells'][i])}

    # 1. embedded modules (only _BASE_MODULES changes)
    i7 = find('_BASE_MODULES = {'); s7_0 = s7 = src_of(i7); dicts = module_dicts(s7)
    base = ast.literal_eval(dicts['_BASE_MODULES'].value); cf0 = base['casmi_final.py']; cf = cf0
    for what, old, new in CAT_CF:
        cf = once(cf, old, new, 'catalog ' + what)
    cf = once(cf, 'pc_noprob = []; ncat = []', 'pc_noprob = []; ncat = []; pcwin = []', 'pcwin list')
    cf = once(cf, SIDE_OLD, SIDE_NEW, 'pubchem window sidecar')
    cf = once(cf, "    report = {'status': 'passed',", "    if pcwin:\n        pl.concat(pcwin, how='vertical_relaxed').write_parquet(a.out/'pubchem_window_ranks.parquet')\n    report = {'status': 'passed',", 'sidecar write')
    compile(cf, 'casmi_final.py', 'exec'); base['casmi_final.py'] = cf
    s7 = rewrite_dict(s7, dicts['_BASE_MODULES'], '_BASE_MODULES', base)
    assert ast.literal_eval(module_dicts(s7)['_MODULAR_LIBS'].value) == ast.literal_eval(dicts['_MODULAR_LIBS'].value)
    compile(s7, 'modules', 'exec'); set_src(i7, s7); note(i7, 'stage3_modules', s7_0)
    rec['modules_changed'] = {'casmi_final.py': [sha(cf0), sha(cf)]}
    # 2. CFG + time guard (RiskOn: start from the RC9-10 CFG cell, then the same 5mart edits)
    icfg = find("CFG = {'candidate':")
    s_before = src_of(icfg)
    s = ''.join(rc['cells'][icfg]['source']) if a.profile == 'riskon' else s_before
    old_k2 = next(ln.strip() for ln in s.splitlines() if "'pubchem_k2':" in ln)
    s = once(s, old_k2, f"'pubchem_k2': {a.k2},\n 'catalog_k': {a.catalog_k},\n 'tail_arms': {arms!r},\n 'lib_shield_tau': {LIB_SHIELD_TAU!r},\n 'grok28_on': False,\n 'grok28_w': 1.0,\n 'grok28_glob': '*grok28*score*.parquet',", 'CFG k2/catalog/tail arms/lib shield/grok28 hook')
    old_pw = next(ln.strip() for ln in s.splitlines() if "'pubchem_popw':" in ln); s = once(s, old_pw, "'pubchem_popw': 1.0,", 'CFG popw')
    if "'allow_precomputed_vt0': False," in s:
        s = once(s, "'allow_precomputed_vt0': False,", "'allow_precomputed_vt0': True,", 'CFG vt0')
    old_label = s[s.index("CFG = {'candidate':"):].split(',', 1)[0]; s = once(s, old_label, f"CFG = {{'candidate': {label!r}", 'CFG label')
    s = once(s, VP.GUARD_OLD, VP.GUARD_NEW, 'time guard')
    compile(s, 'cfg', 'exec'); set_src(icfg, s); note(icfg, 'stage0_cfg_time_guard', s_before)
    if a.profile == 'riskon':
        for i in (0, find('OWN_ONLY=')):
            nb['cells'][i] = json.loads(json.dumps(rc['cells'][i]))
        ihub_md = next(i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'markdown' and 'Multi-Neural Ensemble Hub' in ''.join(c['source']))
        nb['cells'][ihub_md] = json.loads(json.dumps(rc['cells'][ihub_md])); rec['riskon_cells_from_rc'] = [0, find('OWN_ONLY='), ihub_md]
    # 3. Stage 2: embedded registry + in-notebook validate list gain the new tail datasets
    new_reg = VP.registry(a.v39ag_dataset, a.v39ag_evidence)
    i2 = find('source_registry = {'); s2_0 = src_of(i2); lines = s2_0.split('\n')
    assert lines[0].startswith('source_registry = {') and lines[0].endswith('}}')
    emb = ast.literal_eval(lines[0][len('source_registry = '):])
    add = {k: v for k, v in new_reg.items() if k not in emb}
    for dep in {d for v in add.values() for d in v['dependencies']}:
        assert dep in emb or dep in add, f'embedded registry lacks dependency {dep}'
    lines[0] = lines[0][:-1] + ''.join(f', {json.dumps(k)}: {json.dumps(v)}' for k, v in add.items()) + '}'
    assert ast.literal_eval(lines[0][len('source_registry = '):]) == dict(emb, **add)
    s2 = once('\n'.join(lines), REG_LIST_OLD, "'develuse/casmi26-tb-scorer-l2tims', " + ', '.join(repr(k) for k in add) + '], source_registry)', 'validate list')
    compile(s2, 'stage2', 'exec'); set_src(i2, s2); note(i2, 'stage2_registry', s2_0); rec['embedded_registry_added'] = sorted(add)
    # 4. Stage 5: catalog dir + args
    i5 = find('_cf_args = ['); s5_0 = src_of(i5)
    s5 = once(s5_0, '_cf_args = [',
              "CATVT = next(p.parent for p in INPUT.rglob('catalog_subset.parquet'))\n"
              f"assert hashlib.file_digest((CATVT / 'catalog_subset.parquet').open('rb'), 'sha256').hexdigest() == {a.catalog_sha!r}, 'catalog_subset sha256'\n"
              "_cf_args = [\n    \"--catalog-vt\", str(CATVT), \"--catalog-k\", str(CFG['catalog_k']),", 'stage-5 catalog args')
    compile(s5, 'stage5', 'exec'); set_src(i5, s5); note(i5, 'stage5_catalog', s5_0)
    # 5. Stage 8b: shared fingerprints + ltims (the l2tims stage source is a string literal with a sha assert), time guard
    i8 = find('_l2_stage_src = '); s8_0 = s8 = src_of(i8)
    node = next(n for n in ast.parse(s8).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == '_l2_stage_src')
    lsrc0 = node.value.value; lsrc = once(lsrc0, FP_OLD, FP_NEW, 'l2 fingerprint cache'); compile(lsrc, 'l2tims_stage.py', 'exec')
    lines = s8.split('\n'); lines[node.lineno - 1:node.end_lineno] = [f'_l2_stage_src = {lsrc!r}']; s8 = '\n'.join(lines)
    s8 = once(s8, hashlib.sha256(lsrc0.encode('utf-8')).hexdigest(), hashlib.sha256(lsrc.encode('utf-8')).hexdigest(), 'l2 stage sha')
    s8 = once(s8, LT_OLD, LT_NEW, 'l2 bundle selection'); s8 = once(s8, LT_CALL_OLD, LT_CALL_NEW, 'ltims call')
    s8 = wrap_guard(s8, VP.GUARD_8B)
    compile(s8, 'stage8b', 'exec'); set_src(i8, s8); note(i8, 'stage8b_ltims_time_guard', s8_0)
    rec['modules_changed']['l2tims_stage.py'] = [hashlib.sha256(lsrc0.encode()).hexdigest(), hashlib.sha256(lsrc.encode()).hexdigest()]
    # 6. Stage 9 hub: ltims channel; fail-fast unless 8b was skipped by the time guard
    i9 = find('_scorer_parquets = {}'); s9_0 = s9 = src_of(i9)
    s9 = once(s9, '    ("l2tims_score", "*l2tims*score*.parquet"),', '    ("l2tims_score", "*l2tims*score*.parquet"),\n    ("ltims_score", "*ltims_score*.parquet"),', 'hub pattern')
    s9 = once(s9, '"l2tims_score", "dreams_score", "mist_score", "jestr_score", "extlib_cos"]', '"l2tims_score", "ltims_score", "dreams_score", "mist_score", "jestr_score", "extlib_cos"]', 'hub cols')
    s9 = once(s9, VP.HUB_OLD, VP.HUB_NEW, 'hub strict flag')
    compile(s9, 'stage9', 'exec'); set_src(i9, s9); note(i9, 'stage9_hub', s9_0)
    # 7. Stage 11: tail composition right after finalize + audit fields
    i11 = find('_by_mid, _fin = CTX.finalize_cascade_and_late_dedup('); s11_0 = src_of(i11)
    s11 = once(s11_0, VP.FIN_OLD, VP.FIN_NEW, 'tail composition after finalize')
    s11 = once(s11, VP.AUDIT_OLD, VP.AUDIT_NEW, 'audit tail fields')
    assert s11.count('assert _audit["pandas_imported"] is False') == 1
    compile(s11, 'stage11', 'exec'); set_src(i11, s11); note(i11, 'stage11_tail_compose', s11_0)
    # 8. new tail cells right before the Stage 11 markdown (scores only; composition happens in Stage 11)
    i11_md = i11 - 1; assert nb['cells'][i11_md]['cell_type'] == 'markdown' and '## Stage 11' in src_of(i11_md)
    new = [mk(k, s) for k, s in VP.cells()]
    for c in new:
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), 'tail', 'exec')
    nb['cells'][i11_md:i11_md] = new
    rec['tail_cells'] = {'first_index': i11_md, 'count': len(new), 'sha256': [csha(c) for c in new]}
    # 9. checks: only the intended cells differ from Safe-Max (by position, before the insertion)
    rec['cells'] = len(nb['cells'])
    tail = nb['cells'][:i11_md] + nb['cells'][i11_md + len(new):]
    diff = [i for i, (x, y) in enumerate(zip(base_cells, tail)) if x['source'] != y['source']]
    expect = sorted({int(k.split(':')[0]) for k in changed} | set(rec.get('riskon_cells_from_rc', [])))
    assert len(tail) == len(base_cells) and diff == [i for i in expect if base_cells[i]['source'] != tail[i]['source']], (diff, expect)
    allsrc = ''.join(''.join(c['source']) for c in nb['cells'])
    assert 'e6_alpha' not in allsrc and 'feature_factory_500' not in allsrc and 'e6_model' not in allsrc, 'E6 remnants'
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); rec['out_notebook_sha256'] = hashlib.sha256(a.out.read_bytes()).hexdigest()
    if a.receipt:
        a.receipt.write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps(rec, indent=1))


if __name__ == '__main__':
    main()
