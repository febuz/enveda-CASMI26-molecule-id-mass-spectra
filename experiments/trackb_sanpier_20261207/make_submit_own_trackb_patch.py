"""Regenerate submit_own_trackb_profile.patch against the current canonical submit_own.py (Claude, 7 December 2026).

The guard moves (PR #114 put the V39a recipe contract into submit_own on main 899301f), so the Track B profile is written as
anchored edits and re-diffed against whatever base is given, instead of hand-maintaining a diff.
Usage: python3 make_submit_own_trackb_patch.py BASE_SUBMIT_OWN_PY OUT_PATCH   (diff paths a/ b/experiments/final_notebook/submit_own.py)
"""
import difflib, re, sys
from pathlib import Path

PROFILE_FN = '''TRACKB_ALLOWLIST = ROOT/'experiments/registry/trackb_kernel_allowlist.json'
PANDAS_IMPORT = re.compile(r'^\\s*(import\\s+pandas\\b|from\\s+pandas\\b)|import\\s+[\\w ,]*\\bpandas\\b', re.M)


def trackb_profile(a, nb_path, nb_sha, build_manifest, meta, done, allowlist):
    """Track B profile: exact reviewed notebook SHAs only, no global relaxation (Codex review #1914).

    Replaces exactly three default checks; every other check (commit mode, winner, done passed for all molecules, degraded 0,
    full_limit 0, no Traceback, source policy logged == recomputed, kernel output audit, recipe contract, contingencies)
    stays unchanged:
    * no_third_party_dataset -> trackb_inputs_in_inventory: third-party inputs on the allowlist or in the frozen sanpier
      inventory (source_policy.SANPIER_INVENTORY, proposal source_policy_trackb.patch);
    * no_pandas -> trackb_cells_manifest_bound: every code cell is a verbatim third-party cell listed in the build manifest
      (external_code_cells, sha256) or a Track B cell (id tb-*, listed in trackb_cells) that does not import pandas;
    * no_prior / own_prior_loaded -> trackb_priors_declared: the public priors are declared in the done line (pop_keys null).
    Plus: the notebook sha is in the reviewed Track B allowlist for this kernel and label, entered by a reviewer who is
    neither --agent nor the build manifest's builder (also under a handoff), and the build manifest marks track B for this
    exact notebook.
    """
    from source_policy import SANPIER_INVENTORY
    entry = json.loads(TRACKB_ALLOWLIST.read_text(encoding='utf-8')).get('kernels', {}).get(nb_sha) or {}
    nb = json.loads(nb_path.read_text(encoding='utf-8'))
    src = lambda c: ''.join(c['source']) if isinstance(c['source'], list) else c['source']
    sh = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()
    ext = {x['index']: x['sha256'] for x in build_manifest.get('external_code_cells', [])}
    tbc = {x['index']: x['sha256'] for x in build_manifest.get('trackb_cells', [])}
    unbound, tb_pandas = [], []
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] != 'code':
            continue
        h = sh(src(c))
        if ext.get(i) == h:
            continue
        if tbc.get(i) == h and str(c.get('id', '')).startswith('tb-'):
            if PANDAS_IMPORT.search(src(c)):
                tb_pandas.append(i)
            continue
        unbound.append(i)
    third = [d for d in meta['dataset_sources'] + meta['kernel_sources'] if not d.startswith('develuse/')]
    checks = {
        'trackb_exact_sha_reviewed': bool(entry) and entry.get('kernel') == a.kernel and entry.get('label') == a.label
                                     and bool(build_manifest.get('builder'))
                                     and entry.get('reviewer') not in (None, '', a.agent, build_manifest.get('builder')),
        'trackb_manifest_matches': build_manifest.get('track') == 'B' and build_manifest.get('notebook_sha256') == nb_sha,
        'trackb_inputs_in_inventory': all(d in allowlist or d in SANPIER_INVENTORY for d in third),
        'trackb_cells_manifest_bound': bool(ext) and not unbound and not tb_pandas,
        'trackb_priors_declared': bool(done.get('priors')) and done.get('pop_keys') is None,
    }
    info = {'allowlist_entry': entry, 'third_party_inputs': third, 'unbound_code_cells': unbound, 'tb_cells_importing_pandas': tb_pandas,
            'replaced_default_checks': ['no_third_party_dataset', 'no_pandas', 'no_prior/own_prior_loaded']}
    return checks, info


def find_kernel_metadata(kernel):'''

PROFILE_HOOK = '''    trackb_info = None
    if a.profile == 'trackb':
        if a.expect_prior:
            raise SystemExit('--profile trackb declares the public priors; --expect-prior does not apply')
        tb_checks, trackb_info = trackb_profile(a, nb_path, nb_sha, build_manifest, meta, done, _allow)
        for k in ('no_third_party_dataset', 'no_pandas', 'no_prior', 'own_prior_loaded'):
            checks.pop(k, None)
        checks.update(tb_checks)
        third_party_used = {d: _allow.get(d, 'sanpier inventory (owner exception 07-12, Track B)') for d in trackb_info['third_party_inputs']}
'''


def main():
    base_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    s = base = base_path.read_text()

    def rep(old, new, count=1):
        nonlocal s
        assert s.count(old) == count, (old[:90], s.count(old)); s = s.replace(old, new)
    rep('''     builder == --agent (unless explicit verified --handoff-offset from builder on AgentBus), and reviewer != --agent.
''', '''     builder == --agent (unless explicit verified --handoff-offset from builder on AgentBus), and reviewer != --agent.
  7. --profile trackb (owner 07-12: the sanpier stack in at most 1 of the 2 finals; Codex design review bus #1914):
     only for a notebook sha listed in experiments/registry/trackb_kernel_allowlist.json by a reviewer who is neither
     --agent nor the builder.
     It replaces exactly three default checks and keeps every other one (see trackb_profile below).
''')
    rep('[--claim-wait-minutes 10] [--dry-run]', '[--claim-wait-minutes 10] [--profile trackb] [--dry-run]')
    rep('def find_kernel_metadata(kernel):', PROFILE_FN)
    rep("p.add_argument('--dry-run', action='store_true')\n",
        "p.add_argument('--dry-run', action='store_true')\n"
        "    p.add_argument('--profile', choices=['default', 'trackb'], default='default', help='trackb: reviewed exact-SHA Track B kernels only (see trackb_profile)')\n")
    rep('''        checks['source_policy_matches_inputs'] = bool(policies) and policies[-1] == expected_policy
''', '''        checks['source_policy_matches_inputs'] = bool(policies) and policies[-1] == expected_policy
''' + PROFILE_HOOK)
    n = len(re.findall(r"'source_policy_snapshot_comparison': snapshot_policy(?:, 'feature_recipe_contract': recipe_details)?\}", s))
    assert n == 2, n
    s = re.sub(r"('source_policy_snapshot_comparison': snapshot_policy(?:, 'feature_recipe_contract': recipe_details)?)\}",
               r"\1, 'profile': a.profile, 'trackb_profile': trackb_info}", s)
    rep('''diagnostic window {lo}-{hi}'
''', '''diagnostic window {lo}-{hi}'
        if a.profile == 'trackb':
            msg = f'{a.label}: Track B (public sanpier stack, owner exception 07-12; public priors), see receipt; diagnostic window {lo}-{hi}'
''')
    compile(s, 'submit_own_trackb', 'exec')
    d = difflib.unified_diff(base.splitlines(True), s.splitlines(True), 'a/experiments/final_notebook/submit_own.py',
                             'b/experiments/final_notebook/submit_own.py')
    import hashlib
    hdr = (f'PROPOSAL (Claude, 2026-12-07; owner GO 07-12 on the Track B guard route) for Codex review and the owner guard sync. Not applied.\n'
           f'Base: experiments/final_notebook/submit_own.py sha256 {hashlib.sha256(base.encode()).hexdigest()} '
           f'(regenerate with make_submit_own_trackb_patch.py if the base moves).\n\n')
    out.write_text(hdr + ''.join(d))
    print(out, hashlib.sha256(out.read_bytes()).hexdigest()[:16], 'patched sha', hashlib.sha256(s.encode()).hexdigest()[:16])


if __name__ == '__main__':
    main()
