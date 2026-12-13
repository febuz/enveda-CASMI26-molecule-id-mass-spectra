#!/usr/bin/env python3
"""Own dataset casmi26-dj-slag-v2 = the v1 package + the v2 reranker, the UltraMS channel and the external-spectra channel. pack_dj2.py V1PKG OUT"""
import hashlib, json, shutil, sys
from pathlib import Path
R = Path('/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213'); H = Path(__file__).resolve().parent; v1, out = Path(sys.argv[1]), Path(sys.argv[2])
rep = json.loads((R/'rerank_v2_report.json').read_text()); assert rep['passed'] is True and rep['variant'] == 'A'
shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); meta = json.loads((v1/'dj_slag_meta.json').read_text())
for f in ('djparts.py', 'jevmod.py', 'jev_rules.npz', 'jev_classes.json', *(f'jev_model_seed{s}.txt' for s in meta['seeds'])): shutil.copy(v1/f, out/f)
for s in meta['seeds']: shutil.copy(R/f'dj_slag_v2_seed{s}.txt', out/f'dj_slag_seed{s}.txt'); shutil.copy(v1/f'dj_slag_seed{s}.txt', out/f'dj_slag_v1_seed{s}.txt')
for f in ('djfeat.py', 'extmod.py', 'umsmod.py'): shutil.copy(H/f, out/f)
import lightgbm as lgb; names = lgb.Booster(model_file=str(out/f'dj_slag_seed{meta["seeds"][0]}.txt')).feature_name(); assert set(names) - set(meta['features']) == {'z_ums', 'gap_ums'}
meta.update(features_v1=meta['features'], features=names, beta=1.0, leaves=7, prereg_sha256=hashlib.sha256((R/'PREREG_DJ_SLAG_V2_20261213.md').read_bytes()).hexdigest()); (out/'dj_slag_meta.json').write_text(json.dumps(meta, indent=1))
sha = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir())}; (out/'dj_slag_receipt.json').write_text(json.dumps(sha, indent=1)); print('features', len(names), 'receipt', hashlib.sha256((out/'dj_slag_receipt.json').read_bytes()).hexdigest())
