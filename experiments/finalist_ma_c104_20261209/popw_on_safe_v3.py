#!/usr/bin/env python3
"""Finalist-1-Safe-PopW (PREREG_SAFE_POPW.md): Safe v3 with the PubChem selection score z(fp) + popw*z(pop), popw = 1.0.

Exact-once edits on the Safe v3 notebook (sha256 db239bc9...; ref 59573514):
  1. embedded casmi_final.py: lift the 0.10 clamp from V39bd "RC2b" (min(popw, 0.10) -> popw);
  2. CFG cell: 'pubchem_popw': 0.1 -> 1.0, label -> Finalist-1-Safe-PopW.
Nothing else changes. Fails if an anchor is missing or occurs more than once. No pandas.

Usage: popw_on_safe_v3.py --notebook SAFE_V3.ipynb --out OUT.ipynb [--popw 1.0] [--label Finalist-1-Safe-PopW]
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path

from remove_limits import module_dicts, once, rewrite_dict, sha

SAFE_V3 = 'db239bc9cbb6b206'
CLAMP_OLD = "sc = (s64-s64.mean())/(s64.std()+1e-9) + min(float(a.pubchem_popw), 0.10)*_pz; pc_k = a.pubchem_k2"
CLAMP_NEW = "sc = (s64-s64.mean())/(s64.std()+1e-9) + float(a.pubchem_popw)*_pz; pc_k = a.pubchem_k2   # Safe-PopW: 0.10 clamp lifted"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--notebook', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--popw', type=float, default=1.0)
    ap.add_argument('--label', default='Finalist-1-Safe-PopW')
    a = ap.parse_args()
    raw = a.notebook.read_bytes(); src_sha = hashlib.sha256(raw).hexdigest()
    assert src_sha.startswith(SAFE_V3), f'base must be Safe v3 ({SAFE_V3}...), got {src_sha[:16]}'
    nb = json.loads(raw.decode('utf-8'))
    src_of = lambda i: ''.join(nb['cells'][i]['source'])
    set_src = lambda i, s: nb['cells'][i].__setitem__('source', s.splitlines(keepends=True))
    receipt = {'source_notebook_sha256': src_sha, 'popw': a.popw, 'label': a.label}

    # 1. Embedded casmi_final.py: lift the clamp.
    idx = next(i for i, c in enumerate(nb['cells']) if '_BASE_MODULES = {' in ''.join(c['source']))
    src = src_of(idx); dicts = module_dicts(src)
    base = ast.literal_eval(dicts['_BASE_MODULES'].value)
    cf_old = base['casmi_final.py']
    cf = once(cf_old, CLAMP_OLD, CLAMP_NEW, 'popw clamp')
    compile(cf, 'casmi_final.py', 'exec'); base['casmi_final.py'] = cf
    src = rewrite_dict(src, dicts['_BASE_MODULES'], '_BASE_MODULES', base)
    compile(src, 'modules_cell', 'exec')
    # The other module dict (_MODULAR_LIBS) must survive the rewrite unchanged.
    for name, node in module_dicts(src).items():
        if name != '_BASE_MODULES':
            assert ast.literal_eval(node.value) == ast.literal_eval(dicts[name].value), f'{name} changed'
    set_src(idx, src)
    receipt['casmi_final'] = {'cell': idx, 'old_sha256': sha(cf_old), 'new_sha256': sha(cf)}

    # 2. CFG: popw and label.
    ic = next(i for i, c in enumerate(nb['cells']) if "'pubchem_popw':" in ''.join(c['source']) and 'CFG = {' in ''.join(c['source']))
    s = src_of(ic)
    old_pw = next(ln.strip() for ln in s.splitlines() if "'pubchem_popw':" in ln)
    assert old_pw == "'pubchem_popw': 0.1,", old_pw
    s = once(s, old_pw, f"'pubchem_popw': {a.popw},", 'CFG pubchem_popw')
    old_label = s[s.index("CFG = {'candidate':"):].split(',', 1)[0]
    s = once(s, old_label, f"CFG = {{'candidate': {a.label!r}", 'CFG label')
    compile(s, 'cfg', 'exec'); set_src(ic, s)
    receipt['cfg'] = {'cell': ic, 'old_popw': old_pw, 'old_label': old_label}

    # 3. Exactly two cells differ from the base.
    base_nb = json.loads(raw.decode('utf-8'))
    changed = [i for i, (c0, c1) in enumerate(zip(base_nb['cells'], nb['cells'])) if c0 != c1]
    assert changed == sorted({idx, ic}) and len(base_nb['cells']) == len(nb['cells']), changed
    receipt['changed_cells'] = changed

    a.out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    receipt['out_notebook_sha256'] = hashlib.sha256(a.out.read_bytes()).hexdigest()
    print(json.dumps(receipt, indent=1))


if __name__ == '__main__':
    main()
