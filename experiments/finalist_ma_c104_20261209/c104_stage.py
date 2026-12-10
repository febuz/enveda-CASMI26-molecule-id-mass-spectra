"""c104 context ranker as the last ranking step of a finalist notebook (Claude, 9 December 2026).

The ranker is Codex's LightGBM LambdaRank model from experiments/c104_context_ranking_20261208 (PR #151). Its decision
rule is copied unchanged from apply_ranking.py: per molecule it scores a shortlist (the first twelve of the baseline
order plus at most six candidates with a positive direct library score), picks the best-scoring challenger and swaps it
with the baseline leader only if the leader's direct library score is below 0.70 and the score advantage is at least the
threshold from the training receipt. One swap per molecule at most.

The baseline order and its features are rebuilt from the notebook's own E5 dump the same way as context_features.py
(order_panel: `baseline` descending, then cand_key). The swap is applied to the finalist's final top-25 only when the
final rank 1 is the baseline leader and the challenger is in the final list; otherwise the molecule is left as it is
and counted. Label-free: no reference structure is read. No pandas.
"""
import hashlib
import json
import math

import numpy as np
import polars as pl

LOCK = 0.70
GROUP = 'molecule_id'


def order_panel(frame):
    frame = frame.sort([GROUP, 'baseline', 'cand_key'], descending=[False, True, False])
    return frame.with_columns(pl.col('cand_key').cum_count().over(GROUP).alias('baseline_rank'),
                              (pl.col('baseline').max().over(GROUP) - pl.col('baseline')).alias('baseline_gap'))


def shortlist(base):
    leading = base.filter(pl.col('baseline_rank') <= 12)
    witnesses = (base.filter(pl.col('dmax') > 0).sort([GROUP, 'dmax', 'cand_key'], descending=[False, True, False])
                 .group_by(GROUP, maintain_order=True).head(6))
    return pl.concat([leading, witnesses]).unique([GROUP, 'cand_key'], keep='first')


def decide(e5_dump, model, threshold):
    """Return one row per molecule whose challenger passes the gate (new_top, previous_top, advantage)."""
    if not math.isfinite(threshold):
        raise ValueError('A finite decision threshold is required')
    features = model.feature_name()
    if any(n in {'label', 'key', 'truth_rank_base', 'cohort', '_group', 'cand_key'} or n.startswith('truth_') for n in features):
        raise ValueError('The model expects evidence that is unavailable during inference')
    raw = [f for f in features if f not in ('baseline_rank', 'baseline_gap')]
    missing = sorted(set([*raw, 'baseline', 'dmax', 'cand_key', GROUP]) - set(e5_dump.columns))
    if missing:
        raise ValueError(f'E5 dump lacks ranker inputs: {missing}')
    panel = (e5_dump.select(GROUP, 'cand_key', 'baseline', *[c for c in raw if c not in ('dmax',)], 'dmax')
             .sort([GROUP, 'cand_key', 'baseline'], descending=[False, False, True])
             .unique([GROUP, 'cand_key'], keep='first'))
    sl = shortlist(order_panel(panel)).with_columns(*[pl.col(n).cast(pl.Float32) for n in features])
    scores = model.predict(sl.select(features).to_numpy(), num_threads=4)
    if not np.all(np.isfinite(scores)):
        raise ValueError('The ranker returned missing or infinite scores')
    scored = sl.select(GROUP, 'cand_key', 'baseline_rank', 'dmax').with_columns(pl.Series('score', scores))
    leaders = scored.filter(pl.col('baseline_rank') == 1).select(
        GROUP, pl.col('cand_key').alias('previous_top'), pl.col('score').alias('previous_score'), pl.col('dmax').alias('previous_direct'))
    if leaders.height != scored[GROUP].n_unique():
        raise ValueError('The shortlist needs exactly one baseline leader per molecule')
    challengers = (scored.sort([GROUP, 'score', 'baseline_rank', 'cand_key'], descending=[False, True, False, False])
                   .group_by(GROUP, maintain_order=True).first()
                   .select(GROUP, pl.col('cand_key').alias('new_top'), pl.col('baseline_rank').alias('challenger_rank'),
                           pl.col('score').alias('new_score')))
    decisions = (challengers.join(leaders, on=GROUP, validate='1:1')
                 .with_columns((pl.col('new_score') - pl.col('previous_score')).alias('advantage')))
    swaps = decisions.filter((pl.col('new_top') != pl.col('previous_top')) & (pl.col('previous_direct') < LOCK)
                             & (pl.col('advantage') >= threshold)).sort(GROUP)
    return swaps, {'molecules_scored': leaders.height, 'shortlist_rows': sl.height,
                   'gate_candidates': int((decisions['new_top'] != decisions['previous_top']).sum())}


def apply_to_final(by_mid, swaps):
    """Swap ranks 1 and p in the final (smiles, key) lists. Returns the new dict and per-outcome counts."""
    out, counts, applied = dict(by_mid), {'emitted': swaps.height, 'applied': 0, 'leader_differs': 0, 'challenger_absent': 0}, []
    for row in swaps.iter_rows(named=True):
        mid = str(row[GROUP]); top = list(out.get(mid) or [])
        keys = [k for _, k in top]
        if not keys or keys[0] != row['previous_top']:
            counts['leader_differs'] += 1; continue
        if row['new_top'] not in keys:
            counts['challenger_absent'] += 1; continue
        p = keys.index(row['new_top'])
        top[0], top[p] = top[p], top[0]
        out[mid] = top; counts['applied'] += 1
        applied.append({'molecule_id': mid, 'from_rank': p + 1, 'advantage': round(float(row['advantage']), 4)})
    return out, counts, applied


def run(by_mid, e5_dump_path, model_path, model_sha256, threshold):
    import lightgbm as lgb
    data = open(model_path, 'rb').read()
    if hashlib.sha256(data).hexdigest() != model_sha256:
        raise ValueError('Ranker model differs from its training receipt')
    model = lgb.Booster(model_str=data.decode('utf-8'))
    swaps, info = decide(pl.read_parquet(e5_dump_path), model, threshold)
    new_by_mid, counts, applied = apply_to_final(by_mid, swaps)
    changed = sum(1 for m in by_mid if (by_mid[m] or [None])[0] != (new_by_mid[m] or [None])[0])
    if changed != counts['applied']:
        raise ValueError(f'Rank-1 changes ({changed}) differ from applied swaps ({counts["applied"]})')
    receipt = {'stage': 'c104_context_ranker', 'model_sha256': model_sha256, 'threshold': threshold, 'features': model.feature_name(),
               **info, **counts, 'rank1_changed': changed, 'applied_examples': applied[:20]}
    print(json.dumps(receipt), flush=True)
    return new_by_mid, receipt
