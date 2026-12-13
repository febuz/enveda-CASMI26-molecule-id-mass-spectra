#!/usr/bin/env python3
"""Deterministic builder: dj_slag v3 = dj_slag v2 (notebook sha 3f523fc3) with the v3 reranker, the repaired UltraMS module and, for version i, the ISDB channel. make_dj_slag3.py i|p
   Run on node2 in dj_slag_20261213: base = out2/, pkg3/, v3/. Writes out3/."""
import ast, hashlib, json, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent.parent; K = sys.argv[1]; DS2, DS3, ISDB = 'develuse/casmi26-dj-slag-v2', 'develuse/casmi26-dj-slag-v3', 'develuse/casmi26-isdb-compact'
sha = lambda b: hashlib.sha256(b).hexdigest(); src = lambda c: ''.join(c['source'])
def put(c, s): c['source'] = s.splitlines(keepends=True)
def once(s, a, b): assert s.count(a) == 1, (s.count(a), a[:90]); return s.replace(a, b)
nl = lambda x, d=4: f'{x:.{d}f}'.replace('.', ','); sg = lambda x: ('+' if x >= 0 else '-') + nl(abs(x))
base = (H/'out2/notebook.ipynb').read_bytes(); assert sha(base).startswith('3f523fc3'), 'base is not dj_slag v2'
nb = json.loads(base); cells = nb['cells']; rec = (H/'pkg3/dj_slag_receipt.json').read_bytes(); rep = json.loads((H/f'v3/v3{K}_report.json').read_text()); meta = json.loads((H/'pkg3/dj_slag_meta.json').read_text()); assert rep['passed'] is True and meta['version'] == f'v3{K}'
for fn, h in json.loads(rec).items(): assert sha((H/'pkg3'/fn).read_bytes()) == h, fn
c1 = once(src(cells[1]), "'candidate': 'dj_slag_v2',", "'candidate': 'dj_slag_v3',"); old = re.search(r"'dj_slag_receipt_sha256': '([0-9a-f]{64})'", c1).group(1); c1 = once(c1, old, sha(rec))
if K == 'i': c1 = once(c1, "'ext_budget_s': 900.0,", "'ext_budget_s': 900.0, 'isdb_budget_s': 900.0, 'isdb_sha256': " + (H/'v3/isdb_sha.json').read_text().strip().replace('"', "'") + ',')
put(cells[1], c1); ast.parse(c1)
i5 = next(i for i, c in enumerate(cells) if 'source_policy_report = sp.validate_sources(' in src(c)); c5 = src(cells[i5]); reg = json.loads((H/'out2/source_registry.json').read_text()); L = 'excluded_by_documented_lineage'
new = {DS3: {'dependencies': reg[DS2]['dependencies'], 'nist_status': L, 'evidence': 'Own dj_slag v3 package: the v1 rules and rule model, a LightGBM reranker fitted on 1,873 open molecules (set U0 and R3DEV), the v2 and v1 models as fallback and the channel code; dj_slag_receipt.json pins every file.'}}
if K == 'i':
    new[ISDB] = {'dependencies': ['source:isdb-v5'], 'nist_status': L, 'evidence': 'Own compact copy of ISDB v5: predicted spectra, one per molecule and polarity, at most 40 fragments; builder isdb_build.py; files pinned by sha256 in CFG.'}
    new['source:isdb-v5'] = {'dependencies': [], 'nist_status': L, 'evidence': 'ISDB v5 (Zenodo 10.5281/zenodo.14887271, CC BY 4.0), spectra predicted with CFM-ID 4.4.7. CFM-ID 4 is pre-trained on the METLIN library according to FIORA (Nat. Commun. 2025, 10.1038/s41467-025-57422-4) and Environment & Health 2025 (10.1021/envhealth.5c00091, table 4); the original article (10.1021/acs.analchem.1c01465) was not read in full.'}
k2 = json.dumps(DS2)+': '; p0 = c5.index(k2); ent, n2 = json.JSONDecoder().raw_decode(c5[p0+len(k2):]); assert ent == reg[DS2]; c5 = once(c5, c5[p0:p0+len(k2)+n2], ', '.join(f'{json.dumps(k)}: {json.dumps(x)}' for k, x in new.items())); refs = "'"+DS3+"', "+(f"'{ISDB}', " if K == 'i' else ''); c5 = once(c5, f"sp.validate_sources(['{DS2}', ", f'sp.validate_sources([{refs}'); put(cells[i5], c5); del reg[DS2]; reg.update(new)
v = rep['V']; isdb = 'De **cosinus met het berekende ISDB-spectrum** van elke kandidaat (natuurstoffen, CFM-ID 4.4.7, CC BY 4.0) is een nieuw kenmerk; wie geen ISDB-spectrum heeft, krijgt het lijstgemiddelde, zodat "staat in ISDB" zelf geen punten geeft. ' if K == 'i' else ''
head = ('# dj_slag v3\n\n> **dj_slag v3 (claude, 14-12-2026, `PREREG_DJ_SLAG_V3_20261213.md`).** ' + isdb + 'De herranker leert nu op 1.873 open moleculen: set U0 (synthetisch) en R3DEV (met natuurstoffen). '
  + ('De instelling komt uit een geneste zoektocht met Optuna; van de vrijwel gelijke instellingen is de eenvoudigste gekozen. ' if rep['used_optuna'] else 'Optuna gaf genest geen betere instelling; de vaste instelling bleef. ') + 'Valt ISDB uit, dan rekenen de v2-modellen door, en zonder UltraMS de v1-modellen. Plaats 1 van E5 blijft vast. '
  f'Simulatie MRR@25 op set V (n={v["n"]}, niet gebruikt bij het leren): E5 {nl(v["e5"])}, v2 {nl(v["v2"])}, v3 {nl(v["v3"])} ({sg(v["vs_v2"]["delta"])} tegen v2, 95% {sg(v["vs_v2"]["ci95"][0])} tot {sg(v["vs_v2"]["ci95"][1])}). Herstelt een fout van v2, dat in de laatste cel stopte.\n\n')
put(cells[0], head + re.sub(r'^# dj_slag v2\n', '## dj_slag v2\n', src(cells[0]))); i10 = next(i for i, c in enumerate(cells) if '_apply_dj_slag' in src(c)); put(cells[i10], (H/'v3/stage_cell_dj.py').read_text())
for c in cells:
    if c['cell_type'] == 'code': ast.parse(src(c)); assert not c.get('outputs')
assert not any(t in src(cells[i10]) for t in ('.fit(', 'lgb.train', '.backward('))
out = H/'out3'; out.mkdir(exist_ok=True); data = json.dumps(nb, ensure_ascii=False, indent=1).encode(); assert len(data) < 1_000_000; (out/'notebook.ipynb').write_bytes(data)
km = json.loads((H/'out2/kernel-metadata.json').read_text()); km.update(id='develuse/dj-slag-v3', title='dj-slag-v3', is_private=True, enable_internet=False, enable_gpu=False); km['dataset_sources'] = [x for x in km['dataset_sources'] if x != DS2]+[DS3]+([ISDB] if K == 'i' else [])
(out/'kernel-metadata.json').write_text(json.dumps(km, indent=1)+'\n'); (out/'source_registry.json').write_text(json.dumps(reg, indent=1, sort_keys=True)+'\n')
man = {'notebook_sha256': sha(data), 'bytes': len(data), 'version': f'v3{K}', 'package_receipt_sha256': sha(rec), 'base': 'dj_slag v2 '+sha(base)[:16], 'builder_sha256': sha(Path(__file__).read_bytes()), 'kernel': km['id']}; (out/'build_manifest.json').write_text(json.dumps(man, indent=1)+'\n'); print(json.dumps(man, indent=1))
