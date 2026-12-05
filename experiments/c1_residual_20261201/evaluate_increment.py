"""Remote C1b readout ablation: fit unchanged; apply only new spectral coefficients."""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
import polars as pl
from residual import apply_c1_residual, identity_fold
from train import ARMS, compare, metrics_with_universe


def evaluate_increment():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prepared', type=Path, required=True)
    ap.add_argument('--parent', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    assert not str(args.prepared).startswith('/Users/'), 'Remote tests only'
    args.out.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    parent = json.loads((args.parent/'report.json').read_text())
    model = json.loads((args.parent/'model.json').read_text())
    assert not parent['holdout_opened']
    frame = pl.concat([pl.read_parquet(p) for p in sorted(args.prepared.glob('p[0-9][0-9].parquet'))])
    universe = pl.concat([pl.read_parquet(p) for p in sorted(args.prepared.glob('*_universe.parquet'))]).rename({'gid': '_group'})
    assert set(frame['cohort']) <= {'R3TRAIN', 'R3DEV'}
    tr = frame.filter(pl.col('cohort') == 'R3TRAIN')
    utr = universe.filter(pl.col('cohort') == 'R3TRAIN')
    folds = np.array([identity_fold(k) for k in tr['key']])
    baseline = metrics_with_universe(tr, tr['baseline'].to_numpy(), utr)
    reports, coefficients = {}, {}
    for arm, channels in ARMS.items():
        scores = tr['baseline'].to_numpy().copy()
        shuffled = scores.copy()
        for k, values in enumerate(parent['oof'][arm]['fold_coefficients']):
            coef = np.asarray(values, dtype=float)
            coef[-2:] = 0.
            test = tr.filter(pl.Series(folds == k))
            scores[folds == k] = apply_c1_residual(test, coef, channels)
            shuffled[folds == k] = apply_c1_residual(test, coef, channels, shuffled=True)
        result = compare(baseline, metrics_with_universe(tr, scores, utr))
        control = compare(baseline, metrics_with_universe(tr, shuffled, utr))
        result['within_query_shuffled_cas9'] = control
        result['exploratory_gate_pass'] = bool(result['delta'] >= .004 and result['lo90'] > 0
            and all(s['delta'] >= -.005 for s in result['class_strata']) and result['delta'] > control['delta'])
        reports[arm] = result
        coef = np.asarray(model['all_train_coefficients'][arm], dtype=float)
        coef[-2:] = 0.
        coefficients[arm] = coef.tolist()
        metrics_with_universe(tr, scores, utr).write_parquet(args.out/(arm+'_oof.parquet'))
        print(json.dumps({'arm': arm, **result}), flush=True)
    eligible = [arm for arm in reports if reports[arm]['exploratory_gate_pass']]
    selected = max(eligible, key=lambda a: reports[a]['delta']) if eligible else None
    frozen = {'selected_arm': selected, 'channels': list(ARMS[selected]) if selected else [],
              'coefficients': coefficients[selected] if selected else [], 'bound': .10,
              'all_train_coefficients': coefficients, 'production_ready': False,
              'status': 'exploratory_only' if selected else 'baseline_fallback_no_arm_passed'}
    (args.out/'model.json').write_text(json.dumps(frozen, indent=2)+'\n')
    ev = frame.filter(pl.col('cohort') == 'R3DEV')
    uev = universe.filter(pl.col('cohort') == 'R3DEV')
    assert not set(tr['key']) & set(ev['key'])
    base_ev = metrics_with_universe(ev, ev['baseline'].to_numpy(), uev)
    diagnostics = {arm: compare(base_ev, metrics_with_universe(ev, apply_c1_residual(ev, np.asarray(coefficients[arm]), channels), uev))
                   for arm, channels in ARMS.items()}
    report = {'protocol': 'C1b new-spectral-increment readout', 'score_scope': 'adaptive exploratory residual-only OOF on reused R3TRAIN',
              'oof': reports, 'selected_arm': selected, 'reused_r3dev_fixed_arm_diagnostics': diagnostics,
              'holdout_opened': False, 'promotion_allowed': False, 'examined_cas9_arms_total': 6,
              'hypothesis': 'Separate baseline nuisance terms from applied CAS9 increment; saturation cause not independently demonstrated',
              'seconds': time.monotonic()-start, 'parent_report_sha256': hashlib.sha256((args.parent/'report.json').read_bytes()).hexdigest(),
              'code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'blockers': parent['blockers'],
              'official_submission': False}
    (args.out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'selected_arm': selected, 'seconds': report['seconds'], 'promotion_allowed': False}), flush=True)


if __name__ == '__main__':
    evaluate_increment()
