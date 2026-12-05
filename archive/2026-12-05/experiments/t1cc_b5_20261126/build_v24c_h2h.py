"""V24c = V24 v2 (nb 365293b4) with the H2h experts in place of the H2e experts (Claude, 26-11; exploratory probe for 27-11).
Edits: the H2E folder resolves to the H2h dataset (rankers/E_bal, rankers/E_spec with identical feature lists); dataset source
develuse/casmi26-h2h-rankers added to the metadata, the in-notebook policy list and the embedded registry snapshot (= repo registry);
label. The driver is unchanged (it reads <h2e-ranker-dir>/rankers/E_bal|E_spec). Usage: python build_v24c_h2h.py [src_dir sha_prefix slug]"""
from __future__ import annotations
import ast, hashlib, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; EXP = ROOT/'experiments'; BASE = Path(__file__).resolve().parent
import sys
SRC = EXP/'taxonomy_strategy_20261124/kaggle/casmi26-v24-t2x-a3-fp4'; SHA = '365293b4a7bfc998'; SLUG = 'casmi26-v24c-h2h-megastack'
if len(sys.argv) == 4:   # e.g. V24e: python build_v24c_h2h.py <src kernel dir> <sha prefix> <slug>
    SRC, SHA, SLUG = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]
DS = 'develuse/casmi26-h2h-rankers'


def once(t, old, new):
    assert t.count(old) == 1, f'expected exactly one occurrence: {old[:90]!r}'
    return t.replace(old, new)


raw = (SRC/'notebook.ipynb').read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith(SHA), 'source notebook changed'
nb = json.loads(raw); meta = json.loads((SRC/'kernel-metadata.json').read_text())
reg_repo = json.loads((EXP/'final_notebook/source_registry.json').read_text()); reg_repo = reg_repo.get('sources', reg_repo)
assert DS in reg_repo, 'add the H2h dataset to source_registry.json first'
c3 = ''.join(nb['cells'][3]['source'])
c3 = once(c3, "H2E=next(p.parent for p in INPUT.rglob('h2e_report.json'))", "H2E=next(p.parent for p in INPUT.rglob('h2h_report.json'))   # V24c: H2h experts (same feature lists as H2e)")
nb['cells'][3]['source'] = c3.splitlines(True)
c4 = ''.join(nb['cells'][4]['source'])
m = re.search(r"^source_registry = (\{.*\})$", c4, re.M)
c4 = c4.replace(m.group(0), 'source_registry = ' + repr(reg_repo), 1)   # embedded snapshot = repo registry (incl. the H2h entry)
m4 = re.search(r"source_policy_report = validate_sources\((\[.*?\])", c4)
c4 = c4.replace(m4.group(1), m4.group(1)[:-1] + f", {DS!r}]", 1)
nb['cells'][4]['source'] = c4.splitlines(True)
c2 = ''.join(nb['cells'][2]['source']); c2 = re.sub(r"'candidate':'([^']*)'", lambda x: "'candidate':'" + x.group(1) + "+H2h'", c2, count=1)
nb['cells'][2]['source'] = c2.splitlines(True)
nb['cells'][0]['source'] = (''.join(nb['cells'][0]['source']).rstrip('\n') + "\n\n**" + ('V24c' if SLUG == 'casmi26-v24c-h2h-megastack' else SLUG) + " exploratory probe (Claude, 26-11):** the H2e experts E_bal/E_spec are replaced by H2h "
                            "(retrained on production-faithful TRAIN panels; HOLDOUT +0.014, FRESHDEV +0.003, class 2 below the floor - not admitted, labelled probe).\n").splitlines(True)
for k, c in enumerate(nb['cells']):
    if c['cell_type'] == 'code' and k != 1:
        compile(''.join(c['source']), f'cell{k}', 'exec')
meta.update(id=f'develuse/{SLUG}', title=SLUG.replace('-', ' '))
if DS not in meta['dataset_sources']:
    meta['dataset_sources'].append(DS)
out = BASE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False)); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
print(out, hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest())
