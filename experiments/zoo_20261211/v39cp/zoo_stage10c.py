#!/usr/bin/env python3
"""V39cp Stage 10c: zoo reranker Z3 arm A2 (xgboost rank:ndcg over ALL candidates of a molecule), run as a child process.

Claude 0440f7, 11 December 2026. Owner decisions 11-12: rerank stage in Track A, ALL candidates (no top-100 window),
inference on GPU. Training: zoo_ranker_h2.py run Z3 (PREREG_ZOO_20261211.md + PREREG_ZOO_Z3_ADDENDUM.md sha16 cf6117e4) on
the frame inputs_prodpool (750 R3DEV views, harness pool with PubChem k2 1500). Arm A2 = b0 (69 e5_dump columns) + b1 (455
feature_factory_500 columns after the name screen), in the exact order of features_a2.json.

Inference repeats the training path (zoo_ranker_h2.load / main):
  1. e5_contract.restore: prod := baseline; one row per (molecule_id, cand_key), the highest baseline, cand_key tiebreak
     (prepare_e5_prodpool.py dedup rule);
  2. rank_e5 = position by _e5 descending, cand_key ascending, nulls last (prepare_inputs_prodpool.ranked);
  3. feature_factory_500: struct_table(cand_smiles), query_table(test spectra), build() over ALL rows of each molecule.
     Every window expression in build() is per molecule, so chunks of whole molecules are exact (checked offline);
  4. X = the A2 columns as float32, nulls -> NaN (no zero fill), DMatrix(missing=NaN), mean raw margin over the boosters;
  5. order per molecule: score descending, rank_e5 ascending (zoo_ranker.view_mrr).
No pandas. Usage: python zoo_stage10c.py config.json   (config: dump, test, code_dir, models, features, out, device,
allow_cpu, workers, chunk_molecules)
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import polars as pl

T0 = time.monotonic()


def log(**k):
    print(json.dumps({'stage': '10c_zoo_child', 't': round(time.monotonic() - T0, 1), **k}), flush=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def prepare(dump, EC):
    """Steps 1-2: training semantics of the 69 columns, then the E5 reference rank."""
    D, rlog = EC.restore(dump)
    D = (D.sort(['molecule_id', '_e5', 'cand_key'], descending=[False, True, False], nulls_last=True)
         .with_columns(pl.int_range(1, pl.len() + 1).over('molecule_id').alias('rank_e5')))
    return D, rlog


def feature_chunks(D, spec, FF, feats, workers, chunk):
    """Step 3: yields (frame with molecule_id, cand_key, rank_e5, cand_smiles, output_smiles, X float32) per chunk of whole molecules."""
    smiles = D['cand_smiles'].unique().drop_nulls().to_list()
    t = time.monotonic(); st = FF.struct_table(smiles, workers)
    log(step='struct_table', unique_smiles=len(smiles), parsed=st.height, seconds=round(time.monotonic() - t, 1))
    qt = FF.query_table(spec.join(D.select('molecule_id').unique(), on='molecule_id', how='semi'))
    mids = D['molecule_id'].unique(maintain_order=True).to_list()
    for i in range(0, len(mids), chunk):
        sub = D.filter(pl.col('molecule_id').is_in(mids[i:i + chunk]))
        F, _ = FF.build(sub.drop('rank_e5'), st, qt)
        F = F.join(sub.select('molecule_id', 'cand_key', 'rank_e5'), on=['molecule_id', 'cand_key'], how='left')
        miss = [c for c in feats if c not in F.columns]
        if miss:
            raise KeyError(f'A2 features absent, refusing to zero-fill: {miss[:10]} (+{max(0, len(miss) - 10)})')
        F = F.sort('molecule_id', 'rank_e5')
        X = F.select(feats).to_numpy().astype(np.float32)
        yield F.select('molecule_id', 'cand_key', 'rank_e5', 'cand_smiles', 'output_smiles'), X


def load_boosters(paths, device):
    import xgboost as xgb
    out = []
    for p in paths:
        b = xgb.Booster(); b.load_model(str(p)); b.set_param({'device': device, 'nthread': os.cpu_count() or 4}); out.append(b)
    return out


def booster_device(b):
    try:
        return json.loads(b.save_config())['learner']['generic_param'].get('device', '?')
    except Exception as e:   # the config layout is version dependent; the log keeps the reason
        return f'unknown ({type(e).__name__})'


def run(cfg):
    sys.path.insert(0, str(cfg['code_dir']))
    import feature_factory_500 as FF
    import e5_contract as EC
    import xgboost as xgb
    rep = {'versions': {'xgboost': xgb.__version__, 'xgboost_cuda_build': bool(xgb.build_info().get('USE_CUDA')),
                        'polars': pl.__version__, 'numpy': np.__version__, 'python': sys.version.split()[0]}}
    import rdkit
    rep['versions']['rdkit'] = rdkit.__version__
    assert rep['versions']['xgboost'] == '3.0.0', 'zoo boosters were saved by xgboost 3.0.0'
    assert rep['versions']['rdkit'] == '2026.03.3', 'Z3 struct features were built with RDKit 2026.03.3'
    feats = json.loads(Path(cfg['features']).read_text())['A2']
    assert len(feats) == 524 and len(set(feats)) == 524, len(feats)
    dump = pl.read_parquet(cfg['dump']).with_columns(pl.col('molecule_id').cast(pl.Utf8), pl.col('cand_key').cast(pl.Utf8))
    spec = pl.read_parquet(cfg['test']).with_columns(pl.col('molecule_id').cast(pl.Utf8))
    D, rlog = prepare(dump, EC)
    rep.update(dump_rows=dump.height, rows=D.height, molecules=D['molecule_id'].n_unique(), restore=rlog)
    sizes = D.group_by('molecule_id').len()['len'].to_numpy()
    rep['pool_rows_per_molecule'] = {q: float(np.quantile(sizes, p)) for q, p in (('p05', .05), ('p50', .5), ('p95', .95), ('max', 1.))}
    log(step='prepared', **{k: rep[k] for k in ('dump_rows', 'rows', 'molecules')}, pool=rep['pool_rows_per_molecule'])

    device = cfg['device']
    if device == 'cuda' and not rep['versions']['xgboost_cuda_build']:
        if not cfg['allow_cpu']:
            raise RuntimeError('xgboost build without CUDA; GPU inference required (owner decision 11-12)')
        device = 'cpu'
    boosters = load_boosters(cfg['models'], device)
    rep['models_sha256'] = {Path(p).name: sha(p) for p in cfg['models']}
    parts, nan_cols, t_pred, cpu_gpu = [], np.zeros(len(feats)), 0.0, None
    for ci, (meta, X) in enumerate(feature_chunks(D, spec, FF, feats, cfg['workers'], cfg['chunk_molecules'])):
        nan_cols += np.isnan(X).sum(0)
        t = time.monotonic(); d = xgb.DMatrix(X, missing=np.nan)
        s = np.mean([b.predict(d) for b in boosters], axis=0).astype(np.float64)
        t_pred += time.monotonic() - t
        if ci == 0:
            dev_seen = booster_device(boosters[0])
            rep['device_after_predict'] = dev_seen
            if device == 'cuda' and 'cuda' not in str(dev_seen):
                if not cfg['allow_cpu']:
                    raise RuntimeError(f'booster did not run on CUDA (device {dev_seen}); GPU inference required')
                rep['cuda_fallback'] = str(dev_seen)
            if device == 'cuda':
                cpu = load_boosters(cfg['models'], 'cpu')
                sc = np.mean([b.predict(d) for b in cpu], axis=0)
                cpu_gpu = float(np.abs(sc - s).max()); del cpu
        assert s.shape == (X.shape[0],) and np.isfinite(s).all(), 'non-finite zoo score'
        parts.append(meta.with_columns(pl.Series('zoo_score', s)))
        log(step='chunk', chunk=ci, rows=X.shape[0])
    rep.update(device=device, predict_seconds=round(t_pred, 1), cpu_vs_gpu_max_abs_first_chunk=cpu_gpu,
               all_nan_features=[f for f, n in zip(feats, nan_cols) if n == D.height],
               nan_share_top=sorted(((f, round(float(n) / max(D.height, 1), 4)) for f, n in zip(feats, nan_cols)), key=lambda x: -x[1])[:8])
    Z = pl.concat(parts)
    Z = (Z.sort(['molecule_id', 'zoo_score', 'rank_e5'], descending=[False, True, False])
         .with_columns(pl.int_range(1, pl.len() + 1).over('molecule_id').alias('zoo_rank')))
    out = Path(cfg['out']); out.mkdir(parents=True, exist_ok=True)
    Z.write_parquet(out / 'zoo_scores.parquet')
    top1 = Z.filter(pl.col('zoo_rank') == 1).join(Z.filter(pl.col('rank_e5') == 1).select('molecule_id', pl.col('cand_key').alias('_e5top')), on='molecule_id')
    rep.update(rows_scored=Z.height, zoo_top1_equals_e5_top1=round(float((top1['cand_key'] == top1['_e5top']).mean()), 4) if top1.height else None,
               seconds=round(time.monotonic() - T0, 1), pandas_imported='pandas' in sys.modules)
    (out / 'zoo_report.json').write_text(json.dumps(rep, indent=1))
    log(step='done', rows=Z.height, molecules=rep['molecules'], device=device, seconds=rep['seconds'])
    return rep


if __name__ == '__main__':
    run(json.loads(Path(sys.argv[1]).read_text()))
