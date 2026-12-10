"""Does the notebook wiring of the c104 context ranker reproduce the refit on R3DEV? (Claude, 9 December 2026)

The refit report (refit/refit_report.json) measured the ranker on Codex's precomputed shortlist (candidate_features.parquet).
In a finalist notebook, c104_stage.decide() rebuilds everything itself from the full E5 candidate table: the baseline
order (order_panel), the shortlist (top 12 + at most 6 library witnesses), the predictions and the swap gate. This
script feeds c104_stage.decide() an R3DEV table shaped like a notebook's e5_dump (all candidates, full pool, raw
features), with no precomputed ranks, and checks that:

1. the emitted swaps equal the refit's decisions on the precomputed shortlist (same molecules, same new rank 1);
2. the R3DEV metrics equal the refit report (views 750, changed, top-1 wins and losses, MRR@25 before and after).

Labels are read only after the decisions, for scoring. R3HOLD is not read. No pandas.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import polars as pl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=Path, default=Path('/mnt/pmem1/casmi26'))
    ap.add_argument('--codex-dir', type=Path, required=True)
    ap.add_argument('--model', type=Path, required=True)
    ap.add_argument('--report', type=Path, required=True)
    ap.add_argument('--code', type=Path, required=True, help='Directory with fit_ranking.py and context_features.py')
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    sys.path.insert(0, str(a.code)); sys.path.insert(0, str(Path(__file__).parent))
    import lightgbm as lgb
    import fit_ranking as fr
    from context_features import ID, RAW
    import c104_stage

    report = json.loads(a.report.read_text())
    threshold = float(report['threshold'])
    data = a.model.read_bytes()
    assert hashlib.sha256(data).hexdigest() == report['model_sha256'], 'model differs from the refit receipt'
    model = lgb.Booster(model_str=data.decode('utf-8'))
    features = model.feature_name()

    # Reference: the refit's own decision path on Codex's precomputed shortlist (R3DEV only).
    matrix = pl.read_parquet(a.codex_dir / 'candidate_features.parquet').filter(pl.col('cohort') == 'R3DEV')
    roster = pl.read_parquet(a.codex_dir / 'roster.parquet').filter(pl.col('cohort') == 'R3DEV')
    pred = model.predict(matrix.select(features).to_numpy(), num_threads=8)
    ref_props = fr.decisions(fr.with_predictions(matrix, pred), 'prediction')
    ref_out = fr.outcomes(roster, ref_props, threshold)
    ref_metrics = fr.metrics(ref_out)
    ref_swaps = {(r['_group'], r['challenger']) for r in ref_out.filter('changed').iter_rows(named=True)}

    # Notebook path: the full R3DEV pool as an e5_dump, nothing precomputed.
    saved = a.root / 'runs/c1_residual_20261201/prepared'
    groups = (pl.scan_parquet(sorted(saved.glob('p??_universe.parquet'))).select(pl.col('gid').alias('_group'), 'cohort')
              .filter(pl.col('cohort') == 'R3DEV').collect())
    base = (pl.scan_parquet(sorted(saved.glob('p??.parquet'))).select('_group', 'key', 'cohort', *ID, 'baseline', 'dmax', 'label')
            .filter(pl.col('_group').is_in(groups['_group'].implode())).collect())
    raw_cols = [c for c in RAW if c in features]
    raw = (pl.scan_parquet(sorted((a.root / 'runs/r3').glob('panels/p*/panels/*.parquet'))).filter(pl.col('cond') == 'clean')
           .select(*ID, 'cand_smiles', *raw_cols)
           .join(base.select(*ID).lazy().unique(), on=list(ID), how='semi').collect()
           .sort(['cand_smiles', *ID]).unique(list(ID), keep='first').drop('cand_smiles'))
    pool = base.join(raw, on=list(ID), how='left', validate='m:1')
    labels = pool.select(pl.col('_group').alias('molecule_id'), 'cand_key', 'label')
    e5_dump = pool.drop('label', 'key', 'cohort').rename({'_group': 'molecule_id'})
    swaps, info = c104_stage.decide(e5_dump, model, threshold)
    nb_swaps = {(r['molecule_id'], r['new_top']) for r in swaps.iter_rows(named=True)}

    # Score the notebook decisions with the same outcome rule (swap semantics).
    props = (swaps.join(labels.rename({'cand_key': 'new_top'}), on=['molecule_id', 'new_top'], how='left')
             .select(pl.col('molecule_id').alias('_group'), pl.col('new_top').alias('challenger'), pl.col('previous_top').alias('leader'),
                     pl.col('previous_direct').alias('leader_dmax'), 'advantage', pl.col('challenger_rank').alias('baseline_rank'),
                     pl.col('label').fill_null(False)))
    nb_out = fr.outcomes(roster, props, threshold)
    nb_metrics = fr.metrics(nb_out)
    keep = ('views', 'changed', 'top1_wins', 'top1_losses', 'mrr_base', 'mrr25', 'mrr_delta')
    expected = report['r3dev']['guarded']['overall']
    result = {
        'pool_rows': pool.height, 'pool_groups': pool['_group'].n_unique(),
        'raw_feature_null_rows_in_pool': int(pool.select(pl.any_horizontal([pl.col(c).is_null() for c in raw_cols])).to_series().sum()),
        'notebook_decide': info,
        'swaps_reference': len(ref_swaps), 'swaps_notebook': len(nb_swaps),
        'swaps_identical': ref_swaps == nb_swaps,
        'only_reference': sorted(ref_swaps - nb_swaps)[:10], 'only_notebook': sorted(nb_swaps - ref_swaps)[:10],
        'metrics_reference_recomputed': {k: ref_metrics[k] for k in keep},
        'metrics_notebook': {k: nb_metrics[k] for k in keep},
        'metrics_refit_report': {k: expected[k] for k in keep},
    }
    result['reproduces_refit_report'] = all(abs(float(result['metrics_notebook'][k]) - float(expected[k])) < 1e-9 for k in keep)
    a.out.write_text(json.dumps(result, indent=1, default=str))
    print(json.dumps(result, indent=1, default=str))


if __name__ == '__main__':
    main()
