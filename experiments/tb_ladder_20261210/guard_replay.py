"""Offline replay of the canonical guard's notebook-side Track B checks on the TB-ladder folders (Claude lane2, 10-12-2026).

Reads the guard code itself from a git ref (default origin/main): submit_own.py (find_kernel_metadata, trackb_profile,
PANDAS_IMPORT) and source_policy.py (validate_sources, SANPIER_INVENTORY). Nothing in the guard is modified or imported
from the working tree. Per rung it replays:
* find_kernel_metadata(kernel) over this checkout's experiments/ tree (one notebook-hash-verified match = this folder);
* the frozen-registry hash check (source_registry.json vs build_manifest.registry_sha256);
* source_policy_matches_inputs: the policy the audit cell will log (its embedded policy on its embedded references and
  registry) against validate_sources(kernel-metadata references, source_registry.json) from the guard's source_policy.py;
* trackb_profile(...) with a SIMULATED allowlist entry for this exact notebook sha (reviewer 'codex', which a real reviewer
  must still enter) and a done line declaring the public priors. The real allowlist, the kernel log, the kernel output
  audit and the bus contingencies need a finished run and are not replayed.
Usage: python3 guard_replay.py [git-ref]   (from anywhere inside the repository)
"""
import ast, hashlib, json, subprocess, sys, tempfile, types
from argparse import Namespace
from pathlib import Path

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
RUNGS = ['casmi26-tb-531-ours-l2tims', 'casmi26-ladder-r2-ens3', 'casmi26-ladder-r3-ens3-cv5', 'casmi26-ladder-r4-replicas']
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
src_of = lambda c: ''.join(c['source']) if isinstance(c['source'], list) else c['source']


def git_show(ref, path):
    return subprocess.run(['git', '-C', str(REPO), 'show', f'{ref}:{path}'], check=True, capture_output=True, text=True).stdout


def load_guard(ref, allowlist_path):
    tmp = Path(tempfile.mkdtemp(prefix='guard_replay_'))
    (tmp / 'source_policy.py').write_text(git_show(ref, 'experiments/final_notebook/source_policy.py'))
    sys.path.insert(0, str(tmp))
    tree = ast.parse(git_show(ref, 'experiments/final_notebook/submit_own.py'))
    keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in ('trackb_profile', 'find_kernel_metadata'))
            or (isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'PANDAS_IMPORT' for t in n.targets))]
    assert len(keep) == 3, [getattr(n, 'name', 'assign') for n in keep]
    g = {'json': json, 'hashlib': hashlib, 're': __import__('re'), 'Path': Path, 'ROOT': REPO, 'TRACKB_ALLOWLIST': allowlist_path,
         'file_sha256': lambda p: sha(Path(p).read_bytes())}
    exec(compile(ast.Module(body=keep, type_ignores=[]), 'submit_own.py@' + ref, 'exec'), g)
    import source_policy
    return g, source_policy, json.loads(git_show(ref, 'experiments/registry/third_party_allowlist.json'))['allowed']


def logged_policy(audit_src):
    """The policy line the audit cell prints: its embedded policy source on its embedded references and registry."""
    tree = ast.parse(audit_src); ns = {}
    body = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)) or (isinstance(n, ast.Assign) and any(
        getattr(t, 'id', '') in ('TB_AUDIT', 'TB_REFERENCES', 'TB_REGISTRY', 'TB_POLICY_SRC') for t in n.targets))]
    exec(compile(ast.Module(body=body, type_ignores=[]), 'audit_cell', 'exec'), ns)
    pm = types.ModuleType('tb_source_policy'); exec(compile(ns['TB_POLICY_SRC'], 'tb_source_policy', 'exec'), pm.__dict__)
    return pm.validate_sources(ns['TB_REFERENCES'], ns['TB_REGISTRY']), ns['TB_AUDIT']['label']


def main():
    ref = sys.argv[1] if len(sys.argv) > 1 else 'origin/main'
    allow_tmp = Path(tempfile.mkdtemp(prefix='guard_replay_allow_')) / 'trackb_kernel_allowlist.json'
    g, sp, third_allow = load_guard(ref, allow_tmp)
    results = {}
    for rung in RUNGS:
        d = HERE / 'kaggle' / rung; meta = json.loads((d / 'kernel-metadata.json').read_text())
        man = json.loads((d / 'build_manifest.json').read_text()); nb_path = d / meta['code_file']; nb_sha = sha(nb_path.read_bytes())
        found = g['find_kernel_metadata'](meta['id'])
        reg_bytes = (d / 'source_registry.json').read_bytes()
        refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']]
        expected = sp.validate_sources(refs, json.loads(reg_bytes))
        audit = [c for c in json.loads(nb_path.read_text())['cells'] if c.get('id') == 'tb-audit-writer']
        logged, label = logged_policy(src_of(audit[0]))
        allow_tmp.write_text(json.dumps({'kernels': {nb_sha: {'kernel': meta['id'], 'label': label, 'reviewer': 'codex'}}}))
        a = Namespace(kernel=meta['id'], label=label, agent='claude')
        checks, info = g['trackb_profile'](a, nb_path, nb_sha, man, meta, {'priors': 'public priors (declared)', 'pop_keys': None}, third_allow)
        checks.update({'find_kernel_metadata_resolves_this_folder': found.resolve() == (d / 'kernel-metadata.json').resolve(),
                       'registry_hash_matches_manifest': sha(reg_bytes) == man.get('registry_sha256'),
                       'source_policy_passed': logged.get('source_policy') == 'passed',
                       'source_policy_matches_inputs': logged == expected})
        results[rung] = {'kernel': meta['id'], 'label': label, 'notebook_sha256': nb_sha, 'all_pass': all(checks.values()),
                         'checks': checks, 'unbound_code_cells': info['unbound_code_cells'],
                         'tb_cells_importing_pandas': info['tb_cells_importing_pandas'], 'third_party_inputs': len(info['third_party_inputs'])}
    print(json.dumps({'guard_ref': ref, 'guard_commit': subprocess.run(['git', '-C', str(REPO), 'rev-parse', ref], capture_output=True, text=True).stdout.strip(),
                      'simulated': 'allowlist entry (reviewer codex) and done line; kernel log, output audit and bus checks need a finished run',
                      'rungs': results}, indent=1))
    return all(r['all_pass'] for r in results.values())


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
