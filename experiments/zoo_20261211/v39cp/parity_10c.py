#!/usr/bin/env python3
"""Offline checks for V39cp Stage 10c (node2, CPU). No pandas.

P1 training-path parity: 20 R3DEV views of inputs_prodpool through the zoo_ranker_h2 path (load -> struct_table ->
   query_table -> build -> dmatrix order) and through zoo_stage10c (restore -> rank_e5 -> chunked build); the A2 matrices,
   the rank_e5 order and the fold-0 A2 predictions must agree.
P2 production smoke dump (12 molecules, H3): chunked (4 molecules) equals unchunked; dtypes equal the training dump.
P3 the child end to end on the production smoke dump (CPU), timings.
"""
import json, sys, time
from pathlib import Path

import numpy as np
import polars as pl

Z = Path('/media/knight2/claude-data/knight1/zoo_20261211')
CODE = Path('/media/knight2/claude-data/knight1/cat27_v2_20261210/code')
sys.path[:0] = [str(Path(__file__).parent), str(CODE), str(Z / 'lineage')]
import feature_factory_500 as FF
import e5_contract as EC
import xgboost as xgb
import zoo_stage10c as S

feats = json.loads((Z / 'z3_prodpool/features.json').read_text())['arms']['A2']
rep = {}
fr = Z / 'inputs_prodpool'
views = pl.read_parquet(fr / 'views.parquet', columns=['_group', 'fold']).rename({'_group': 'molecule_id'}).filter(pl.col('fold') == 0).sort('molecule_id').head(20)
e5 = pl.read_parquet(fr / 'e5_dump.parquet').join(views.select('molecule_id'), on='molecule_id', how='semi')
lab = pl.read_parquet(fr / 'labels.parquet', columns=['molecule_id', 'cand_key', 'label', 'rank_e5'])
spec = pl.read_parquet(fr / 'dev_test.parquet').join(views.select('molecule_id'), on='molecule_id', how='semi')
rep['train_prod_eq_baseline_max_abs'] = float((e5['prod'].cast(pl.Float64) - e5['baseline'].cast(pl.Float64)).abs().max())

# P1a training path (zoo_ranker_h2.main with window 0)
w = e5.join(lab, on=['molecule_id', 'cand_key'])
st = FF.struct_table(w['cand_smiles'].unique().drop_nulls().to_list(), 16)
F, _ = FF.build(w.drop('label', 'rank_e5'), st, FF.query_table(spec))
F = F.join(w.select('molecule_id', 'cand_key', 'label', 'rank_e5'), on=['molecule_id', 'cand_key'], how='left').sort('molecule_id', 'rank_e5')
XT = F.select(feats).to_numpy().astype(np.float32)
# P1b inference path
D, rlog = S.prepare(e5, EC)
parts = list(S.feature_chunks(D, spec, FF, feats, 16, 7))
MI = pl.concat([m for m, _ in parts]); XI = np.vstack([x for _, x in parts])
rep['p1_rows'] = [XT.shape[0], XI.shape[0]]
rep['p1_restore'] = rlog
rep['p1_rank_e5_equal'] = bool((F['rank_e5'].to_numpy() == MI['rank_e5'].to_numpy()).all() and (F['cand_key'] == MI['cand_key']).all())
same_nan = np.isnan(XT) == np.isnan(XI)
rep['p1_nan_pattern_equal'] = bool(same_nan.all())
diff = np.where(np.isnan(XT) | np.isnan(XI), 0.0, np.abs(XT.astype(np.float64) - XI.astype(np.float64)))
rep['p1_x_max_abs'] = float(diff.max())
rep['p1_x_worst'] = sorted(((feats[j], float(diff[:, j].max())) for j in range(len(feats))), key=lambda x: -x[1])[:5]
bs = [xgb.Booster(model_file=str(Z / f'z3_prodpool/models/A2/fold0_seed{s}.json')) for s in (20261210, 20261211, 20261212)]
pt = np.mean([b.predict(xgb.DMatrix(XT, missing=np.nan)) for b in bs], 0); pi = np.mean([b.predict(xgb.DMatrix(XI, missing=np.nan)) for b in bs], 0)
rep['p1_pred_max_abs'] = float(np.abs(pt - pi).max())

# P2 production smoke dump: chunk invariance and dtypes
prod = pl.read_parquet(Z / 'h3/smoke12_cap/work/e5_dump.parquet').drop('src_pubchem', 'src_catalog_vt', 'src_t2')
tr_schema = pl.read_parquet_schema(fr / 'e5_dump.parquet')
rep['p2_dtype_mismatch'] = {c: [str(t), str(tr_schema.get(c))] for c, t in prod.schema.items() if str(tr_schema.get(c)) != str(t)}
rep['p2_cols_only_train'] = [c for c in tr_schema if c not in prod.columns]
pspec = pl.read_parquet("/mnt/pmem1/casmi26/runs/rt/input/comp/test.parquet")
DP, rl2 = S.prepare(prod, EC); rep['p2_restore'] = rl2
t = time.monotonic(); a = list(S.feature_chunks(DP, pspec, FF, feats, 16, 4)); rep['p2_chunked_s'] = round(time.monotonic() - t, 1)
t = time.monotonic(); b = list(S.feature_chunks(DP, pspec, FF, feats, 16, 1000)); rep['p2_whole_s'] = round(time.monotonic() - t, 1)
XA = np.vstack([x for _, x in a]); XB = np.vstack([x for _, x in b])
KA = pl.concat([m for m, _ in a]).select('molecule_id', 'cand_key'); KB = pl.concat([m for m, _ in b]).select('molecule_id', 'cand_key')
rep['p2_rows'] = XA.shape[0]; rep['p2_key_order_equal'] = KA.equals(KB)
rep['p2_chunk_nan_equal'] = bool((np.isnan(XA) == np.isnan(XB)).all())
rep['p2_chunk_max_abs'] = float(np.where(np.isnan(XA) | np.isnan(XB), 0, np.abs(XA.astype(np.float64) - XB)).max())
print(json.dumps(rep, indent=1, default=str))
(Z / 'v39cp').mkdir(exist_ok=True); (Z / 'v39cp/parity_10c.json').write_text(json.dumps(rep, indent=1, default=str))
