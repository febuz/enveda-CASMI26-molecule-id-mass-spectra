"""Offline test of the proposed Track B guard profile (Claude, 7 December 2026). Nothing is applied to the guard inputs.

Builds a throwaway repo tree in a temp dir: the canonical guard modules from the main checkout with
submit_own_trackb_profile.patch and source_policy_trackb.patch applied, a temp trackb_kernel_allowlist.json, and the
built Track B kernel dir. Then checks:
1. the done / candidate / source-policy lines the audit cell prints satisfy pass_criteria's parsers, and the policy the
   kernel would log (embedded policy, embedded registry and references) equals the guard's recomputation from
   kernel-metadata + registry;
2. trackb_profile passes for the reviewed exact sha, and fails for: no allowlist entry, reviewer == submitter, a changed
   verbatim cell, a tb-* cell importing pandas, a third-party input outside the inventory, and under a handoff for a reviewer
   who is the builder or the submitting agent;
3. colab_guard_trackb_profile.patch applies to the canonical colab_guard and its CANON equals the patched modules (full sha256).
Usage: python3 test_trackb_profile.py [ARM]   (default ltims; stdlib only, no RDKit/Kaggle)
"""
import copy, hashlib, importlib.util, json, re, shutil, subprocess, sys, tempfile, types
from pathlib import Path

HERE = Path(__file__).resolve().parent; WT = HERE.parents[1]; LIVE = Path.home() / 'Documents/CASMI2026'
MODS = ['submit_own.py', 'submission_guards.py', 'submit_fusion.py', 'source_policy.py', 'submission_policy_snapshot.py', 'v39a_recipe_guard.py']
BASE_REF = 'origin/main'   # the canonical guard modules as merged (PR #114, 899301f); the main checkout may lag


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m; spec.loader.exec_module(m); return m


def main():
    arm = sys.argv[1] if len(sys.argv) > 1 else 'ltims'
    kdir = HERE / 'kaggle' / f'casmi26-tb-ours-{arm}'
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / 'repo'; fn = root / 'experiments/final_notebook'; fn.mkdir(parents=True)
        for m in MODS:
            (fn / m).write_text(subprocess.check_output(['git', 'show', f'{BASE_REF}:experiments/final_notebook/{m}'], cwd=WT, text=True))
        for patch in ('submit_own_trackb_profile.patch', 'source_policy_trackb.patch'):
            r = subprocess.run(['patch', '-s', '-p1', '-d', str(root), '-i', str(HERE / patch)], capture_output=True, text=True)
            assert r.returncode == 0, (patch, r.stdout + r.stderr)
        tg = root / 'tools'; tg.mkdir(); (tg / 'colab_guard.py').write_text(subprocess.check_output(
            ['git', 'show', f'{BASE_REF}:tools/colab_guard.py'], cwd=WT, text=True))
        r = subprocess.run(['patch', '-s', '-p1', '-d', str(root), '-i', str(HERE / 'colab_guard_trackb_profile.patch')], capture_output=True, text=True)
        assert r.returncode == 0, ('colab_guard_trackb_profile.patch', r.stdout + r.stderr)
        canon = json.loads(re.search(r"^CANON = (\{.*\})$", (tg / 'colab_guard.py').read_text(), re.M).group(1).replace("'", '"'))
        canon_ok = canon == {m: hashlib.sha256((fn / m).read_bytes()).hexdigest() for m in MODS}
        (root / 'experiments/registry').mkdir(parents=True)
        (root / 'experiments/registry/third_party_allowlist.json').write_text(subprocess.check_output(
            ['git', 'show', f'{BASE_REF}:experiments/registry/third_party_allowlist.json'], cwd=WT, text=True))
        kd = root / 'experiments/tb' / kdir.name; shutil.copytree(kdir, kd)
        sys.modules.pop('kaggle', None)
        sys.modules['submit_fusion'] = types.SimpleNamespace(kernel_log=None)   # avoid the Kaggle import; not used here
        sys.path.insert(0, str(fn))
        so = load('submit_own', fn / 'submit_own.py'); sp = load('source_policy', fn / 'source_policy.py')
        meta = json.loads((kd / 'kernel-metadata.json').read_text()); bm = json.loads((kd / 'build_manifest.json').read_text())
        reg = json.loads((kd / 'source_registry.json').read_text()); nb_path = kd / 'notebook.ipynb'
        nb_sha = hashlib.sha256(nb_path.read_bytes()).hexdigest(); assert nb_sha == bm['notebook_sha256']
        refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']]
        # 1. the audit cell's embedded policy == the guard's recomputation
        nb = json.loads(nb_path.read_text()); cell = ''.join(nb['cells'][-1]['source'])
        ns = {}; exec(compile(cell.split('\n\ndef _tb_audit_writer')[0], 'tb_audit_head', 'exec'), ns)
        pm = {}; exec(compile(ns['TB_POLICY_SRC'], 'pol', 'exec'), pm)
        logged = json.loads(json.dumps(pm['validate_sources'](ns['TB_REFERENCES'], ns['TB_REGISTRY'])))
        expected = sp.validate_sources(refs, reg)
        assert logged == expected and logged['source_policy'] == 'passed', 'embedded policy differs from the guard recomputation'
        label = ns['TB_AUDIT']['label']
        log = '\n'.join([json.dumps({'candidate': label, 'rerun': False, 'winner': label, 'track': 'B'}),
                         json.dumps({'stage': 'done', 'status': 'passed', 'molecules': 400, 'degraded': 0, 'full_limit': 0, 'pop_keys': None,
                                     'w_pop': None, 'priors': 'public stack priors, see submission_audit.json', 'pandas_imported': True}),
                         json.dumps(logged)])
        pc, done = so.pass_criteria(log, label, 400, False)
        policies = [json.loads(x) for x in log.splitlines() if x.startswith('{') and '"source_policy"' in x]
        res = {'pass_criteria': pc, 'policy_logged_equals_recomputed': policies[-1] == expected, 'colab_guard_canon_equals_patched_modules': canon_ok}
        # 2. the profile
        allow = json.loads((root / 'experiments/registry/third_party_allowlist.json').read_text())['allowed']
        al = root / 'experiments/registry/trackb_kernel_allowlist.json'
        A = types.SimpleNamespace(kernel=meta['id'], label=label, agent='claude')

        def run(entry=None, nbp=nb_path, bman=bm, mt=meta):
            al.write_text(json.dumps({'kernels': ({hashlib.sha256(nbp.read_bytes()).hexdigest(): entry} if entry else {})}))
            return so.trackb_profile(A, nbp, hashlib.sha256(nbp.read_bytes()).hexdigest(), bman, mt, done, allow)[0]
        ok_entry = {'kernel': meta['id'], 'label': label, 'reviewer': 'codex', 'review_ref': 'bus #test'}
        cases = {'reviewed': run(ok_entry), 'no_entry': run(None), 'self_review': run({**ok_entry, 'reviewer': 'claude'})}
        A.agent = 'codex'   # handoff: codex submits a claude build; a claude 'review' must still fail (reviewer == builder)
        cases['handoff_reviewer_is_builder'] = run({**ok_entry, 'reviewer': 'claude'})
        cases['handoff_reviewer_is_agent'] = run(ok_entry)
        cases['handoff_independent_reviewer'] = run({**ok_entry, 'reviewer': 'gemini'})
        A.agent = 'claude'
        nb2 = copy.deepcopy(nb); i = next(e['index'] for e in bm['external_code_cells'] if e['index'] > 5)
        nb2['cells'][i]['source'] = ''.join(nb2['cells'][i]['source']) + '\n# changed\n'
        p2 = Path(td) / 'changed.ipynb'; p2.write_text(json.dumps(nb2)); cases['changed_external_cell'] = run(ok_entry, p2)
        nb3 = copy.deepcopy(nb); j = next(e['index'] for e in bm['trackb_cells'] if e['id'] == 'tb-own-bundle')
        nb3['cells'][j]['source'] = ''.join(nb3['cells'][j]['source']) + '\nimport pandas as pd\n'
        bm3 = copy.deepcopy(bm); [e.update(sha256=hashlib.sha256(''.join(nb3['cells'][j]['source']).encode()).hexdigest()) for e in bm3['trackb_cells'] if e['index'] == j]
        p3 = Path(td) / 'pandas.ipynb'; p3.write_text(json.dumps(nb3)); bm3['notebook_sha256'] = hashlib.sha256(p3.read_bytes()).hexdigest()
        cases['tb_cell_imports_pandas'] = run(ok_entry, p3, bm3)
        cases['input_outside_inventory'] = run(ok_entry, mt={**meta, 'dataset_sources': meta['dataset_sources'] + ['someone/other-set']})
        res['profile'] = {k: {'all_pass': all(v.values()), 'failed': [c for c, x in v.items() if not x]} for k, v in cases.items()}
    expect = {'reviewed': True, 'no_entry': False, 'self_review': False, 'changed_external_cell': False, 'tb_cell_imports_pandas': False,
              'input_outside_inventory': False, 'handoff_reviewer_is_builder': False, 'handoff_reviewer_is_agent': False,
              'handoff_independent_reviewer': True}
    replaced = {'no_pandas', 'no_prior', 'own_prior_loaded'}   # replaced by the profile's own checks
    res['pass_criteria_kept_all_pass'] = all(v for k, v in res['pass_criteria'].items() if k not in replaced)
    res['as_expected'] = (res['pass_criteria_kept_all_pass'] and res['policy_logged_equals_recomputed'] and res['colab_guard_canon_equals_patched_modules']
                          and all(res['profile'][k]['all_pass'] == v for k, v in expect.items()))
    print(json.dumps(res, indent=1)); sys.exit(0 if res['as_expected'] else 1)


if __name__ == '__main__':
    main()
