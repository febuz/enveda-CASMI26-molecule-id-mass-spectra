#!/usr/bin/env python3
"""Deterministic builder: dj_slag v2 = dj_slag v1 (notebook sha b062e65a) with the UltraMS channel and the open external spectra in Stage 10d.
   Run in a folder with base2/{notebook.ipynb,kernel-metadata.json,source_registry.json} (= v1), v2/stage_cell_dj.py, pkg2/, rerank_v2_report.json. Writes out2/."""
import ast, hashlib, json, re
from pathlib import Path
H = Path(__file__).resolve().parent.parent; DS1, DS2, EXT = 'develuse/casmi26-dj-slag', 'develuse/casmi26-dj-slag-v2', 'develuse/casmi26-extlib-v3'
sha = lambda b: hashlib.sha256(b).hexdigest(); src = lambda c: ''.join(c['source'])
def put(c, s): c['source'] = s.splitlines(keepends=True)
def once(s, a, b): assert s.count(a) == 1, (s.count(a), a[:90]); return s.replace(a, b)
nl = lambda x, d=4: f'{x:.{d}f}'.replace('.', ','); sg = lambda x: ('+' if x >= 0 else '-') + nl(abs(x))
base = (H/'base2/notebook.ipynb').read_bytes(); assert sha(base).startswith('b062e65a'), 'base is not dj_slag v1'
nb = json.loads(base); cells = nb['cells']; rec = (H/'pkg2/dj_slag_receipt.json').read_bytes(); extsha = json.loads((H/'ext_sha.json').read_text())
for fn, h in json.loads(rec).items(): assert sha((H/'pkg2'/fn).read_bytes()) == h, fn
rep = json.loads((H/'rerank_v2_report.json').read_text()); assert rep['passed'] is True; v, r3 = rep['sets']['V'], rep['sets']['R3DEV']
c1 = once(src(cells[1]), "'candidate': 'dj_slag',", "'candidate': 'dj_slag_v2',"); old = re.search(r"'dj_slag_receipt_sha256': '([0-9a-f]{64})'", c1).group(1)
c1 = once(c1, old, sha(rec)); c1 = once(c1, "'budget_s': 3600.0, 'budget_s_per_molecule': 6.0}", "'budget_s': 3600.0, 'budget_s_per_molecule': 8.0, 'ums_budget_s': 2400.0, 'ums_budget_s_per_molecule': 4.0, 'ext_budget_s': 900.0, 'extlib_sha256': " + repr(extsha) + "}"); put(cells[1], c1)
i5 = next(i for i, c in enumerate(cells) if 'source_policy_report = sp.validate_sources(' in src(c)); c5 = src(cells[i5]); reg = json.loads((H/'base2/source_registry.json').read_text())
for k in ('develuse/casmi26-ultrams-head-20261206', 'develuse/casmi26-ultrams-unsup-fetch'): assert c5[c5.index('sp.validate_sources(['):].count(k) >= 1 and k in reg, k
e2 = {'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra', 'develuse/casmi26-ultrams-head-20261206', 'develuse/casmi26-ultrams-unsup-fetch'], 'nist_status': 'excluded_by_documented_lineage',
      'evidence': 'Own dj_slag v2 package: the v1 rules and rule model, a LightGBM reranker fitted on 1,162 open molecules with one extra input (score of the own U-head on frozen UltraMS-Unsupervised embeddings), the v1 models as fallback and the channel code; dj_slag_receipt.json pins every file.'}
e3 = {'dependencies': ['source:massbank', 'source:gnps-multiplex', 'source:msnlib'], 'nist_status': 'excluded_by_documented_lineage',
      'evidence': 'Own public dataset (CC BY-SA 4.0): 294,257 open spectra of 135,488 molecules outside the competition training data, licence kept per record (GNPS MULTIPLEX-SYNTHESIS-LIBRARY CC0, MassBank 2026.11 CC BY and CC BY-SA, MSnLib CC BY 4.0); non-commercial, unlicensed and NIST-derived records left out; search files pinned by sha256 in CFG.'}
k1 = json.dumps(DS1)+': '; p0 = c5.index(k1); ent, n1 = json.JSONDecoder().raw_decode(c5[p0+len(k1):]); assert ent == reg[DS1]; old1 = c5[p0:p0+len(k1)+n1]
L = 'excluded_by_documented_lineage'
prim = {'source:massbank': {'dependencies': [], 'nist_status': L, 'evidence': 'MassBank release 2026.11 (github.com/MassBank/MassBank-data); only records with CC BY, CC BY-SA or CC0; records mentioning NIST, NC licences or no licence removed; release file sha256 293e4738 in the build manifest of 28-11-2026.'},
        'source:gnps-multiplex': {'dependencies': [], 'nist_status': L, 'evidence': 'GNPS MULTIPLEX-SYNTHESIS-LIBRARY partitions 1-6 (external.gnps2.org), CC0, own measurements of synthetic compounds by the GNPS community; file sha256 in the build manifest of 28-11-2026.'},
        'source:msnlib': {'dependencies': [], 'nist_status': L, 'evidence': 'MSnLib (Zenodo record 21105617), CC BY 4.0, measured by its authors from purchased compound libraries.'}}
assert not set(prim) & set(reg)
c5 = once(c5, old1, ', '.join(f'{json.dumps(k)}: {json.dumps(x)}' for k, x in [(DS2, e2), (EXT, e3), *prim.items()])); reg.update(prim); c5 = once(c5, f"sp.validate_sources(['{DS1}', ", f"sp.validate_sources(['{DS2}', '{EXT}', "); put(cells[i5], c5); del reg[DS1]; reg[DS2], reg[EXT] = e2, e3
c0 = src(cells[0]); head = ('# dj_slag v2\n\n> **dj_slag v2 (claude, 13-12-2026, `PREREG_DJ_SLAG_V2_20261213.md`).** dj_slag v1 plus twee bronnen. **UltraMS:** het eigen U-hoofd op bevroren UltraMS-Unsupervised-vectoren (Apache-2.0) '
  'geeft elke kandidaat uit de E5-top 250 een score; het LightGBM-model gebruikt die als extra invoer. Valt UltraMS uit, dan rekenen de v1-modellen door. **Externe spectra:** 294.257 open spectra van 135.488 stoffen buiten de wedstrijddata '
  '(`casmi26-extlib-v3`: GNPS MULTIPLEX, MassBank, MSnLib; licentie per record). Een treffer van 0,80 of hoger op dezelfde stof en precursormassa gaat naar plaats 2; dat is een vaste regel, niet geleerd. Plaats 1 van E5 blijft vast. '
  f'Simulatie MRR@25: set V (n={v["n"]}) E5 {nl(v["e5"])}, v1 {nl(v["v1"])}, v2 {nl(v["v2"])} ({sg(v["vs_v1"]["delta"])} tegen v1); R3DEV (n={r3["n"]}) E5 {nl(r3["e5"])}, v1 {nl(r3["v1"])}, v2 {nl(r3["v2"])} ({sg(r3["vs_v1"]["delta"])}). Geen van deze verschillen met v1 is statistisch zeker.\n\n')
put(cells[0], head + re.sub(r'^# dj_slag\n', '## dj_slag v1\n', c0))
i10 = next(i for i, c in enumerate(cells) if '_apply_dj_slag' in src(c)); put(cells[i10], (H/'v2/stage_cell_dj.py').read_text())
for c in cells:
    if c['cell_type'] == 'code': ast.parse(src(c)); assert not c.get('outputs')
assert not any(t in src(cells[i10]) for t in ('.fit(', 'lgb.train', '.backward('))
out = H/'out2'; out.mkdir(exist_ok=True); data = json.dumps(nb, ensure_ascii=False, indent=1).encode(); assert len(data) < 1_000_000; (out/'notebook.ipynb').write_bytes(data)
km = json.loads((H/'base2/kernel-metadata.json').read_text()); km.update(id='develuse/dj-slag-v2', title='dj-slag-v2', is_private=True, enable_internet=False, enable_gpu=False); km['dataset_sources'] = [x for x in km['dataset_sources'] if x != DS1] + [DS2, EXT]; assert 'develuse/casmi26-ultrams-unsup-fetch' in km['kernel_sources'] and 'develuse/casmi26-ultrams-head-20261206' in km['dataset_sources']
(out/'kernel-metadata.json').write_text(json.dumps(km, indent=1)+'\n'); (out/'source_registry.json').write_text(json.dumps(reg, indent=1, sort_keys=True)+'\n')
man = {'notebook_sha256': sha(data), 'bytes': len(data), 'package_receipt_sha256': sha(rec), 'base': 'dj_slag v1 '+sha(base)[:16], 'builder_sha256': sha(Path(__file__).read_bytes()), 'kernel': km['id']}; (out/'build_manifest.json').write_text(json.dumps(man, indent=1)+'\n'); print(json.dumps(man, indent=1))
