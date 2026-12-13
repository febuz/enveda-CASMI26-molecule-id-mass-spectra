#!/usr/bin/env python3
"""Finalist-1-Safe-Max (owner 10-12: "50 fouten ... caps die de score verlagen"): Safe v3 + every pool cap/defect fix that
reaches the hidden test and fits the T4 runtime. Exact-once edits on Safe v3 (sha256 db239bc9...; ref 59573514).

Embedded casmi_final.py:
  PopW  PubChem selection z(fp) + popw*z(pop): V39bd 0.10 clamp lifted (measured V5: class-3 HR 84% -> 95% at K300)
  A2    no 30,000-row PubChem pre-trim (top 20k by pop + first 10k pop-0 in mass order); every window row is scored
  A4    PubChem channel also without FPNet probabilities (selection by pop alone)
  A3    pop-0 quota max(75, K//4) (inert on this layer; kept for completeness)
  A8    CSI bit prior on every unique library SMILES (--csi-max 0) instead of a 25,000 sample
  log   window sizes, windows > 30k, molecules without FPNet probabilities in the done report
Embedded shared_matrix_runtime.py + calibration cell:
  B4    signed ppm in the Bruker timsTOF calibration (session 2 V3, a912b56c: sign recovered 400/400, prior -2.0/1.1)
CFG: pubchem_popw (default 1.0), pubchem_k2 (default 300), label. Stage 5: --csi-max 0.

Usage: max_on_safe_v3.py --notebook SAFE_V3.ipynb --out OUT.ipynb --signed-ppm v3_signed_ppm_patch.py [--k2 300] [--popw 1.0] [--label L]
"""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path

from popw_on_safe_v3 import CLAMP_NEW, CLAMP_OLD, SAFE_V3
from remove_limits import CF_EDITS, module_dicts, once, rewrite_dict, sha


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--notebook', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--signed-ppm', type=Path, required=True); ap.add_argument('--k2', type=int, default=300)
    ap.add_argument('--popw', type=float, default=1.0); ap.add_argument('--label', default='Finalist-1-Safe-Max')
    a = ap.parse_args()
    raw = a.notebook.read_bytes(); src_sha = hashlib.sha256(raw).hexdigest()
    assert src_sha.startswith(SAFE_V3), f'base must be Safe v3 ({SAFE_V3}...), got {src_sha[:16]}'
    nb = json.loads(raw.decode('utf-8')); base_nb = json.loads(raw.decode('utf-8'))
    src_of = lambda i: ''.join(nb['cells'][i]['source'])
    set_src = lambda i, s: nb['cells'][i].__setitem__('source', s.splitlines(keepends=True))
    spec = importlib.util.spec_from_file_location('v3_signed_ppm_patch', a.signed_ppm); v3 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v3)
    receipt = {'source_notebook_sha256': src_sha, 'label': a.label, 'popw': a.popw, 'k2': a.k2,
               'signed_ppm_patch_sha256': hashlib.sha256(a.signed_ppm.read_bytes()).hexdigest()}

    # 1. Embedded modules.
    idx = next(i for i, c in enumerate(nb['cells']) if '_BASE_MODULES = {' in ''.join(c['source']))
    src = src_of(idx); dicts = module_dicts(src)
    base = ast.literal_eval(dicts['_BASE_MODULES'].value); libs = ast.literal_eval(dicts['_MODULAR_LIBS'].value)
    cf_old = base['casmi_final.py']
    cf = once(cf_old, CLAMP_OLD, CLAMP_NEW, 'PopW clamp')
    for what, old, new in CF_EDITS:
        cf = once(cf, old, new, what)
    compile(cf, 'casmi_final.py', 'exec'); base['casmi_final.py'] = cf
    smr_old = libs['shared_matrix_runtime.py']; libs['shared_matrix_runtime.py'] = v3.apply_smr(smr_old)
    compile(libs['shared_matrix_runtime.py'], 'shared_matrix_runtime.py', 'exec')
    for name in sorted(dicts, key=lambda k: -dicts[k].lineno):   # later dict first: earlier line numbers stay valid
        src = rewrite_dict(src, dicts[name], name, base if name == '_BASE_MODULES' else libs)
    compile(src, 'modules_cell', 'exec')
    after = {n: ast.literal_eval(d.value) for n, d in module_dicts(src).items()}
    assert after['_BASE_MODULES'] == base and after['_MODULAR_LIBS'] == libs
    for n in after:   # every other module byte-identical
        before = ast.literal_eval(dicts[n].value)
        assert all(before[k] == after[n][k] for k in before if k not in ('casmi_final.py', 'shared_matrix_runtime.py')), n
    set_src(idx, src)
    receipt['modules'] = {'cell': idx, 'casmi_final': [sha(cf_old), sha(cf)], 'shared_matrix_runtime': [sha(smr_old), sha(libs['shared_matrix_runtime.py'])],
                          'cf_edits': ['PopW clamp'] + [w for w, _, _ in CF_EDITS], 'smr_edits': [w for w, _, _ in v3.PATCH_SMR]}

    # 2. Calibration call (signed ppm prior -2.0 / sigma 1.1, no shrinkage).
    ic = next(i for i, c in enumerate(nb['cells']) if v3.CALL_OLD in ''.join(c['source']))
    s = v3.apply_call(src_of(ic)); compile(s, 'cal', 'exec'); set_src(ic, s); receipt['calibration_cell'] = ic

    # 3. CFG: popw, K2, label.
    icfg = next(i for i, c in enumerate(nb['cells']) if "'pubchem_popw':" in ''.join(c['source']) and 'CFG = {' in ''.join(c['source']))
    s = src_of(icfg)
    s = once(s, "'pubchem_popw': 0.1,", f"'pubchem_popw': {a.popw},", 'CFG popw')
    s = once(s, "'pubchem_k2': 300,", f"'pubchem_k2': {a.k2},", 'CFG k2')
    s = once(s, "CFG = {'candidate': 'Finalist-1-Safe-060'", f"CFG = {{'candidate': {a.label!r}", 'CFG label')
    compile(s, 'cfg', 'exec'); set_src(icfg, s); receipt['cfg_cell'] = icfg

    # 4. Stage 5: --csi-max 0.
    i5 = next(i for i, c in enumerate(nb['cells']) if '_cf_args = [' in ''.join(c['source']))
    s5 = once(src_of(i5), '_cf_args = [', '_cf_args = [\n    "--csi-max", "0",', 'stage-5 args')
    compile(s5, 'stage5', 'exec'); set_src(i5, s5); receipt['stage5_cell'] = i5

    changed = [i for i, (c0, c1) in enumerate(zip(base_nb['cells'], nb['cells'])) if c0 != c1]
    assert changed == sorted({idx, ic, icfg, i5}) and len(base_nb['cells']) == len(nb['cells']), changed
    receipt['changed_cells'] = changed
    a.out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    receipt['out_notebook_sha256'] = hashlib.sha256(a.out.read_bytes()).hexdigest()
    print(json.dumps(receipt, indent=1))


if __name__ == '__main__':
    main()
