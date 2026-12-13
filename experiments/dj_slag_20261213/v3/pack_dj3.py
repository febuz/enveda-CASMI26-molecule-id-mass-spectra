#!/usr/bin/env python3
"""Own dataset casmi26-dj-slag-v3 = the v2 package + the v3 reranker (i: with ISDB, p: without) and the ISDB channel code. pack_dj3.py i|p V2PKG OUT"""
import hashlib, json, shutil, sys
from pathlib import Path
import lightgbm as lgb
H = Path(__file__).resolve().parent; k, v2, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]); rep = json.loads((H/f'v3{k}_report.json').read_text()); assert rep['passed'] is True
shutil.rmtree(out, ignore_errors=True); shutil.copytree(v2, out); (out/'dj_slag_receipt.json').unlink(); (out/'dataset-metadata.json').unlink(missing_ok=True); meta = json.loads((out/'dj_slag_meta.json').read_text())
for s in meta['seeds']: shutil.move(out/f'dj_slag_seed{s}.txt', out/f'dj_slag_v2_seed{s}.txt'); shutil.copy(H/f'dj_slag_v3{k}_seed{s}.txt', out/f'dj_slag_seed{s}.txt')
shutil.copy(H/'isdbmod.py', out/'isdbmod.py'); shutil.copy(H/'umsmod.py', out/'umsmod.py'); names = lgb.Booster(model_file=str(out/f'dj_slag_seed{meta["seeds"][0]}.txt')).feature_name(); assert names == rep['features'] and names == meta['features']+(['z_isdb', 'gap_isdb'] if k == 'i' else [])
meta.update(features_v2=meta['features'], features=names, beta=rep['config']['beta'], leaves=rep['config']['leaves'], config=rep['config'], version=f'v3{k}', trained_on='U0 (1,162) and R3DEV (711) open molecules; rule model: domain part S', prereg_sha256=hashlib.sha256((H/'PREREG_DJ_SLAG_V3_20261213.md').read_bytes()).hexdigest()); (out/'dj_slag_meta.json').write_text(json.dumps(meta, indent=1))
sha = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir()) if f.is_file()}; (out/'dj_slag_receipt.json').write_text(json.dumps(sha, indent=1)); print(k, 'features', len(names), 'receipt', hashlib.sha256((out/'dj_slag_receipt.json').read_bytes()).hexdigest())
