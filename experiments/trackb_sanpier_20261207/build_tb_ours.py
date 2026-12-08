"""Build a Track B "ours" kernel: the base reproduction with OUR scorer in the public v80 scorer's slot (Claude, 7 December 2026).

Single change against develuse/casmi26-tb-base-kozykappa-repro (build_tb_base.py, verified by its notebook sha), so the
LB pair base vs ours measures exactly one thing: which model is the SECOND scorer of the Stage-2 neural ensemble
(0.5*z(public anchor) + 0.5*z(second)) and of the outside-candidate stage.

What changes (everything else byte-identical, including the 23 public inputs and the VT tier):
1. New plain cell `tb-own-bundle` before K9: TB_OWN (arm, dataset, sha256 of the four files, adduct ids from
   tb_scorer_manifest.json) and _tb_own_bundle(): finds our dataset by tb_scorer_manifest.json (arm must match), asserts
   every sha and the adduct id of all 10 test adducts (> 0, as in training), assembles /kaggle/working/tb_own_bundle
   (model.py, features.py, config.json, final_model.pt). Our dataset uses tb_* names, so no public rglob('final_model.pt')
   pick-up (bundle.py, cell 7 fallback, K9 _seed_folders) can see it.
2. K9 (upstream V66AG code cell 8) is stored as PLAIN source instead of base85/lzma, so the change is readable. The builder
   asserts plain == decoded upstream body + exactly these inserted lines after `OURS_BUNDLE = _swap_to_ours(PUB_BUNDLE)`:
     V80_BUNDLE = OURS_BUNDLE; assert V80_BUNDLE != PUB_BUNDLE; OURS_BUNDLE = _tb_own_bundle(V80_BUNDLE)
   and after `OURS_OK = score_final_lists() ...`:
     assert OURS_OK (no silent fallback to the public scorer alone) + neural_ok rate of ours >= public - 0.01.
3. New plain cell `tb-vt-keep-v80` before the VT cell (K33): OURS_BUNDLE = V80_BUNDLE. The VT rerank's kit model has a
   fixed 11-row adduct embedding, so the VT keeps the public v80 scorer exactly as in the base.
4. kernel-metadata: id/title, plus our dataset in dataset_sources. Registry: base registry + our dataset (own asset).
Usage: python3 build_tb_ours.py ARM [--parent base|531]   (reads kaggle/tb-scorer-manifests/ARM.json)
  --parent base (default): parent TB-base, writes kaggle/casmi26-tb-ours-ARM/ (unchanged).
  --parent 531: parent TB-531 (PREREG_TRACKB amendment 'TB-ours parent', 08-12), writes kaggle/casmi26-tb-531-ours-ARM/.
  The K9 and VT cells are found by decoded sha in either parent; in TB-531 they are cells 11 and 35.
"""
import argparse, base64, hashlib, json, lzma, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
sys.path.insert(0, str(HERE)); import tb_audit_writer   # noqa: E402
# parent: (kernel dir, slug prefix, label prefix, title prefix, prereg note or None)
PARENTS = {'base': ('casmi26-tb-base-kozykappa-repro', 'casmi26-tb-ours-', 'TB-ours-', 'CASMI26 TB Ours ', None),
           '531': ('casmi26-tb-531-sanpier-repro', 'casmi26-tb-531-ours-', 'TB-531-ours-', 'CASMI26 TB 531 Ours ',
                   "PREREG_TRACKB.md, results at the deploy-scorer cut-off and amendment 'TB-ours parent' (08-12): read against TB-531, +-0.005")}
K9_SHA = '2b0fc45d65a0d70562af31ea919431b95730c3ddf2cbad16a6bef3ef786d4d13'   # upstream V66AG code cell 8 (K9)
VT_SHA = 'f9adc25c470147c56e5c1e6a362e57f63f84762c91e8c6e24fb00672ba0314e2'   # upstream V66AG code cell 31 (K33 VT)
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
src_of = lambda c: ''.join(c['source']) if isinstance(c['source'], list) else c['source']
git = lambda *a: subprocess.check_output(['git', *a], cwd=REPO, text=True)

A1 = "OURS_BUNDLE = _swap_to_ours(PUB_BUNDLE)\n"
I1 = ("V80_BUNDLE = OURS_BUNDLE   # Track B ours (Claude 07-12): the public v80 bundle, kept for the VT rerank only\n"
      "assert V80_BUNDLE != PUB_BUNDLE, 'Track B ours: public v80 scorer not found (the VT rerank needs it)'\n"
      "OURS_BUNDLE = _tb_own_bundle(V80_BUNDLE)   # our scorer takes the second-scorer slot (Stage 2 + outside candidates)\n")
A2 = "OURS_OK = score_final_lists() if OURS_BUNDLE != PUB_BUNDLE else False\n"
I2 = ("assert OURS_OK, 'Track B ours: own scorer stage failed (no silent fallback to the public scorer alone)'\n"
      "import pyarrow.parquet as _tbpq, pyarrow.compute as _tbpc, pyarrow as _tbpa   # Track B lines use no pandas\n"
      "_tb_ok = tuple(_tbpc.mean(_tbpc.cast(_tbpq.read_table(ROOT / _n, columns=['neural_ok']).column(0), _tbpa.float64())).as_py()\n"
      "               for _n in ('neural_public.parquet', 'neural_candidate_features.parquet'))\n"
      "print('TB OWN neural_ok rate public %.4f ours %.4f' % _tb_ok, flush=True)\n"
      "assert _tb_ok[1] >= _tb_ok[0] - 0.01, 'Track B ours: own scorer failed on more molecules than the public scorer'\n")

OWN_CELL = '''# ===== Track B "ours" (Claude 07-12): our own scorer in the public v80 scorer's slot =====
# Single change against develuse/casmi26-tb-base-kozykappa-repro. K9 below still builds the public v80 bundle (V80_BUNDLE, kept
# for the VT rerank); Stage 2 (0.5*z(public anchor) + 0.5*z(second scorer)) and the outside-candidate stage use OUR scorer as
# the second scorer. Our dataset ships tb_* file names, so no public rglob('final_model.pt') pick-up can see it; the bundle is
# assembled here under /kaggle/working. Every file sha and the adduct id of all 10 test adducts are asserted before use.
TB_OWN = __TB_OWN__


def _tb_own_bundle(v80_bundle):
    import glob as _g, hashlib as _h, importlib.util as _iu, json as _j, shutil as _s
    from pathlib import Path as _P
    hits = [h for h in sorted(_g.glob('/kaggle/input/**/tb_scorer_manifest.json', recursive=True))
            if _j.loads(_P(h).read_text()).get('arm') == TB_OWN['arm']]
    assert len(hits) == 1, f"Track B ours: dataset {TB_OWN['dataset']} not attached or ambiguous: {hits}"
    src = _P(hits[0]).parent; dst = _P('/kaggle/working/tb_own_bundle'); dst.mkdir(parents=True, exist_ok=True)
    for s_name, d_name in (('tb_model.py', 'model.py'), ('tb_features.py', 'features.py'), ('tb_config.json', 'config.json'),
                           ('tb_scorer.pt', 'final_model.pt')):
        got = _h.sha256((src / s_name).read_bytes()).hexdigest()
        assert got == TB_OWN['sha256'][s_name], ('Track B ours: sha mismatch', s_name, got)
        _s.copy2(src / s_name, dst / d_name)
    spec = _iu.spec_from_file_location('_tb_own_features_check', dst / 'features.py')
    feat = _iu.module_from_spec(spec); spec.loader.exec_module(feat)
    for a, i in TB_OWN['adduct_ids'].items():
        got = int(feat.metadata(300.0, a, '', 20.0)[1])
        assert got == i and i > 0, ('Track B ours: adduct id', a, got, i)
    cfg = _j.loads((dst / 'config.json').read_text())
    assert cfg.get('n_adduct_ids') == TB_OWN['n_adduct_ids'] and max(TB_OWN['adduct_ids'].values()) < cfg['n_adduct_ids']
    print('TB OWN BUNDLE READY', TB_OWN['arm'], sorted(p.name for p in dst.iterdir()), 'from', src, '| v80 kept for VT:', v80_bundle, flush=True)
    return str(dst)
'''
VT_KEEP = ("# Track B ours (Claude 07-12): the VT rerank below loads OURS_BUNDLE/final_model.pt with its own kit model (fixed 11-row\n"
           "# adduct embedding, width from config). It keeps the public v80 scorer, exactly as in the base.\n"
           "OURS_BUNDLE = V80_BUNDLE\n"
           "print('TB VT keeps public v80 scorer:', OURS_BUNDLE, flush=True)\n")


def decoded(cell):   # body of an 'Upstream V66AG code cell' (one inline b85+lzma literal); '' for any other cell
    m = re.search(r"_v66ag_body = _v66ag_lz\.decompress\(_v66ag_b64\.b85decode\('([^']*)'\)\)", src_of(cell))
    return lzma.decompress(base64.b85decode(m.group(1))).decode() if m else ''


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('arm'); ap.add_argument('--parent', choices=sorted(PARENTS), default='base')
    a = ap.parse_args(); arm = a.arm
    pdir, slug_prefix, label_prefix, title_prefix, prereg = PARENTS[a.parent]; BASE = HERE / 'kaggle' / pdir
    man_path = HERE / 'kaggle' / 'tb-scorer-manifests' / f'{arm}.json'; man = json.loads(man_path.read_text()); assert man['arm'] == arm
    bman = json.loads((BASE / 'build_manifest.json').read_text()); raw = (BASE / 'notebook.ipynb').read_bytes()
    assert sha(raw) == bman['notebook_sha256'], 'base notebook changed since its build'
    nb = json.loads(raw); base_cells = [src_of(c) for c in nb['cells']]
    k9 = [i for i, c in enumerate(nb['cells']) if '_v66ag_b64.b85decode(' in src_of(c) and sha(decoded(c)) == K9_SHA]
    vt = [i for i, c in enumerate(nb['cells']) if '_v66ag_b64.b85decode(' in src_of(c) and sha(decoded(c)) == VT_SHA]
    assert len(k9) == 1 and len(vt) == 1 and k9[0] < vt[0], (k9, vt)
    body = decoded(nb['cells'][k9[0]]); assert body.count(A1) == 1 and body.count(A2) == 1
    new_body = body.replace(A1, A1 + I1).replace(A2, A2 + I2)
    assert new_body.replace(I1, '').replace(I2, '') == body
    tb_own = {'arm': arm, 'dataset': man['dataset'], 'sha256': man['sha256'], 'adduct_ids': man['adduct_ids'], 'n_adduct_ids': man['n_adduct_ids']}
    own_src = OWN_CELL.replace('__TB_OWN__', json.dumps(tb_own))
    if a.parent != 'base':   # the cell comment names the parent kernel
        assert own_src.count('develuse/casmi26-tb-base-kozykappa-repro') == 1
        own_src = own_src.replace('develuse/casmi26-tb-base-kozykappa-repro', 'develuse/' + pdir)
    k9_src = ('# Upstream V66AG code cell 8 (K9), stored as plain source for Track B ours (Claude 07-12): the decoded upstream body\n'
              f'# (sha256 {K9_SHA}) plus the inserted Track B lines marked "Track B ours".\n' + new_body)
    for s, n in ((own_src, 'tb_own'), (k9_src, 'k9'), (VT_KEEP, 'vt_keep')):
        compile(s, n, 'exec')   # syntax only; never executed here
    code = lambda cid, s: {'id': cid, 'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': s}
    cells = nb['cells']
    out_cells = cells[:k9[0]] + [code('tb-own-bundle', own_src), dict(cells[k9[0]], source=k9_src)] + cells[k9[0] + 1:vt[0]] \
        + [code('tb-vt-keep-v80', VT_KEEP)] + cells[vt[0]:]
    nb['cells'] = out_cells
    changed = [i for i, c in enumerate(out_cells) if c.get('id') in ('tb-own-bundle', 'tb-vt-keep-v80', 'tb-audit-writer') or src_of(c) == k9_src]
    rest = [src_of(c) for i, c in enumerate(out_cells) if i not in changed]
    aud = [i for i, c in enumerate(cells) if c.get('id') == 'tb-audit-writer']; assert aud == [len(cells) - 1], aud
    assert rest == [s for i, s in enumerate(base_cells) if i not in (k9[0], aud[0])], 'unexpected change outside the Track B ours cells'
    md = out_cells[0]; assert md.get('id') == 'tb-provenance'
    md['source'] = src_of(md) + (f'\n\n**Track B ours, arm `{arm}`:** our scorer ({man["dataset"]}, tb_scorer.pt sha256 '
                                 f'{man["sha256"]["tb_scorer.pt"][:16]}…) replaces the public v80 scorer as the second scorer of the Stage-2 '
                                 'neural ensemble and the outside-candidate stage. The VT rerank keeps v80. Built by build_tb_ours.py.\n')

    meta = json.loads((BASE / 'kernel-metadata.json').read_text())
    slug = f'{slug_prefix}{arm}'; label = f'{label_prefix}{arm}'
    meta.update(id=f'develuse/{slug}', title=f'{title_prefix}{arm}', is_private=True)
    assert man['dataset'] not in meta['dataset_sources']; meta['dataset_sources'] = meta['dataset_sources'] + [man['dataset']]
    reg = json.loads((BASE / 'source_registry.json').read_text())
    reg[man['dataset']] = {
        'nist_status': 'excluded_by_documented_lineage', 'track': 'B', 'kind': 'dataset', 'owner': 'develuse',
        'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra', 'sanpier/casmi-spectrum-model-v1'],
        'role': f'Track B scorer arm {arm}: second scorer of the Stage-2 neural ensemble and outside-candidate stage (replaces popwenman v80 there)',
        'licence': 'own; code derived from sanpier/casmi-spectrum-model-v1 (Apache-2.0); trained on competition train data only',
        'weights_pinned': {f: h for f, h in man['sha256'].items()}, 'weights_unpinned': [], 'data_unpinned': [],
        'in_third_party_allowlist': False, 'kaggle_version': 'to be recorded at upload',
        'evidence': f"tb_scorer_manifest.json {sha(man_path.read_bytes())[:16]}; trained on node2 by tb_train_ddp.py / tb_finetune.py "
                    "(experiments/trackb_sanpier_20261207), registered reads in PREREG_TRACKB.md",
    }
    out = HERE / 'kaggle' / slug; out.mkdir(parents=True, exist_ok=True)
    refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']]
    POLICY_SRC = tb_audit_writer.patched_policy_text(REPO, 'b5a212bcb8dfdd058056bf34f52bd619f770041b', HERE / 'source_policy_trackb.patch')
    AUDIT = tb_audit_writer.cell(label, reg, refs, POLICY_SRC); assert out_cells[-1]['id'] == 'tb-audit-writer'; out_cells[-1]['source'] = AUDIT
    pol_mod = {}; exec(compile(POLICY_SRC, 'policy', 'exec'), pol_mod); pol_rep = pol_mod['validate_sources'](refs, reg)
    assert pol_rep['source_policy'] == 'passed', pol_rep
    (out / 'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (out / 'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    nbsha = sha((out / 'notebook.ipynb').read_bytes())
    manifest = {
        'builder': 'claude', 'candidate': label, 'track': 'B', 'kernel_slug': slug, 'kernel_id': meta['id'],
        'notebook_sha256': nbsha, 'base_notebook_sha256': bman['notebook_sha256'], 'base_kernel': bman['kernel_id'],
        'single_change': 'second scorer of Stage 2 + outside candidates: public v80 -> own arm; VT keeps v80',
        'cells_added': ['tb-own-bundle (before K9)', 'tb-vt-keep-v80 (before K33 VT)'], 'cells_relabelled': ['tb-audit-writer (label + registry sha)'],
        'k9': {'upstream_sha256': K9_SHA, 'stored': 'plain', 'plain_body_sha256': sha(new_body), 'inserted': [I1, I2]},
        'own_cell_sha256': sha(own_src), 'vt_keep_cell_sha256': sha(VT_KEEP), 'audit_cell_sha256': sha(AUDIT),
        'embedded_policy_sha256': sha(POLICY_SRC), 'source_policy_report': {k: pol_rep[k] for k in ('source_policy', 'registry_sha256')},
        'external_code_cells': [{'index': i, 'id': c.get('id'), 'sha256': sha(src_of(c)), **({'derived': 'K9 upstream body + Track B lines'} if src_of(c) == k9_src else {})}
                                for i, c in enumerate(out_cells) if c['cell_type'] == 'code' and not str(c.get('id', '')).startswith('tb-')],
        'trackb_cells': [{'index': i, 'id': c['id'], 'sha256': sha(src_of(c))} for i, c in enumerate(out_cells) if str(c.get('id', '')).startswith('tb-')],
        'scorer_manifest': {'path': str(man_path.relative_to(REPO)), 'sha256': sha(man_path.read_bytes()), 'dataset': man['dataset'],
                            'tb_scorer_sha256': man['sha256']['tb_scorer.pt'], 'config': man['config']},
        'registry_sha256': sha((out / 'source_registry.json').read_bytes()),
        'source_policy': 'passes only under the proposed Track B policy (source_policy_trackb.patch), embedded in the audit cell',
        'offline_comparison_note': 'no offline read compares our scorer with the public v80 it replaces (the public refits saw our holdout identities); the LB pair base vs ours is the test',
        'source_commit': git('rev-parse', 'HEAD').strip(), 'pushed': False, 'submitted': False,
    }
    if prereg: manifest['prereg'] = prereg   # absent for parent base, so that build stays byte-identical
    (out / 'build_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'nb': nbsha, 'cells': [len(cells) + 0, len(out_cells)], 'k9_index': k9[0], 'vt_index': vt[0] + 2,
                      'dataset': man['dataset'], 'scorer': man['sha256']['tb_scorer.pt'][:16]}))


if __name__ == '__main__':
    main()
