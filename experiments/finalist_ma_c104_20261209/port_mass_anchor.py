"""Port Codex's C1-01 instrument mass anchor (commit 4cffcdac) into the modules embedded in a finalist notebook.

The finalist notebooks embed their own copies of casmi_final.py and competition_safe_inference.py in a
`_BASE_MODULES` dict. Those copies come from V39ac and differ from main, so the upstream diff is applied
change unit by change unit: every removed block must occur exactly once in the embedded file, and a pure
addition is inserted after its context line, which must also occur exactly once. Any mismatch stops the port.

Usage:
  python3 port_mass_anchor.py --notebook IN.ipynb --out OUT.ipynb --repo REPO [--gate 999]
Writes OUT.ipynb and prints a JSON receipt (hashes of the old and new modules, number of units applied).
"""
import argparse
import ast
import hashlib
import json
import subprocess
from pathlib import Path

COMMIT = '4cffcdac2863fb74e248eaac269109756f06a867'
CF_PATH = 'experiments/final_notebook/casmi_final.py'
CSI_PATH = 'experiments/generalization_20261118/competition_safe_inference.py'


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def git(repo, *args):
    return subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True, text=True).stdout


def change_units(diff_text):
    """Yield (context_before, removed, added) per contiguous change inside each hunk."""
    units, context, removed, added = [], [], [], []

    def flush():
        nonlocal removed, added, context
        if removed or added:
            units.append(('\n'.join(context), removed, added))
            context = []
        removed, added = [], []

    for line in diff_text.split('\n'):
        if line.startswith(('diff ', 'index ', '--- ', '+++ ')):
            continue
        if line.startswith('@@'):
            flush(); context = []
        elif line.startswith('-'):
            if added and not removed:
                flush()
            removed.append(line[1:])
        elif line.startswith('+'):
            added.append(line[1:])
        elif line.startswith(' '):
            flush(); context.append(line[1:])
    flush()
    return units


def apply_units(text, units):
    for context, removed, added in units:
        if removed:
            old = '\n'.join(removed)
            if text.count(old) != 1:
                raise SystemExit(f'removed block occurs {text.count(old)} times: {old[:120]!r}')
            text = text.replace(old, '\n'.join(added))
        else:
            lines = context.split('\n')
            # Longest unique suffix of the preceding context; the embedded copy may differ further up.
            anchor = next((a for a in ('\n'.join(lines[k:]) + '\n' for k in range(len(lines)))
                           if a.strip() and text.count(a) == 1), None)
            if anchor is None:
                raise SystemExit(f'no unique context before an addition: {context!r}')
            text = text.replace(anchor, anchor + '\n'.join(added) + '\n')
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--notebook', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--gate', type=float, default=None, help='Optional new rank1_swap_margin_gate in the CFG literal')
    ap.add_argument('--label', default=None, help='Optional new candidate label in the CFG literal')
    ap.add_argument('--leader-col', default=None, help='Optional leader column for finalize_cascade_and_late_dedup (default stays e5_unbiased)')
    a = ap.parse_args()

    nb = json.loads(a.notebook.read_text(encoding='utf-8'))
    receipt = {'source_notebook_sha256': hashlib.sha256(a.notebook.read_bytes()).hexdigest(), 'upstream_commit': COMMIT}

    # 1. Embedded modules.
    idx = next(i for i, c in enumerate(nb['cells']) if '_BASE_MODULES = {' in ''.join(c['source']))
    src = ''.join(nb['cells'][idx]['source'])
    node = next(n for n in ast.parse(src).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == '_BASE_MODULES')
    modules = ast.literal_eval(node.value)
    cf_old, csi_old = modules['casmi_final.py'], modules['competition_safe_inference.py']
    cf_units = change_units(git(a.repo, 'diff', '-U3', f'{COMMIT}^', COMMIT, '--', CF_PATH))
    csi_units = change_units(git(a.repo, 'diff', '-U3', f'{COMMIT}^', COMMIT, '--', CSI_PATH))
    modules['casmi_final.py'] = apply_units(cf_old, cf_units)
    modules['competition_safe_inference.py'] = apply_units(csi_old, csi_units)
    for name in ('casmi_final.py', 'competition_safe_inference.py'):
        compile(modules[name], name, 'exec')
    assert '--instrument-mass-anchor' in modules['casmi_final.py'] and 'def estimate_neutral_mass' in modules['competition_safe_inference.py']
    lines = src.split('\n')
    start, end = node.lineno - 1, node.end_lineno
    body = '_BASE_MODULES = {\n' + ''.join(f'    {k!r}: {v!r},\n' for k, v in modules.items()) + '}'
    new_src = '\n'.join(lines[:start] + [body] + lines[end:])
    compile(new_src, 'cell', 'exec')
    nb['cells'][idx]['source'] = new_src.splitlines(keepends=True)
    receipt.update(modules_cell=idx, casmi_final={'old_sha256': sha(cf_old), 'new_sha256': sha(modules['casmi_final.py']), 'units': len(cf_units)},
                   competition_safe_inference={'old_sha256': sha(csi_old), 'new_sha256': sha(modules['competition_safe_inference.py']), 'units': len(csi_units)})

    # 2. Stage 5: pass the option to casmi_final.main().
    idx5 = next(i for i, c in enumerate(nb['cells']) if '_cf_args = [' in ''.join(c['source']))
    s5 = ''.join(nb['cells'][idx5]['source'])
    if '--instrument-mass-anchor' not in s5:
        assert s5.count('_cf_args = [') == 1
        s5 = s5.replace('_cf_args = [', '_cf_args = [\n    "--instrument-mass-anchor",', 1)
    s5 = s5.replace('"seconds": CTX.stage_timings["5_casmi_final_inprocess"]}',
                    '"seconds": CTX.stage_timings["5_casmi_final_inprocess"], "instrument_mass_anchor": "--instrument-mass-anchor" in _cf_args}')
    compile(s5, 'stage5', 'exec')
    nb['cells'][idx5]['source'] = s5.splitlines(keepends=True)
    receipt['stage5_cell'] = idx5

    # 3. Optional gate in the CFG literal (read by the finalize stage).
    if a.gate is not None:
        idxc = next(i for i, c in enumerate(nb['cells']) if "'rank1_swap_margin_gate':" in ''.join(c['source']) and 'CFG = {' in ''.join(c['source']))
        sc = ''.join(nb['cells'][idxc]['source'])
        cut = sc.index("'rank1_swap_margin_gate':")
        old_line = sc[cut:sc.index('\n', cut)]
        sc = sc.replace(old_line, f"'rank1_swap_margin_gate': {a.gate},", 1)
        compile(sc, 'cfg', 'exec')
        nb['cells'][idxc]['source'] = sc.splitlines(keepends=True)
        receipt['gate'] = {'cell': idxc, 'old': old_line, 'new': a.gate}

    if a.label:
        idxl = next(i for i, c in enumerate(nb['cells']) if "CFG = {'candidate':" in ''.join(c['source']))
        sl = ''.join(nb['cells'][idxl]['source'])
        cut = sl.index("CFG = {'candidate':"); old_label = sl[cut:sl.index(',', cut)]
        sl = sl.replace(old_label, f"CFG = {{'candidate': {a.label!r}", 1)
        compile(sl, 'cfg', 'exec'); nb['cells'][idxl]['source'] = sl.splitlines(keepends=True)
        receipt['label'] = {'cell': idxl, 'old': old_label, 'new': a.label}

    # 4. Optional: let another channel lead rank 1 in the final step (Safe v3 locks rank 1 to the E5 leader).
    if a.leader_col:
        idxf = next(i for i, c in enumerate(nb['cells']) if 'CTX.finalize_cascade_and_late_dedup(' in ''.join(c['source']))
        sf = ''.join(nb['cells'][idxf]['source'])
        assert sf.count('leader_col="e5_unbiased"') == 1, 'leader argument not found exactly once'
        sf = sf.replace('leader_col="e5_unbiased"', f'leader_col="{a.leader_col}"')
        compile(sf, 'finalize', 'exec')
        nb['cells'][idxf]['source'] = sf.splitlines(keepends=True)
        receipt['leader'] = {'cell': idxf, 'old': 'e5_unbiased', 'new': a.leader_col}

    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    receipt['out_notebook_sha256'] = hashlib.sha256(a.out.read_bytes()).hexdigest()
    print(json.dumps(receipt, indent=1))


if __name__ == '__main__':
    main()
