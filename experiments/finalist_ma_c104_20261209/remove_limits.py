#!/usr/bin/env python3
"""Batch 3 (owner 09-12: "alle limitaties wegnemen"): remove the pool limits of Safe v3 that can go within the runtime.

Input: a finalist notebook with the casmi_final driver embedded in `_BASE_MODULES` (cell 7). Intended base: Safe-MA-C104
(mass anchor 4cffcdac + Stage 10b c104). Every edit is an exact-once source replacement; the script fails if an anchor is
missing or occurs more than once. No pandas.

Edits in the embedded casmi_final.py (see BATCH3_LIMITS_INVENTORY.md):
  A2  no 30,000-row PubChem pre-trim (top 20k by pop + the first 10k pop-0 rows in mass order); every window row is scored.
  A4  PubChem channel also for molecules without FPNet probabilities: the selection then ranks by pop alone.
  A3  pop-0 quota scales with K: max(75, K // 4) instead of 75.
  A8  CSI bit prior on every unique library SMILES (--csi-max 0) instead of a 25,000 sample.
  log window sizes, windows > 30k and molecules without FPNet probabilities in the done report.
Edits in the notebook:
  A1  CFG pubchem_k2 = --k2 (default 1500); CFG label; --csi-max 0 passed to casmi_final.
  V3  optional (--signed-ppm PATCHFILE): Claude session 2's signed-ppm patch (a912b56c) on the embedded
      shared_matrix_runtime.py and on the calibration call.

Usage: remove_limits.py --notebook IN.ipynb --out OUT.ipynb --label LABEL [--k2 1500] [--signed-ppm v3_signed_ppm_patch.py]
"""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def once(src, old, new, what):
    n = src.count(old)
    if n != 1:
        raise AssertionError(f'{what}: anchor found {n}x, expected exactly 1')
    return src.replace(old, new)


CF_EDITS = [
    ('A2 window log list',
     "nexp = []; npc = []; nt2 = []",
     "nexp = []; npc = []; nt2 = []; pcw = []; pc_noprob = []"),
    ('A4 channel condition',
     "if a.pubchem_layer is not None and mid in probs:",
     "if a.pubchem_layer is not None:   # batch3 A4: also without FPNet probabilities (pop-only selection)"),
    ('A4 probabilities',
     "pr = next(iter(probs[mid].values())) if 'ens' not in probs[mid] else probs[mid]['ens']; psum = float(pr.sum())",
     "pr = (next(iter(probs[mid].values())) if 'ens' not in probs[mid] else probs[mid]['ens']) if mid in probs else None; "
     "psum = float(pr.sum()) if pr is not None else 0.0\n"
     "                    if pr is None:\n"
     "                        pc_noprob.append(mid)"),
    ('A2 pre-trim',
     "                    if w.height > 30000:   # memory/time bound for extreme windows: keep the best-documented 30k\n"
     "                        _w_pop = w.filter(pl.col('pop').fill_null(0.0) > 0).sort('pop', descending=True).head(20000); "
     "_w_c3 = w.filter(pl.col('pop').fill_null(0.0) <= 0).head(10000); w = pl.concat([_w_pop, _w_c3], how='vertical')\n",
     "                    pcw.append(int(w.height))   # batch3 A2: no 30k pre-trim; every window row is scored\n"),
    ('A4 fp score without probabilities',
     "on = list(PCGEN.GetFingerprint(mm).GetOnBits()); inter = float(pr[on].sum()); sc[i] = inter/(psum+len(on)-inter+1e-6)",
     "if pr is not None:\n"
     "                                on = list(PCGEN.GetFingerprint(mm).GetOnBits()); inter = float(pr[on].sum()); "
     "sc[i] = inter/(psum+len(on)-inter+1e-6)"),
    ('A3 pop-0 quota',
     "np.argsort(-sc[_c3_idx])[:min(75, len(_c3_idx))]",
     "np.argsort(-sc[_c3_idx])[:min(max(75, pc_k // 4), len(_c3_idx))]"),
    ('A8 argument',
     "ap.add_argument('--pubchem-k2', type=int, default=0)",
     "ap.add_argument('--pubchem-k2', type=int, default=0)\n"
     "    ap.add_argument('--csi-max', type=int, default=25000, help='batch3 A8: CSI prior sample size (0 = every unique library SMILES)')"),
    ('A8 sample',
     "if len(_uniq_ref) > 25000:\n            _ix_csi = _rng_csi.choice(len(_uniq_ref), size=25000, replace=False)",
     "if a.csi_max > 0 and len(_uniq_ref) > a.csi_max:\n            _ix_csi = _rng_csi.choice(len(_uniq_ref), size=a.csi_max, replace=False)"),
    ('done report',
     "'pubchem_median_per_molecule': float(np.median(npc)",
     "'pubchem_window_max': int(max(pcw)) if pcw else 0, 'pubchem_window_median': float(np.median(pcw)) if pcw else 0., "
     "'pubchem_windows_over_30k': int(sum(1 for x_ in pcw if x_ > 30000)), 'pubchem_no_fpnet_probs': len(pc_noprob), "
     "'pubchem_k2': a.pubchem_k2, 'csi_max': a.csi_max, 'pubchem_median_per_molecule': float(np.median(npc)"),
]


def module_dicts(src):
    out = {}
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Dict) and \
                any(isinstance(k, ast.Constant) and str(k.value).endswith('.py') for k in n.value.keys):
            out[n.targets[0].id] = n
    return out


def rewrite_dict(src, node, name, modules):
    lines = src.split('\n')
    body = f'{name} = {{\n' + ''.join(f'    {k!r}: {v!r},\n' for k, v in modules.items()) + '}'
    return '\n'.join(lines[:node.lineno - 1] + [body] + lines[node.end_lineno:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--notebook', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--label', required=True)
    ap.add_argument('--k2', type=int, default=1500)
    ap.add_argument('--signed-ppm', type=Path, default=None)
    a = ap.parse_args()
    nb = json.loads(a.notebook.read_text(encoding='utf-8'))
    src_of = lambda i: ''.join(nb['cells'][i]['source'])
    set_src = lambda i, s: nb['cells'][i].__setitem__('source', s.splitlines(keepends=True))
    receipt = {'source_notebook_sha256': hashlib.sha256(a.notebook.read_bytes()).hexdigest(), 'k2': a.k2, 'label': a.label}

    # 1. Embedded modules (cell with _BASE_MODULES and _MODULAR_LIBS).
    idx = next(i for i, c in enumerate(nb['cells']) if '_BASE_MODULES = {' in ''.join(c['source']))
    src = src_of(idx)
    dicts = module_dicts(src)
    base = ast.literal_eval(dicts['_BASE_MODULES'].value)
    cf_old = base['casmi_final.py']; cf = cf_old
    assert '--instrument-mass-anchor' in cf, 'base must carry the C1-01 mass anchor (Safe-MA-C104)'
    for what, old, new in CF_EDITS:
        cf = once(cf, old, new, what)
    compile(cf, 'casmi_final.py', 'exec')
    base['casmi_final.py'] = cf
    receipt['casmi_final'] = {'old_sha256': sha(cf_old), 'new_sha256': sha(cf), 'edits': [w for w, _, _ in CF_EDITS]}
    libs = None
    if a.signed_ppm:
        spec = importlib.util.spec_from_file_location('v3_signed_ppm_patch', a.signed_ppm); v3 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(v3)
        libs = ast.literal_eval(dicts['_MODULAR_LIBS'].value)
        smr_old = libs['shared_matrix_runtime.py']; libs['shared_matrix_runtime.py'] = v3.apply_smr(smr_old)
        compile(libs['shared_matrix_runtime.py'], 'shared_matrix_runtime.py', 'exec')
        receipt['v3_signed_ppm'] = {'patch_sha256': hashlib.sha256(a.signed_ppm.read_bytes()).hexdigest(),
                                    'smr_old_sha256': sha(smr_old), 'smr_new_sha256': sha(libs['shared_matrix_runtime.py'])}
    # Rewrite the later dict first so the earlier node's line numbers stay valid.
    for name in sorted(dicts, key=lambda k: -dicts[k].lineno):
        if name == '_BASE_MODULES':
            src = rewrite_dict(src, dicts[name], name, base)
        elif name == '_MODULAR_LIBS' and libs is not None:
            src = rewrite_dict(src, dicts[name], name, libs)
    compile(src, 'modules_cell', 'exec')
    set_src(idx, src); receipt['modules_cell'] = idx

    # 2. V3 calibration call.
    if a.signed_ppm:
        ic = next(i for i, c in enumerate(nb['cells']) if v3.CALL_OLD in ''.join(c['source']))
        set_src(ic, v3.apply_call(src_of(ic))); receipt['v3_signed_ppm']['call_cell'] = ic

    # 3. CFG: K2 and label.
    ic = next(i for i, c in enumerate(nb['cells']) if "'pubchem_k2':" in ''.join(c['source']) and 'CFG = {' in ''.join(c['source']))
    s = src_of(ic)
    old_k2 = next(ln.strip() for ln in s.splitlines() if "'pubchem_k2':" in ln)
    s = once(s, old_k2, f"'pubchem_k2': {a.k2},", 'CFG pubchem_k2')
    old_label = s[s.index("CFG = {'candidate':"):].split(',', 1)[0]
    s = once(s, old_label, f"CFG = {{'candidate': {a.label!r}", 'CFG label')
    compile(s, 'cfg', 'exec'); set_src(ic, s)
    receipt['cfg'] = {'cell': ic, 'old_k2': old_k2, 'old_label': old_label}

    # 4. Stage 5: pass --csi-max 0.
    i5 = next(i for i, c in enumerate(nb['cells']) if '_cf_args = [' in ''.join(c['source']))
    s5 = once(src_of(i5), '_cf_args = [', '_cf_args = [\n    "--csi-max", "0",', 'stage-5 args')
    compile(s5, 'stage5', 'exec'); set_src(i5, s5); receipt['stage5_cell'] = i5

    a.out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    receipt['out_notebook_sha256'] = hashlib.sha256(a.out.read_bytes()).hexdigest()
    print(json.dumps(receipt, indent=1))


if __name__ == '__main__':
    main()
