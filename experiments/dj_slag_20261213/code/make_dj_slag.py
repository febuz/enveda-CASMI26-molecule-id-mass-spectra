#!/usr/bin/env python3
"""Deterministic builder: dj_slag = V39dj notebook with the model blob removed and Stage 10d replaced by the dj_slag reranker.
   Run in a folder with base/{notebook.ipynb,kernel-metadata.json,source_registry.json} (= V39dj), stage_cell_dj.py, pkg/, rerank_report.json, prune_report.json. Writes out/."""
import ast, hashlib, json, re
from pathlib import Path

H = Path(__file__).resolve().parent
NAME, SLUG, DS = 'dj_slag', 'dj-slag', 'develuse/casmi26-dj-slag'
BASE_SHA = '99551ed7'
sha = lambda b: hashlib.sha256(b).hexdigest()
src = lambda c: ''.join(c['source'])


def set_src(c, s):
    c['source'] = s.splitlines(keepends=True)


def once(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:80])
    return s.replace(old, new)


nl = lambda x, d=4: f'{x:.{d}f}'.replace('.', ',')
sg = lambda x: ('+' if x >= 0 else '-') + nl(abs(x))
base = (H / 'base/notebook.ipynb').read_bytes()
assert sha(base).startswith(BASE_SHA), 'base is not V39dj'
nb = json.loads(base)
cells = nb['cells']
i_blob = next(i for i, c in enumerate(cells) if src(c).startswith('# Frozen LightGBM model'))
i_stage = next(i for i, c in enumerate(cells) if '_apply_lgbm_all' in src(c))
i_title = next(i for i, c in enumerate(cells) if c['cell_type'] == 'markdown' and src(c).startswith('## Stage 10d'))
i_out = next(i for i, c in enumerate(cells) if '"lgbm_all": LGBM_ALL,' in src(c))
assert (i_title, i_blob, i_stage) == (25, 26, 27)

rec = (H / 'pkg/dj_slag_receipt.json').read_bytes()
for fn, h in json.loads(rec).items():
    assert sha((H / 'pkg' / fn).read_bytes()) == h, fn
meta = json.loads((H / 'pkg/dj_slag_meta.json').read_text())
rr, pr = json.loads((H / 'rerank_report.json').read_text()), json.loads((H / 'prune_report.json').read_text())
assert rr['passed'] is True and meta['trained_on'] != 'PLACEHOLDER'
v, r3 = rr['sets']['V'], rr['sets']['R3DEV']

# configuration
c1 = once(src(cells[1]), "'candidate': 'V39dj-LGBM-All-Lock1',", f"'candidate': '{NAME}',")
old = next(l for l in c1.split('\n') if "'lgbm_all':" in l)
tail = '},' if old.rstrip().endswith('}},') else ','
c1 = once(c1, old, " 'dj_slag': {'stage10d_receipt_sha256': 'b9166e306f9a83dd7887d514e66d227d029a3afd607205a71dc0efa7c08824da', "
          f"'dj_slag_receipt_sha256': '{sha(rec)}', 'budget_s': 3600.0, 'budget_s_per_molecule': 6.0}}{tail}")
set_src(cells[1], c1)

# source policy: one own dataset more
entry = {'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra'], 'nist_status': 'excluded_by_documented_lineage',
         'evidence': 'Own dj_slag package: structure-signal rules learned on competition train.parquet only (timsTOF molecules without HOLDOUT, R3DEV, R3HOLD and the test-case sets), '
                     'pruned in ten rounds on an own part of train, and a LightGBM reranker fitted on 1,162 open molecules; dj_slag_receipt.json pins every file.'}
i_pol = next(i for i, c in enumerate(cells) if 'source_policy_report = sp.validate_sources(' in src(c))
c5 = once(src(cells[i_pol]), 'source_registry = {"', f'source_registry = {{{json.dumps(DS)}: {json.dumps(entry)}, "')
c5 = once(c5, "sp.validate_sources(['develuse/casmi26-stage10d-20261212', ", f"sp.validate_sources(['{DS}', 'develuse/casmi26-stage10d-20261212', ")
set_src(cells[i_pol], c5)
reg = json.loads((H / 'base/source_registry.json').read_text())
assert DS not in reg
reg[DS] = entry

# header, title, stage, report
c0 = src(cells[0])
head = (f'# {NAME}\n\n> **{NAME} (claude, 13-12-2026, `PREREG_DJ_SLAG_20261213.md`).** Herrankt de E5-kandidaten 2 t/m 250. De score begint bij '
        f'-{nl(meta["beta"], 1)} maal ln(E5-rang); een LightGBM-model leert alleen de afwijking daarvan. Invoer: alle individuele modellen (E5 en zijn onderdelen, fp-MLP, fragmentatie, '
        f'de eigen dual encoder bi en jepa), vijf JEV-families en zes samenvattingen van {meta["rules"]} JEV-regels. Die regels bleven over na tien snoeirondes vanaf {pr["start"]} '
        'regels met verwachte winst. Plaats 1 van E5 blijft vast; bij een bibliotheektreffer van 0,70 of hoger blijft de hele E5-volgorde. Meer bewijs verlaagt een score nooit (monotone voorwaarden). '
        'Geen training in dit notebook: modellen en regels komen uit de eigen dataset `casmi26-dj-slag` (sha-controle). Alle voorspellingen en kenmerken staan per kandidaat in '
        f'`/kaggle/working/dj_slag_predictions.parquet`. Simulatie MRR@25: set V (n={v["n"]}) E5 {nl(v["e5"])}, V39dj {nl(v["v39dj"])}, dj_slag {nl(v["dj_slag"])} ({sg(v["vs_e5"]["delta"])} tegen E5); '
        f'R3DEV (n={r3["n"]}) E5 {nl(r3["e5"])}, V39dj {nl(r3["v39dj"])}, dj_slag {nl(r3["dj_slag"])} ({sg(r3["vs_e5"]["delta"])}). Basis: V39cu (LB 0,383).\n\n')
set_src(cells[0], head + c0[c0.index('# V39cu-E5Final'):])
set_src(cells[i_title], '## Stage 10d — dj_slag: herranking na de E5-inclusies (plaats 1 van E5 vast)\n')
set_src(cells[i_stage], (H / 'stage_cell_dj.py').read_text())
set_src(cells[i_out], once(src(cells[i_out]), '"lgbm_all": LGBM_ALL,', '"dj_slag": DJ_SLAG,'))
nb['cells'] = cells[:i_blob] + cells[i_blob + 1:]
for c in nb['cells']:
    if c['cell_type'] == 'code':
        ast.parse(src(c))
        assert not c.get('outputs') and 'LGBM_ALL' not in src(c)
assert not any(t in (H / 'stage_cell_dj.py').read_text() for t in ('.fit(', 'lgb.train', '.backward('))

out = H / 'out'
out.mkdir(exist_ok=True)
data = json.dumps(nb, ensure_ascii=False, indent=1).encode()
assert len(data) < 1_000_000
(out / 'notebook.ipynb').write_bytes(data)
km = json.loads((H / 'base/kernel-metadata.json').read_text())
km.update(id=f'develuse/{SLUG}', title=SLUG, is_private=True, enable_internet=False, enable_gpu=False)
km['dataset_sources'] = km['dataset_sources'] + [DS]
(out / 'kernel-metadata.json').write_text(json.dumps(km, indent=1) + '\n')
(out / 'source_registry.json').write_text(json.dumps(reg, indent=1, sort_keys=True) + '\n')
man = {'notebook_sha256': sha(data), 'bytes': len(data), 'package_receipt_sha256': sha(rec), 'base': 'V39dj ' + sha(base)[:16], 'builder_sha256': sha(Path(__file__).read_bytes()), 'kernel': km['id']}
(out / 'build_manifest.json').write_text(json.dumps(man, indent=1) + '\n')
print(json.dumps(man, indent=1))
