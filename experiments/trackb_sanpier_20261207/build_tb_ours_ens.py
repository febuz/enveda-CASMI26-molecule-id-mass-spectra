"""Build a Track B "ours seed ensemble" kernel (TB-ours2): the TB-531-ours chassis, second scorer = z-mean of N own arms
(Claude, 8 December 2026).

Registered in PREREG_TRACKB.md (addenda 25ec9a9 and 6389240): ens3_l2tims = z-mean(L2_tims, L2_s2_tims, L2_s3_tims);
fallback ens2 if L2_s3 slips. The arm list is a parameter, so the fallback needs no rewrite.

Single change against develuse/casmi26-tb-531-ours-l2tims (LB pair TB-531-ours vs TB-ours2 = seed ensemble effect):
the second scorer of Stage 2 (final lists) and of the outside-candidate stage is the per-molecule z-mean of N own arms
instead of the single arm. The z-mean is the same as tb_eval_strata.py's ensemble: per molecule, each arm's candidate
scores are z-scored over that molecule's candidates (ddof 0) and averaged. The outer Stage-2 combination
0.5*z(public) + 0.5*z(ours) is unchanged upstream code. The VT rerank keeps the public v80 scorer, as in TB-531-ours.

Cells (parent TB-531, same insertion points as build_tb_ours.py):
1. `tb-own-bundle` before K9: TB_OWN_ARMS (per arm: dataset, sha256 of the four files, adduct ids, n_adduct_ids),
   _tb_own_bundle(v80, arm): finds the arm's dataset by tb_scorer_manifest.json (arm must match, exactly one hit), asserts
   every sha and the 10 test adduct ids, assembles /kaggle/working/tb_own_bundle_<arm>; _tb_seed_zmean(paths, outs).
2. K9 stored as plain source = decoded upstream body + inserted lines (asserted):
   after A1: V80_BUNDLE kept for VT; OURS_BUNDLES = one bundle per arm; OURS_BUNDLE = OURS_BUNDLES[0];
   after A2: assert OURS_OK; neural_ok-rate check; then each further arm is scored on the final lists (score_final_lists,
     hard assert, own neural_ok-rate check) and the arm outputs are z-meaned into neural_candidate_features.parquet,
     before upstream copies it to neural_ours.parquet;
   after A3 (outsider ours copy, inside the upstream `if OUTSIDERS_OK and OURS_OK ...` block, before its try/except):
     each further arm scores the outside candidates (neural_scores.py, same call as upstream) and the z-mean is written to
     outsider_ours.parquet and outsider_neural_features.parquet. No silent fallback: any failure raises.
3. `tb-vt-keep-v80` before the VT cell: unchanged from build_tb_ours.py.
Runtime: each further arm adds one final-list pass and one outsider pass before the later time-budgeted stages; the
cell prints seconds per pass and the session hour after the seed block ('TB SEED ENS ...').
Usage: python3 build_tb_ours_ens.py NAME ARM1,ARM2[,ARM3]   (reads kaggle/tb-scorer-manifests/ARM.json for each arm)
  writes kaggle/casmi26-tb-531-ours-NAME/ (e.g. NAME=ens3); --outdir DIR writes elsewhere (build tests).
"""
import argparse, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import build_tb_ours as B   # noqa: E402  (K9/VT shas, A1/A2, decoded(), VT_KEEP, helpers)
import tb_audit_writer      # noqa: E402

PARENT = 'casmi26-tb-531-sanpier-repro'
PRE_REG = ("PREREG_TRACKB.md addenda 25ec9a9 / 6389240 (seed ensemble ens3_l2tims = z-mean of L2_tims, L2_s2_tims, "
           "L2_s3_tims; fallback ens2): read against TB-531-ours-l2tims")
A1, A2 = B.A1, B.A2
A3 = "    shutil.copyfile(ROOT / 'outsider_neural_features.parquet', ROOT / 'outsider_ours.parquet')\n"
I1 = ("V80_BUNDLE = OURS_BUNDLE   # Track B ours (Claude 07-12): the public v80 bundle, kept for the VT rerank only\n"
      "assert V80_BUNDLE != PUB_BUNDLE, 'Track B ours: public v80 scorer not found (the VT rerank needs it)'\n"
      "OURS_BUNDLES = [_tb_own_bundle(V80_BUNDLE, _t) for _t in TB_OWN_ARMS]   # Track B ours2: one bundle per own arm\n"
      "OURS_BUNDLE = OURS_BUNDLES[0]   # first arm runs in the upstream second-scorer slot; further arms are z-meaned in below\n")
I2 = B.I2 + (
    "_tb_t = __import__('time')   # Track B ours2 (Claude 08-12): further own arms on the final lists, z-meaned into 'ours'\n"
    "_tb_paths = [ROOT / 'tb_neural_ours_arm0.parquet']; shutil.copyfile(ROOT / 'neural_candidate_features.parquet', _tb_paths[0])\n"
    "_tb_secs = []\n"
    "for _k, _bk in enumerate(OURS_BUNDLES[1:], start=1):\n"
    "    _t0 = _tb_t.time(); BUNDLE = _bk\n"
    "    assert score_final_lists(), ('Track B ours2: own arm failed on the final lists', TB_OWN_ARMS[_k]['arm'])\n"
    "    _tb_secs.append(round(_tb_t.time() - _t0, 1))\n"
    "    _rk = _tbpc.mean(_tbpc.cast(_tbpq.read_table(ROOT / 'neural_candidate_features.parquet', columns=['neural_ok']).column(0), _tbpa.float64())).as_py()\n"
    "    print('TB OWN neural_ok rate arm %s %.4f' % (TB_OWN_ARMS[_k]['arm'], _rk), flush=True)\n"
    "    assert _rk >= _tb_ok[0] - 0.01, ('Track B ours2: own arm failed on more molecules than the public scorer', TB_OWN_ARMS[_k]['arm'])\n"
    "    _tb_paths.append(ROOT / f'tb_neural_ours_arm{_k}.parquet'); shutil.copyfile(ROOT / 'neural_candidate_features.parquet', _tb_paths[-1])\n"
    "BUNDLE = OURS_BUNDLE\n"
    "_tb_seed_zmean(_tb_paths, [ROOT / 'neural_candidate_features.parquet'])\n"
    "print('TB SEED ENS final lists', [t['arm'] for t in TB_OWN_ARMS], 'seconds per further arm', _tb_secs,\n"
    "      'session_h %.2f' % ((_tb_t.time() - NB_T0) / 3600), flush=True)\n")
I3 = ("    _tb_opaths = [ROOT / 'tb_outsider_ours_arm0.parquet']; shutil.copyfile(ROOT / 'outsider_ours.parquet', _tb_opaths[0])   # Track B ours2\n"
      "    _tb_osecs = []\n"
      "    for _k, _bk in enumerate(OURS_BUNDLES[1:], start=1):   # same call as upstream score_outside_candidates, per further own arm\n"
      "        _t0 = _tb_t.time(); _tb_opaths.append(ROOT / f'tb_outsider_ours_arm{_k}.parquet')\n"
      "        run_stage([sys.executable, CODE / 'neural_scores.py', _bk, 'final_model.pt',\n"
      "                   ROOT / 'outsider_evidence.parquet', ROOT / 'effective_query_spectra.parquet',\n"
      "                   _tb_opaths[-1], 'cuda'],\n"
      "                  ROOT / f'outsiders_neural_arm{_k}.log', f'Neural scorer · outside candidates (own arm {_k})', quiet=True)\n"
      "        _tb_osecs.append(round(_tb_t.time() - _t0, 1))\n"
      "    _tb_seed_zmean(_tb_opaths, [ROOT / 'outsider_ours.parquet', ROOT / 'outsider_neural_features.parquet'])\n"
      "    print('TB SEED ENS outsiders seconds per further arm', _tb_osecs, 'session_h %.2f' % ((_tb_t.time() - NB_T0) / 3600), flush=True)\n")

OWN_CELL = '''# ===== Track B "ours2" (Claude 08-12): second scorer = per-molecule z-mean of several own arms (seed ensemble) =====
# Single change against develuse/casmi26-tb-531-ours-l2tims: Stage 2 and the outside-candidate stage use the z-mean of the
# arms below as the second scorer; the outer 0.5*z(public) + 0.5*z(ours) is unchanged upstream code; the VT keeps v80.
# Every file sha and the adduct id of all 10 test adducts are asserted per arm before use. No pandas in these lines.
TB_OWN_ARMS = __TB_OWN_ARMS__


def _tb_own_bundle(v80_bundle, tb_own):
    import glob as _g, hashlib as _h, importlib.util as _iu, json as _j, shutil as _s
    from pathlib import Path as _P
    hits = [h for h in sorted(_g.glob('/kaggle/input/**/tb_scorer_manifest.json', recursive=True))
            if _j.loads(_P(h).read_text()).get('arm') == tb_own['arm']]
    assert len(hits) == 1, f"Track B ours2: dataset {tb_own['dataset']} not attached or ambiguous: {hits}"
    src = _P(hits[0]).parent; dst = _P('/kaggle/working/tb_own_bundle_' + tb_own['arm']); dst.mkdir(parents=True, exist_ok=True)
    for s_name, d_name in (('tb_model.py', 'model.py'), ('tb_features.py', 'features.py'), ('tb_config.json', 'config.json'),
                           ('tb_scorer.pt', 'final_model.pt')):
        got = _h.sha256((src / s_name).read_bytes()).hexdigest()
        assert got == tb_own['sha256'][s_name], ('Track B ours2: sha mismatch', tb_own['arm'], s_name, got)
        _s.copy2(src / s_name, dst / d_name)
    spec = _iu.spec_from_file_location('_tb_own_features_check_' + tb_own['arm'], dst / 'features.py')
    feat = _iu.module_from_spec(spec); spec.loader.exec_module(feat)
    for a, i in tb_own['adduct_ids'].items():
        got = int(feat.metadata(300.0, a, '', 20.0)[1])
        assert got == i and i > 0, ('Track B ours2: adduct id', tb_own['arm'], a, got, i)
    cfg = _j.loads((dst / 'config.json').read_text())
    assert cfg.get('n_adduct_ids') == tb_own['n_adduct_ids'] and max(tb_own['adduct_ids'].values()) < cfg['n_adduct_ids']
    print('TB OWN BUNDLE READY', tb_own['arm'], sorted(p.name for p in dst.iterdir()), 'from', src, '| v80 kept for VT:', v80_bundle, flush=True)
    return str(dst)


def _tb_seed_zmean(paths, outs):
    """Per-molecule z-mean of the arms' neural_score (as tb_eval_strata.py: z over each molecule's candidates, ddof 0).
    Rows are matched on (molecule_id, smiles), which must be unique and identical across arms. neural_cos/fp/std are
    averaged over the arms that have a value, neural_ok is the AND over arms; other columns come from the first arm."""
    import numpy as _np, pyarrow as _pa, pyarrow.compute as _pc, pyarrow.parquet as _pq
    keys = [('molecule_id', 'ascending'), ('smiles', 'ascending')]
    ts = [_pq.read_table(p).sort_by(keys) for p in paths]
    t0 = ts[0]
    assert t0.group_by(['molecule_id', 'smiles']).aggregate([]).num_rows == t0.num_rows, 'Track B ours2: duplicate (molecule_id, smiles)'
    for t in ts[1:]:
        assert t.num_rows == t0.num_rows and all(t.column(k).equals(t0.column(k)) for k, _ in keys), 'Track B ours2: arm tables not aligned'
    _, inv = _np.unique(_np.asarray(t0.column('molecule_id').to_pylist(), dtype=object).astype(str), return_inverse=True)
    cnt = _np.bincount(inv).astype(_np.float64)

    def _z(x):
        mu = _np.bincount(inv, x) / cnt
        sd = _np.sqrt(_np.bincount(inv, (x - mu[inv]) ** 2) / cnt).clip(1e-6)
        return (x - mu[inv]) / sd[inv]

    f = lambda t, c: _pc.cast(t.column(c), _pa.float64()).to_numpy(zero_copy_only=False)
    out = t0
    zs = [_z(_np.nan_to_num(f(t, 'neural_score'), nan=0.0)) for t in ts]
    out = out.set_column(out.schema.get_field_index('neural_score'), 'neural_score', _pa.array(_np.mean(zs, axis=0)))
    for c in ('neural_cos', 'neural_fp', 'neural_std'):
        if c in t0.column_names:
            st = _np.vstack([f(t, c) for t in ts]); n = _np.sum(~_np.isnan(st), axis=0)
            m = _np.where(n > 0, _np.nansum(st, axis=0) / _np.maximum(n, 1), _np.nan)
            out = out.set_column(out.schema.get_field_index(c), c, _pa.array(m, mask=n == 0))
    ok = _np.logical_and.reduce([_np.asarray(_pc.fill_null(_pc.cast(t.column('neural_ok'), _pa.bool_()), False).to_pylist(), bool) for t in ts])
    out = out.set_column(out.schema.get_field_index('neural_ok'), 'neural_ok', _pa.array(ok))
    for o in outs:
        _pq.write_table(out, o)
    print('TB SEED ZMEAN', len(ts), 'arms', out.num_rows, 'rows', int(len(cnt)), 'molecules, neural_ok %.4f' % float(ok.mean()) if len(ok) else 'empty', flush=True)
    return out
'''


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('arms'); ap.add_argument('--outdir', default=None)
    a = ap.parse_args(); arms = a.arms.split(','); assert 2 <= len(arms) <= 3 and len(set(arms)) == len(arms), arms
    BASE = HERE / 'kaggle' / PARENT
    mans = []
    for arm in arms:
        p = HERE / 'kaggle' / 'tb-scorer-manifests' / f'{arm}.json'; m = json.loads(p.read_text()); assert m['arm'] == arm
        mans.append((p, m))
    bman = json.loads((BASE / 'build_manifest.json').read_text()); raw = (BASE / 'notebook.ipynb').read_bytes()
    assert B.sha(raw) == bman['notebook_sha256'], 'parent notebook changed since its build'
    nb = json.loads(raw); base_cells = [B.src_of(c) for c in nb['cells']]
    k9 = [i for i, c in enumerate(nb['cells']) if '_v66ag_b64.b85decode(' in B.src_of(c) and B.sha(B.decoded(c)) == B.K9_SHA]
    vt = [i for i, c in enumerate(nb['cells']) if '_v66ag_b64.b85decode(' in B.src_of(c) and B.sha(B.decoded(c)) == B.VT_SHA]
    assert len(k9) == 1 and len(vt) == 1 and k9[0] < vt[0], (k9, vt)
    body = B.decoded(nb['cells'][k9[0]]); assert body.count(A1) == 1 and body.count(A2) == 1 and body.count(A3) == 1
    assert body.index(A2) < body.index(A3)
    new_body = body.replace(A1, A1 + I1).replace(A2, A2 + I2).replace(A3, A3 + I3)
    assert new_body.replace(I1, '').replace(I2, '').replace(I3, '') == body
    arms_cfg = [{'arm': m['arm'], 'dataset': m['dataset'], 'sha256': m['sha256'], 'adduct_ids': m['adduct_ids'], 'n_adduct_ids': m['n_adduct_ids']}
                for _, m in mans]
    own_src = OWN_CELL.replace('__TB_OWN_ARMS__', json.dumps(arms_cfg))
    k9_src = ('# Upstream V66AG code cell 8 (K9), stored as plain source for Track B ours2 (Claude 08-12): the decoded upstream body\n'
              f'# (sha256 {B.K9_SHA}) plus the inserted Track B lines marked "Track B ours" / "Track B ours2".\n' + new_body)
    for s, n in ((own_src, 'tb_own'), (k9_src, 'k9'), (B.VT_KEEP, 'vt_keep')):
        compile(s, n, 'exec')
    code = lambda cid, s: {'id': cid, 'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': s}
    cells = nb['cells']
    out_cells = cells[:k9[0]] + [code('tb-own-bundle', own_src), dict(cells[k9[0]], source=k9_src)] + cells[k9[0] + 1:vt[0]] \
        + [code('tb-vt-keep-v80', B.VT_KEEP)] + cells[vt[0]:]
    nb['cells'] = out_cells
    changed = [i for i, c in enumerate(out_cells) if c.get('id') in ('tb-own-bundle', 'tb-vt-keep-v80', 'tb-audit-writer') or B.src_of(c) == k9_src]
    rest = [B.src_of(c) for i, c in enumerate(out_cells) if i not in changed]
    aud = [i for i, c in enumerate(cells) if c.get('id') == 'tb-audit-writer']; assert aud == [len(cells) - 1], aud
    assert rest == [s for i, s in enumerate(base_cells) if i not in (k9[0], aud[0])], 'unexpected change outside the Track B cells'
    md = out_cells[0]; assert md.get('id') == 'tb-provenance'
    md['source'] = B.src_of(md) + (f'\n\n**Track B ours2 `{a.name}`:** the second scorer of the Stage-2 neural ensemble and the '
                                   f'outside-candidate stage is the per-molecule z-mean of our arms {", ".join(arms)} '
                                   f'({", ".join(m["dataset"] for _, m in mans)}). The VT rerank keeps v80. Built by build_tb_ours_ens.py.\n')
    meta = json.loads((BASE / 'kernel-metadata.json').read_text())
    slug = f'casmi26-tb-531-ours-{a.name}'; label = f'TB-531-ours-{a.name}'
    meta.update(id=f'develuse/{slug}', title=f'CASMI26 TB 531 Ours {a.name}', is_private=True)
    reg = json.loads((BASE / 'source_registry.json').read_text())
    for p, m in mans:
        assert m['dataset'] not in meta['dataset_sources']; meta['dataset_sources'] = meta['dataset_sources'] + [m['dataset']]
        reg[m['dataset']] = {
            'nist_status': 'excluded_by_documented_lineage', 'track': 'B', 'kind': 'dataset', 'owner': 'develuse',
            'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra', 'sanpier/casmi-spectrum-model-v1'],
            'role': f'Track B scorer arm {m["arm"]}: member of the seed-ensemble second scorer (Stage 2 + outside candidates)',
            'licence': 'own; code derived from sanpier/casmi-spectrum-model-v1 (Apache-2.0); trained on competition train data only',
            'weights_pinned': dict(m['sha256']), 'weights_unpinned': [], 'data_unpinned': [],
            'in_third_party_allowlist': False, 'kaggle_version': 'to be recorded at upload',
            'evidence': f"tb_scorer_manifest.json {B.sha(p.read_bytes())[:16]}; trained on node2 by tb_train_ddp.py / tb_finetune.py "
                        "(experiments/trackb_sanpier_20261207), registered reads in PREREG_TRACKB.md; public repro notebook per dataset",
        }
    out = Path(a.outdir) if a.outdir else HERE / 'kaggle' / slug; out.mkdir(parents=True, exist_ok=True)
    refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']]
    POLICY_SRC = tb_audit_writer.patched_policy_text(REPO, 'b5a212bcb8dfdd058056bf34f52bd619f770041b', HERE / 'source_policy_trackb.patch')
    AUDIT = tb_audit_writer.cell(label, reg, refs, POLICY_SRC); assert out_cells[-1]['id'] == 'tb-audit-writer'; out_cells[-1]['source'] = AUDIT
    pol_mod = {}; exec(compile(POLICY_SRC, 'policy', 'exec'), pol_mod); pol_rep = pol_mod['validate_sources'](refs, reg)
    assert pol_rep['source_policy'] == 'passed', pol_rep
    (out / 'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (out / 'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    nbsha = B.sha((out / 'notebook.ipynb').read_bytes())
    manifest = {
        'builder': 'claude', 'candidate': label, 'track': 'B', 'kernel_slug': slug, 'kernel_id': meta['id'],
        'notebook_sha256': nbsha, 'parent_notebook_sha256': bman['notebook_sha256'], 'parent_kernel': bman['kernel_id'],
        'read_against': 'develuse/casmi26-tb-531-ours-l2tims', 'prereg': PRE_REG,
        'single_change': f'second scorer of Stage 2 + outside candidates: per-molecule z-mean of own arms {arms}; VT keeps v80',
        'cells_added': ['tb-own-bundle (before K9)', 'tb-vt-keep-v80 (before K33 VT)'], 'cells_relabelled': ['tb-audit-writer (label + registry sha)'],
        'k9': {'upstream_sha256': B.K9_SHA, 'stored': 'plain', 'plain_body_sha256': B.sha(new_body), 'inserted': [I1, I2, I3]},
        'own_cell_sha256': B.sha(own_src), 'vt_keep_cell_sha256': B.sha(B.VT_KEEP), 'audit_cell_sha256': B.sha(AUDIT),
        'embedded_policy_sha256': B.sha(POLICY_SRC), 'source_policy_report': {k: pol_rep[k] for k in ('source_policy', 'registry_sha256')},
        'external_code_cells': [{'index': i, 'id': c.get('id'), 'sha256': B.sha(B.src_of(c)), **({'derived': 'K9 upstream body + Track B lines'} if B.src_of(c) == k9_src else {})}
                                for i, c in enumerate(out_cells) if c['cell_type'] == 'code' and not str(c.get('id', '')).startswith('tb-')],
        'trackb_cells': [{'index': i, 'id': c['id'], 'sha256': B.sha(B.src_of(c))} for i, c in enumerate(out_cells) if str(c.get('id', '')).startswith('tb-')],
        'scorer_manifests': [{'path': str(p.relative_to(REPO)), 'sha256': B.sha(p.read_bytes()), 'dataset': m['dataset'],
                              'tb_scorer_sha256': m['sha256']['tb_scorer.pt'], 'config': m['config']} for p, m in mans],
        'registry_sha256': B.sha((out / 'source_registry.json').read_bytes()),
        'runtime_note': 'each further arm adds one final-list pass and one outsider pass before the time-budgeted stages; printed as TB SEED ENS',
        'source_commit': B.git('rev-parse', 'HEAD').strip(), 'pushed': False, 'submitted': False,
    }
    (out / 'build_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'nb': nbsha, 'cells': [len(cells), len(out_cells)], 'k9_index': k9[0], 'vt_index': vt[0] + 2, 'arms': arms}))


if __name__ == '__main__':
    main()
