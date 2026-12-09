"""Refit Codex's c104 panel ranker on only the features a finalist notebook can compute (Claude, 9 December 2026).

The finalists' E5 dump has 19 of the 24 panel features. baseline_rank and baseline_gap are rebuilt in the notebook
(c104_stage.order_panel). rep_weighted_evidence, rep_hit_fraction and pubchem do not exist there, so this refit drops
them and changes nothing else: same frozen matrix and roster from Codex's run, same identity-grouped 4-fold OOF on
R3TRAIN, same threshold grid and class-1 rule (fit_ranking.select_threshold), same LightGBM parameters and rounds, and
the same comparison on the 750 R3DEV views. R3HOLD is not read.

Usage (node2, CPU): python3 refit_available_features.py --codex-dir CODEX_OUTPUT --code-dir C104_CODE --output OUT
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import polars as pl

DROP = ('rep_weighted_evidence', 'rep_hit_fraction', 'pubchem')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--codex-dir', type=Path, required=True, help='Directory with candidate_features.parquet and roster.parquet')
    ap.add_argument('--code-dir', type=Path, required=True, help='experiments/c104_context_ranking_20261208 checkout')
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    sys.path.insert(0, str(a.code_dir))
    import fit_ranking as fr
    from context_features import REGULAR

    start = time.monotonic()
    a.output.mkdir(parents=True, exist_ok=True)
    matrix = pl.read_parquet(a.codex_dir / 'candidate_features.parquet')
    roster = pl.read_parquet(a.codex_dir / 'roster.parquet')
    features = tuple(f for f in REGULAR if f not in DROP)
    r3train = matrix.filter(pl.col('cohort') == 'R3TRAIN')
    dev = matrix.filter(pl.col('cohort') == 'R3DEV')
    if set(r3train['key']) & set(dev['key']):
        raise ValueError('Cross-cohort identity exposure')
    if matrix.filter(~pl.col('cohort').is_in(['R3TRAIN', 'R3DEV'])).height:
        raise ValueError('Unexpected cohort in the frozen matrix')
    train_roster = roster.filter(pl.col('cohort') == 'R3TRAIN')
    dev_roster = roster.filter(pl.col('cohort') == 'R3DEV')
    folds = {k: fr.fold_of(k) for k in set(r3train['key'])}
    r3train = r3train.with_columns(pl.col('key').replace_strict(folds, return_dtype=pl.UInt8).alias('fold'))

    preds, train_gap = [], []
    for fold in range(fr.FOLDS):
        fit_part, validation = r3train.filter(pl.col('fold') != fold), r3train.filter(pl.col('fold') == fold)
        model = fr.fit(fit_part, features)
        preds.append(fr.with_predictions(validation, model.predict(validation.select(features).to_numpy())))
        # train/validation view of the same fold, for the gap the owner asks for
        fit_props = fr.decisions(fr.with_predictions(fit_part, model.predict(fit_part.select(features).to_numpy())), 'prediction')
        val_props = fr.decisions(preds[-1], 'prediction')
        tr = fr.metrics(fr.outcomes(train_roster.filter(pl.col('_group').is_in(fit_part['_group'].unique())), fit_props, 0.0))
        va = fr.metrics(fr.outcomes(train_roster.filter(pl.col('_group').is_in(validation['_group'].unique())), val_props, 0.0))
        train_gap.append({'fold': fold, 'train_mrr_delta': tr['mrr_delta'], 'validation_mrr_delta': va['mrr_delta']})
    oof = fr.decisions(pl.concat(preds), 'prediction')
    model = fr.fit(r3train, features)
    model_path = a.output / 'panel_available.lgb.txt'
    model.save_model(str(model_path))
    threshold, sweep = fr.select_threshold(train_roster, oof, fr.RANKER_THRESHOLDS)
    dev_props = fr.decisions(fr.with_predictions(dev, model.predict(dev.select(features).to_numpy())), 'prediction')
    runs = {}
    for variant, level in (('guarded', threshold), ('diagnostic', fr.RANKER_THRESHOLDS[0])):
        result = fr.outcomes(dev_roster, dev_props, level)
        runs[variant] = {'overall': fr.metrics(result), 'paired_ci95': fr.bootstrap(result),
                         'classes': {kind: {**fr.metrics(frame), 'paired_ci95': fr.bootstrap(frame)}
                                     for (kind,), frame in result.group_by('cls')}}
    report = {
        'scope': 'Refit of the c104 panel arm without features the finalists cannot compute; R3TRAIN OOF, R3DEV comparison; R3HOLD not read',
        'dropped_features': list(DROP), 'feature_names': list(features), 'threshold': threshold,
        'model_sha256': hashlib.sha256(model_path.read_bytes()).hexdigest(),
        'inputs_sha256': {n: hashlib.sha256((a.codex_dir / n).read_bytes()).hexdigest() for n in ('candidate_features.parquet', 'roster.parquet')},
        'train_oof_sweep': sweep, 'per_fold_train_vs_validation_mrr_delta_at_threshold_0': train_gap, 'r3dev': runs,
        'top_feature_gain': sorted(zip(features, model.feature_importance('gain').tolist()), key=lambda r: -r[1])[:12],
        'elapsed_seconds': round(time.monotonic() - start, 2),
    }
    (a.output / 'refit_report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    g = runs['guarded']['overall']
    print(json.dumps({'threshold': threshold, 'mrr_base': g['mrr_base'], 'mrr25': g['mrr25'], 'wins': g['top1_wins'],
                      'losses': g['top1_losses'], 'ci95': runs['guarded']['paired_ci95'], 'model_sha256': report['model_sha256']}))


if __name__ == '__main__':
    main()
