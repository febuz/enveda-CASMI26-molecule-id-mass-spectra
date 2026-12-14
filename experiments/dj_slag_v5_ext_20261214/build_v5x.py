#!/usr/bin/env python3
"""Deterministic builder of slots 3 and 4: dj_slag v5-ext SAFE and RiskOn = dj_slag v3 (notebook e089bde0) + the v5 stage cell + one package in which the encoder is CAS9-2.5M
epoch 23 and every head is refitted on it (fit_v5x.py). Writes pkg_v5x, upload_v5x, out_safe, out_riskon. Inference only. claude (session casusindex), 14-12-2026."""
import ast, hashlib, json, re, shutil
from pathlib import Path
import lightgbm as lgb, xgboost as xgb
C = Path(__file__).resolve().parent; K1 = C.parents[2]; H = K1/'experimenten_20261213/dj_slag_20261213'; V5 = K1/'experimenten_20261214/finale_v5'; NOVA = K1/'experimenten_20261214/cas9nova'
DS3, DSN = 'develuse/casmi26-dj-slag-v3', 'develuse/casmi26-dj-slag-v5-ext'; sha = lambda b: hashlib.sha256(b).hexdigest(); src = lambda c: ''.join(c['source'])
def put(c, s): c['source'] = s.splitlines(keepends=True)
def once(s, a, b): assert s.count(a) == 1, (s.count(a), a[:100]); return s.replace(a, b)
rep = json.loads((C/'fit_v5x_report.json').read_text()); ck = json.loads((NOVA/'ckpt/ep23.json').read_text()); pt = Path(ck['file']); M = C/'models_v5x'
assert sha(pt.read_bytes()) == ck['sha256'] and ck['ep'] == 23 and not rep['V_scored'] and len(rep['models']) == 31
# --- one package for both slots
pk = C/'pkg_v5x'; shutil.rmtree(pk, ignore_errors=True); shutil.copytree(H/'pkg3', pk); (pk/'dj_slag_receipt.json').unlink(); shutil.copy(pt, pk/'cas9.pt'); meta = json.loads((pk/'dj_slag_meta.json').read_text())
for f, h in rep['models'].items(): assert sha((M/f).read_bytes()) == h; shutil.copy(M/f, pk/f)
for f in ('v5mod.py', 'feat4.py'): shutil.copyfile(V5/'pkg5'/f, pk/f)
shutil.copyfile(H/'v4w/wisselmod.py', pk/'wisselmod.py'); assert sha((pk/'feat4.py').read_bytes()) == sha((C/'mod/feat4.py').read_bytes())
for s in meta['seeds']: assert lgb.Booster(model_file=str(pk/f'dj_slag_seed{s}.txt')).feature_name() == meta['features'] == rep['names90'][:62]
for k in range(5):
    for q in ('lambdarank90', 'binary90'): assert lgb.Booster(model_file=str(pk/f'{q}_fold{k}.txt')).num_feature() == 90
    for q, n in (('head14', 102), ('xgb_pc', 90), ('pc_distill', 90)): b = xgb.Booster(); b.load_model(str(pk/f'{q}_fold{k}.json')); assert b.num_features() == n
for s in (7, 8, 9): assert lgb.Booster(model_file=str(pk/f'wissel_final_seed{s}.txt')).num_feature() == 358
SRC = ('competition train.parquet plus 218,155 public spectra: GNPS multiplex synthesis library 211,396, REFRAME 1,812, other GNPS libraries, MassSpecGym 992 (BMDMS-NP 16, no stated licence); libraries named NIST, HMDB, MassBank, MoNA, ReSpect, CASMI or Dereplicator were left out; '
       'molecule split: classes 0-2 never trained, class 0 used to monitor the epoch')
meta.update(version='v5-ext', encoder={'checkpoint_sha256': ck['sha256'], 'epoch': 23, 'dev_sel_mrr25': ck['dev'], 'trained_on': SRC}, v5={'features90': rep['names90'], 'formula': 'head14 + 0.15*z(pc_distill) + 0.15*z(xgb_pc)', 'teacher_settings': rep['teacher'], 'xgb_pc_settings': rep['xgb_pc'],
            'oof': {k: rep[k] for k in ('n', 'mrr', 'v5_ep23 - v3_ep23', 'v5_ep23 - v3_old_cas9', 'U0', 'R3DEV')}, 'V_reading': None}, swap_model={'arm': 'A', 'seeds': [7, 8, 9], 'K': 5, 'rule': 'p_c*(1-1/r_c) > 0.5*p_a, never under the shield', 'used_in': 'RiskOn only'})
(pk/'dj_slag_meta.json').write_text(json.dumps(meta, indent=1)); rh = {f.name: sha(f.read_bytes()) for f in sorted(pk.iterdir()) if f.is_file()}; (pk/'dj_slag_receipt.json').write_text(json.dumps(rh, indent=1)); rec = (pk/'dj_slag_receipt.json').read_bytes()
up = C/'upload_v5x'; shutil.rmtree(up, ignore_errors=True); shutil.copytree(pk, up); (up/'dataset-metadata.json').write_text(json.dumps({'title': DSN.split('/')[1], 'id': DSN, 'isPrivate': True, 'licenses': [{'name': 'CC-BY-NC-SA-4.0'}]}, indent=1))
# --- stage cell: cell 26 of the submitted v5-riskon v2 (notebook e7fc473b) with one package instead of two and the encoder from that package
raw = (C/'stage_cell_dj5_e7fc473b.py').read_text(); assert sha(raw.encode()).startswith('fd4c275c3cfb'); cell = once(raw, '    _av5 = _asset("v5mod.py", _cfg["dj_slag_v5_receipt_sha256"])\n', '    _av5 = _adj  # v5-ext: one package holds the v3 ranker, the v5 heads, the swap model and the encoder\n')
cell = once(cell, 'torch.load(_a10 / "cas9.pt"', 'torch.load(_adj / "cas9.pt"'); cell = once(cell, '"stage": f"10d_dj_slag_v5_{_v5_mode.lower()}", "status": "OK",', '"stage": f"10d_dj_slag_v5_ext_{_v5_mode.lower()}", "status": "OK", "encoder_epoch": _meta["encoder"]["epoch"],')
cell = '# Stage 10d, dj_slag v5-ext: the v5 stage with CAS9-2.5M epoch 23 as encoder and all heads refitted on it. Fallback: v5 heads -> v3 ranker on epoch 23 -> E5 order.\n# SAFE: only places 2-25 can change. RiskOn: also the external rule for place 2 and swap model A for place 1, never under the shield.\n'+cell
assert not any(t in cell+(pk/'v5mod.py').read_text()+(pk/'wisselmod.py').read_text() for t in ('.fit(', 'lgb.train', 'xgb.train', '.backward('))
(C/'stage_cell_v5x.py').write_text(cell)
base = (H/'out3/notebook.ipynb').read_bytes(); assert sha(base).startswith('e089bde0'); sg = lambda x: f'{x:+.4f}'; iv = lambda q: f'{sg(q["delta"])} [{sg(q["ci95"][0])}; {sg(q["ci95"][1])}]'; o = rep['mrr']
for mode in ('SAFE', 'RiskOn'):
    NAME = f'dj-slag-v5-ext-{mode.lower()}'; nb = json.loads(base); cells = nb['cells']
    c1 = once(src(cells[1]), "'candidate': 'dj_slag_v3',", f"'candidate': 'dj_slag_v5_ext_{mode.lower()}',"); c1 = once(c1, re.search(r"'dj_slag_receipt_sha256': '([0-9a-f]{64})'", c1).group(1), sha(rec)); c1 = once(c1, "'isdb_budget_s': 900.0,", f"'isdb_budget_s': 900.0, 'v5_mode': '{mode}',"); put(cells[1], c1)
    i5 = next(i for i, c in enumerate(cells) if 'source_policy_report = sp.validate_sources(' in src(c)); c5 = src(cells[i5]); reg = json.loads((H/'out3/source_registry.json').read_text()); L = 'excluded_by_documented_lineage'
    ent = dict(reg[DS3]); ent['dependencies'] = sorted(set(ent['dependencies']) | {'develuse/casmi26-stage10d-20261212', 'source:gnps-multiplex', 'source:gnps-libraries', 'source:massspecgym'})
    ent['evidence'] = ent['evidence'].replace('Own dj_slag v3 package', 'Own dj_slag v5-ext package (v3 with the v5 heads and the swap model)')+f' cas9.pt: own CAS9-100M dual encoder, epoch 23, trained on {SRC}. Rankers: own LightGBM and XGBoost models fitted on U0 and R3DEV, own splits of train.parquet.'
    new = {DSN: ent, 'source:gnps-libraries': {'dependencies': [], 'nist_status': L, 'evidence': 'Public GNPS spectral libraries (gnps2.org), downloaded 02-12-2026; libraries whose name contains NIST, HMDB, MassBank, MoNA, ReSpect, CASMI or Dereplicator were left out; manifest of 02-12-2026 counts the rows per library.'},
           'source:massspecgym': {'dependencies': [], 'nist_status': L, 'evidence': 'MassSpecGym (MIT, public, Hugging Face roman-bushuiev/MassSpecGym); the host names MassSpecGym as allowed in competition discussion 742991; 992 spectra used.'}}
    new = {k: v for k, v in new.items() if k not in reg}; k3 = json.dumps(DS3)+': '; p0 = c5.index(k3); old, n2 = json.JSONDecoder().raw_decode(c5[p0+len(k3):]); assert old == reg[DS3]
    c5 = c5[:p0]+', '.join(f'{json.dumps(k)}: {json.dumps(x)}' for k, x in new.items())+c5[p0+len(k3)+n2:]; c5 = c5.replace("'"+DS3+"'", "'"+DSN+"'").replace(json.dumps(DS3), json.dumps(DSN)); put(cells[i5], c5); del reg[DS3]; reg.update(new)
    i10 = next(i for i, c in enumerate(cells) if '_apply_dj_slag' in src(c)); put(cells[i10], cell); assert DS3 not in {x for c in cells if c['cell_type'] == 'code' for x in re.findall(r'develuse/[A-Za-z0-9_-]+', src(c))}
    does = ('E5 place 1 stays; only places 2-25 can move.' if mode == 'SAFE' else 'In addition an external hit >= 0.80 goes to place 2, and swap model A may replace place 1 when p_c*(1-1/r_c) > 0.5*p_a.')
    head = (f'# dj_slag v5-ext {mode}\n\n> **dj_slag v5-ext {mode} (claude, 14-12-2026).** dj_slag v3 with the v5 heads (head14 + 0.15*z(pc_distill) + 0.15*z(xgb_pc), 90 features) and CAS9-2.5M epoch 23 as encoder; every head is refitted on the features of this encoder. {does} '
            f'A library hit >= 0.70 keeps the whole E5 order. If the v5 heads fail the v3 ranker is used, if the stage fails the E5 order stays. Encoder data: {SRC}.\n>\n> **Honest:** out of fold on U0 and R3DEV (n={rep["n"]}): v3 with the old encoder {o["v3_old_cas9"]:.5f}, v3 with epoch 23 {o["v3_ep23"]:.5f}, '
            f'v5 with epoch 23 {o["v5_ep23"]:.5f}; v5 - v3 on epoch 23 {iv(rep["v5_ep23 - v3_ep23"])}, against v3 with the old encoder {iv(rep["v5_ep23 - v3_old_cas9"])}. These numbers are optimistic: the PyCaret settings were chosen on the same folds. Not measured on set V (owner decision of 14-12). '
            f'On its own monitor split epoch 23 scored 0.68529, lower than the 0.70055 of epoch 22. In the visible test all 400 lists are shielded, so the submission of the commit run should equal that of v3.\n\n')
    c0 = src(cells[0]); assert c0.startswith('# dj_slag v3\n'); put(cells[0], head+'## dj_slag v3\n'+c0[len('# dj_slag v3\n'):])
    for c in cells:
        if c['cell_type'] == 'code': ast.parse(src(c)); assert not c.get('outputs') and 'import pandas' not in src(c)
    changed = [i for i, (a, b) in enumerate(zip(json.loads(base)['cells'], cells)) if src(a) != src(b)]; assert changed == [0, 1, i5, i10], changed
    out = C/f'out_{mode.lower()}'; out.mkdir(exist_ok=True); data = json.dumps(nb, ensure_ascii=False, indent=1).encode(); assert len(data) < 1_000_000; (out/'notebook.ipynb').write_bytes(data)
    km = json.loads((H/'out3/kernel-metadata.json').read_text()); km.update(id='develuse/'+NAME, title=NAME, is_private=True, enable_internet=False, enable_gpu=False); km['dataset_sources'] = [DSN if x == DS3 else x for x in km['dataset_sources']]; assert DSN in km['dataset_sources']
    (out/'kernel-metadata.json').write_text(json.dumps(km, indent=1)+'\n'); rj = json.dumps(reg, indent=1, sort_keys=True)+'\n'; (out/'source_registry.json').write_text(rj)
    man = {'notebook_sha256': sha(data), 'generated_notebook_sha256': sha(data), 'bytes': len(data), 'version': f'v5_ext_{mode.lower()}', 'package_receipt_sha256': sha(rec), 'base': 'dj_slag v3 '+sha(base)[:16], 'stage_cell_sha256': sha(cell.encode()), 'cells_changed': changed, 'builder_sha256': sha(Path(__file__).read_bytes()), 'builder_agent': 'claude (session casusindex)',
           'fit_sha256': sha((C/'fit_v5x.py').read_bytes()), 'registry_sha256': sha(rj.encode()), 'registry_path': f'experiments/dj_slag_v5_ext_20261214/out_{mode.lower()}/source_registry.json', 'kernel': km['id'], 'dataset': DSN, 'encoder': {k: ck[k] for k in ('sha256', 'ep', 'dev')}}
    (out/'build_manifest.json').write_text(json.dumps(man, indent=1)+'\n'); print(json.dumps(man, indent=1))
