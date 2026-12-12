#!/usr/bin/env python3
"""Build the Z4 notebook version from the exact V39cp build (Claude 0440f7, 12-12-2026, PREREG_ZOO_Z4_U_20261212.md).

Changes against V39cp v2, nothing else:
  1. CFG: candidate label and zoo_lock_rank1;
  2. source registry + reference list + metadata: the Z3 zoo dataset is replaced by the Z4 zoo dataset;
  3. header and Stage 10c text;
  4. kernel-metadata: slug.
Stage 10c code is untouched: the Z4 boosters take the same 524 columns in the same order. Writes the notebook, kernel-metadata.json,
source_registry.json and build_manifest.json into --out. No pandas.

  make_z4_notebook.py --base <v39cp kernel dir> --out <dir> --label V39ct-... --slug v39ct-... --dataset develuse/... --lock {0,1}
                      --evidence FILE --header FILE --registry-path PATH"""
import argparse
import datetime
import hashlib
import json
import re
from pathlib import Path

OLD_DS = 'develuse/casmi26-zoo-z3a2-20261211'
OLD_LABEL = 'V39cp-Zoo-Z3A2-AllCand'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def src(c):
    return ''.join(c.get('source', ''))


def put(c, text):
    c['source'] = text.splitlines(keepends=True)
    if c.get('cell_type') == 'code':
        c['outputs'], c['execution_count'] = [], None


def one(cells, test, what):
    hit = [i for i, c in enumerate(cells) if test(c)]
    assert len(hit) == 1, (what, hit)
    return hit[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for n in ('base', 'out', 'label', 'slug', 'dataset', 'evidence', 'header', 'registry-path', 'md10c'):
        ap.add_argument('--' + n, required=True)
    ap.add_argument('--lock', type=int, choices=(0, 1), required=True)
    a = ap.parse_args()
    base, out = Path(a.base), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    nbp = next(base.glob('*.ipynb'))
    raw = nbp.read_bytes()
    nb, meta = json.loads(raw), json.loads((base / 'kernel-metadata.json').read_text())
    man = json.loads((base / 'build_manifest.json').read_text())
    assert sha(raw) == man['generated_notebook_sha256'] and man['label'] == OLD_LABEL, 'the base is not the V39cp build'
    cells = nb['cells']
    code = [src(c) for c in cells if c['cell_type'] == 'code']

    # 1. header and CFG
    put(cells[0], Path(a.header).read_text().rstrip() + '\n\n' + src(cells[0]))
    i = one(cells, lambda c: c['cell_type'] == 'code' and f"'candidate': '{OLD_LABEL}'" in src(c), 'cfg')
    s = src(cells[i])
    assert s.count("'zoo_lock_rank1': True,") == 1
    put(cells[i], s.replace(f"'candidate': '{OLD_LABEL}'", f"'candidate': '{a.label}'").replace("'zoo_lock_rank1': True,", f"'zoo_lock_rank1': {bool(a.lock)},"))

    # 2. registry, references, metadata
    i = one(cells, lambda c: c['cell_type'] == 'code' and '\nsource_registry = {' in '\n' + src(c), 'registry')
    lines = src(cells[i]).split('\n')
    k = [q for q, x in enumerate(lines) if x.startswith('source_registry = {')]
    assert len(k) == 1
    reg = json.loads(lines[k[0]][len('source_registry = '):])
    old = reg.pop(OLD_DS)
    reg[a.dataset] = {'dependencies': old['dependencies'], 'evidence': Path(a.evidence).read_text().strip(), 'nist_status': old['nist_status']}
    lines[k[0]] = 'source_registry = ' + json.dumps(reg)
    s = '\n'.join(lines)
    m = re.search(r"source_policy_report = sp\.validate_sources\((\[[^\]]*\])", s)
    assert m and m.group(1).count(OLD_DS) == 1
    put(cells[i], s.replace(m.group(1), m.group(1).replace(OLD_DS, a.dataset)))
    assert meta['dataset_sources'].count(OLD_DS) == 1 and 'id_no' not in meta
    meta['dataset_sources'] = [a.dataset if d == OLD_DS else d for d in meta['dataset_sources']]
    meta.update(id=f'develuse/{a.slug}', title=a.slug, code_file=f'{a.slug}.ipynb')
    assert meta['is_private'] and not meta['enable_internet'] and not meta['enable_gpu']
    refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']]
    assert json.loads(re.search(r"validate_sources\((\[[^\]]*\])", src(cells[i])).group(1).replace("'", '"')) == refs, 'reference list differs from the metadata'

    # 3. Stage 10c text
    i = one(cells, lambda c: c['cell_type'] == 'markdown' and src(c).startswith('## Stage 10c'), 'md10c')
    put(cells[i], Path(a.md10c).read_text())
    for c in cells:
        if c['cell_type'] == 'code':
            c['outputs'], c['execution_count'] = [], None
    new = [src(c) for c in cells if c['cell_type'] == 'code']
    changed = [q for q, (x, y) in enumerate(zip(code, new)) if x != y]
    assert len(code) == len(new) and len(changed) == 2, ('only the CFG and the registry cell may change', changed)

    data = (json.dumps(nb, indent=1, ensure_ascii=False) + '\n').encode()
    assert b'import pandas' not in data and b'from pandas' not in data
    (out / f'{a.slug}.ipynb').write_bytes(data)
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=1) + '\n')
    rb = (json.dumps(reg, indent=2, sort_keys=True) + '\n').encode()
    (out / 'source_registry.json').write_bytes(rb)
    manifest = {'generated_notebook_sha256': sha(data), 'registry_sha256': sha(rb), 'registry_path': a.registry_path, 'builder_agent': 'claude', 'builder_session': '0440f7',
                'label': a.label, 'kernel': meta['id'], 'variant': 'locked' if a.lock else 'unlocked', 'zoo_device': 'cpu', 'code_cells_changed': changed,
                'base': {'kernel': man['kernel'], 'notebook': nbp.name, 'sha256': sha(raw), 'label': OLD_LABEL},
                'changes': ['CFG candidate label and zoo_lock_rank1', f'{OLD_DS} -> {a.dataset} in registry, reference list and metadata', 'header and Stage 10c text', 'kernel slug'],
                'builder_sha256': sha(Path(__file__).read_bytes()), 'built_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
    (out / 'build_manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
    print(json.dumps({k: manifest[k] for k in ('label', 'kernel', 'variant', 'generated_notebook_sha256', 'registry_sha256', 'code_cells_changed')}))


if __name__ == '__main__':
    main()
