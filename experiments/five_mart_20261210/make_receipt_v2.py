"""Assemble experiments/five_mart_20261210/build_receipt_v2.json (Claude, 10-12-2026). Usage: S=BUILD_DIR make_receipt_v2.py SMOKE_A_JSON [SMOKE_B_JSON]"""
import hashlib, json, os, subprocess, sys, types, ast
from pathlib import Path

REPO = Path('/Users/develuse/Kaggle/CASMI/worktrees/claude-verbeteringen-20261209')
F = REPO / 'experiments/five_mart_20261210'
S = Path(__import__('os').environ.get('S', '/private/tmp/claude-501/-Users-develuse/1ea748ad-32b0-4b20-811e-fbe9a7d250b1/scratchpad/v2'))   # dir with build_{safe,riskon}.json
sys.path.insert(0, str(REPO / 'experiments/final_notebook')); sys.path.insert(0, str(F))
from source_policy import validate_sources
import v39ag_port as VP

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
rec = {'generated_utc': subprocess.run(['date', '-u', '+%Y-%m-%dT%H:%M:%SZ'], capture_output=True, text=True).stdout.strip(),
       'builder': 'claude', 'git_head': subprocess.run(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip(),
       'scripts_sha256': {n: sha(F / n) for n in ('build_5mart.py', 'v39ag_port.py', 'make_5mart_kernel.py', 'smoke_tail_v39ag.py', 'prepare_5mart_push.sh', 'make_receipt_v2.py', 'README_V2.md')},
       'inputs': {'safe_max_notebook': 'experiments/finalists_20261208/kaggle/finalist-1-safe-max/finalist-1-safe-max.ipynb',
                  'riskon_rc9_10_notebook': '/Users/develuse/Kaggle/CASMI/CASMI2026_wt_claude/experiments/finalists_20261208/kaggle/finalist-2-riskon-rc9-10/notebook.ipynb',
                  'catalog_subset_sha256': '69a57d511825ccca39edbe285f7899393894d0f4d8051f2d23d33e34ca35bfb6'},
       'profiles': {}}
for P, slug in (('safe', 'v39cd-safe-5mart'), ('riskon', 'v39ce-riskon-5mart')):
    d = F / f'kaggle_{P}_v2'; b = json.loads((S / f'build_{P}.json').read_text())
    md = json.loads((d / 'kernel-metadata.json').read_text()); reg = json.loads((d / 'source_registry.json').read_text())
    rep = validate_sources(md['dataset_sources'] + md['kernel_sources'] + ['competition:' + c for c in md['competition_sources']], reg)
    nb = json.loads((d / f'{slug}.ipynb').read_text())
    i2 = next(i for i, c in enumerate(nb['cells']) if ''.join(c['source']).startswith('source_registry = {'))
    lines = ''.join(nb['cells'][i2]['source']).splitlines()
    emb = ast.literal_eval(lines[0][len('source_registry = '):]); l6 = next(l for l in lines if 'sp.validate_sources(' in l)
    lst = ast.literal_eval(l6[l6.index('['):l6.rindex(']') + 1]); l1 = lines[1]
    m = types.ModuleType('sp'); exec(compile(ast.literal_eval(l1[l1.index('.write_text(') + len('.write_text('):l1.rindex(')')]), 'sp', 'exec'), m.__dict__)
    comp = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and not (lambda s: (compile(s, 'c', 'exec'), True)[1])(''.join(c['source']))]
    assert nb['cells'][1]['cell_type'] == 'code'
    rec['profiles'][P] = {
        'folder': str(d.relative_to(REPO)), 'kernel_id': md['id'], 'enable_gpu': md['enable_gpu'], 'machine_shape': md.get('machine_shape'),
        'files_sha256': {p.name: sha(p) for p in sorted(d.iterdir()) if p.is_file()},
        'notebook_sha256': sha(d / f'{slug}.ipynb'), 'build': b,
        'source_policy_kernel_registry': {k: rep.get(k) for k in ('source_policy', 'track', 'owner_exception_sanpier', 'registry_sha256')} | {'checked_sources': len(rep['checked_sources'])},
        'source_policy_embedded_in_notebook': m.validate_sources(lst, emb)['source_policy'],
        'compile_failures': comp, 'cells': len(nb['cells']),
        'pandas_export_assert_present': ''.join(''.join(c['source']) for c in nb['cells']).count('assert _audit["pandas_imported"] is False') == 1,
        'dataset_sources': md['dataset_sources'], 'kernel_sources': md['kernel_sources']}
DS = F / 'datasets'
rec['datasets'] = {'must_create_private': {
                       slug: {'folder': str((DS / slug.split('/')[1]).relative_to(REPO)),
                              'files_sha256': json.loads((DS / slug.split('/')[1] / 'MANIFEST.json').read_text()),
                              'isPrivate': json.loads((DS / slug.split('/')[1] / 'dataset-metadata.json').read_text())['isPrivate']}
                       for slug in (VP.V39AG_DATASET, VP.RUNTIME_DATASET)},
                   'existing_not_mounted': {VP.V39AG_DATASET_NOFIX: 'original V39ag nofix models (spec d9713067, with pop_e1/coconut); replaced by the nopope1 variant (main session 10-12)'},
                   'removed': ['develuse/casmi26-e6-ranker-5mart (E6; never created)', 'E1U (main session 10-12; never staged)'],
                   'git': 'experiments/five_mart_20261210/datasets/.gitignore = * keeps the staged binaries (wheel, models) out of Git'}
rec['time_guard'] = {'budget_s': 30600, 'first_code_cell': 'NB_T0 = time.monotonic() after the imports of cell 1',
                     'stage_8b_estimate': '0.0065 s x CTX.candidates.height + 300 s (V39ca CPU kernel 2942 s / 503k rows = 5.85 ms/row, +10% ltims); Safe ~1.1M rows ~7.45 ks, RiskOn ~1.2M ~8.1 ks',
                     'stage_10b_v39ag_estimate_s': VP.EST_S, 'hub_strict_fail_fast': 'relaxed only when 8b was skipped by the guard',
                     'finalize_and_export': 'always run'}
rec['notes'] = {
    'cells_changed_indices': 'keys in profiles.*.build.cells_changed are Safe-Max cell positions, before the 5 Stage-10b cells are inserted at index 24; in the output notebooks the 10b cells are 24-28 and Stage 11 is cell 30 (riskon additionally takes cells 0, 3 and the hub markdown 20 from RC9-10)',
    'visible_test_changes': 'on the visible test the library shield holds 388/400 molecules (lib_max q10/50/90 = 1.0: library self-matches), so only 12 lists change (257 positions in ranks 2-25); without the shield V39ag would reorder 400/400 (8288 positions). This is the shield working, not a wiring gap.',
    'node2_timings': 'node2 smoke timings are upper bounds: load average 137-168 on 96 cores, nice 10, 4 pinned cores; import probe there: zero-pandas guard 48.6 s, xgboost 159.4 s, lightgbm 321.8 s, catboost probe ~5 min. On Kaggle these imports take seconds. Stage 10b = C2 (imports, constant) + C3 (dump read: grows with pool size, 383k rows here, ~1.0-1.2M on 5mart) + C4 (fixed ~40k cut rows); EST_S 900 s keeps a wide margin.',
    'prepare_5mart_push.sh': 'rewritten as the v2 chain (build, kernel folders, both policy checks) with no Kaggle API calls; the E6 upload chain is gone',
    'check_after_commit_run': ['submission_audit.json["v39ag"]: applied, degraded, catboost_child_ok, catboost_child, versions, ensemble_used, loaded_sha256',
                               'submission_audit.json["time_guard"]["skipped"] (must be empty)',
                               'submission_audit.json["finalize"]["tail_compose"]: n_shielded, v39ag_applied, lists_changed, shadow_*, top1_changed == 0',
                               'pandas_imported False (asserted)', '/kaggle/working/tail_compose_per_molecule.jsonl (400 lines)'],
}
rec['smoke'] = {'input': 'node2 five_mart_20261210/smoke_post5/max_out (Safe-Max Kaggle output on the visible test: e5_dump 382,981 rows, 400 molecules; '
                          'production order = its molecule_detail.jsonl = its submission.csv)'}
for arg in sys.argv[1:]:   # label=path
    lab, f = arg.split('=', 1); rec['smoke'][lab] = json.loads(Path(f).read_text())
if os.environ.get('SMOKED_NB'):   # the smoked notebook: its tail code cells must equal the shipped ones
    h = lambda c: hashlib.sha256(''.join(c['source']).encode()).hexdigest()
    sm = json.loads(Path(os.environ['SMOKED_NB']).read_text())['cells']
    rec['smoke']['smoked_notebook_sha256'] = sha(os.environ['SMOKED_NB'])
    for P, slug in (('safe', 'v39cd-safe-5mart'), ('riskon', 'v39ce-riskon-5mart')):
        cur = json.loads((F / f'kaggle_{P}_v2' / f'{slug}.ipynb').read_text())['cells']
        rec['smoke'][f'tail_code_cells_identical_to_smoked_{P}'] = all(h(cur[i]) == h(sm[i]) for i in (25, 26, 27, 28, 30))
(F / 'build_receipt_v2.json').write_text(json.dumps(rec, indent=1) + '\n')
print(json.dumps({P: {k: rec['profiles'][P][k] for k in ('notebook_sha256', 'source_policy_kernel_registry', 'source_policy_embedded_in_notebook', 'compile_failures')} for P in rec['profiles']}, indent=1))
