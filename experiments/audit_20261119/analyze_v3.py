"""Harness v3 analysis: entropy-gated override and class-mixed LambdaRank, DEV selection, one CONFIRM opening.

Pre-registered (written before any v3 result was seen):
  candidates  V4 (reference), E(te) entropy override te in {0.6,0.7,0.8}, D&E (dmax>=0.7 and emax>=te),
              R = class-mixed LambdaRank on TRAIN panels (3 seeds, fixed params), R+V4-override, R+best-E override,
              R+repeat (R plus candidate-conditioned repeated bond-cut support),
              ablations R-noV2 (no fragment v2) and R-noEnt (no entropy features) for documentation only.
  objective   min over 3 LB-proxy formulas of the clean DEV mixture gain vs V4.
  constraints perturbed min-gain >= 0; no subset x class loses > 0.03 MRR vs V4 (clean DEV).
  winner      best objective among non-ablation candidates if > 0, else V4 (no change).
  confirm     CONFIRM split opened once for winner, V4, V0: paired identity bootstrap (4000).
Gate rules with margin/consensus belong to Codex's audit and are not selected here.
Addendum (19-11, before any v3 result): with --fp, also R+fp (ALL + fold-safe fingerprint-network scores
fp_mlp/fp_tf/fp_ens and their per-query gaps) and R+fp+V4; fp_only is a diagnostic, never selected.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from selection_guard import require_development_only, check_split_keys, development_scope

FEATURES = ['analog', 'library', 'coconut', 'mass_error_ppm', 'log_candidate_count', 'mass', 'logp', 'tpsa', 'hbd', 'hba', 'rings',
            'rotatable', 'sp3', 'heavy', 'fp_density']
NAMES = ['cut_intensity_coverage', 'cut_peak_coverage', 'cut_top10_coverage', 'cut_log_hypotheses', 'cut_match_precision',
         'loss_intensity_coverage', 'cut_applicable', 'cut_spectrum_count']
NAMES_V2 = ['v2_int1', 'v2_int12w', 'v2_peak12w', 'v2_top10w', 'v2_loghyp', 'v2_precision', 'v2_loss', 'v2_parsimony']
NAMES_V3 = ['rep_weighted_evidence', 'rep_hit_fraction', 'rep_support_mean', 'rep_unique_coverage', 'rep_supported_molecule_fraction']
EXTRA = ['dmax', 'dmargin', 'n_hit05', 'n_hit07', 'top1cnt', 'emax', 'emargin', 'n_ehit05']
ALL = FEATURES+NAMES+NAMES_V2+EXTRA+['rk']
SEEDS = (17, 41, 83)
PARAMS = dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[1, 5, 25], learning_rate=.05, num_leaves=31, min_data_in_leaf=50,
              feature_fraction=.8, bagging_fraction=.8, bagging_freq=1, lambdarank_truncation_level=25, verbose=-1, num_threads=4)
ROUNDS = 400
SHARES = (.28, .20, .52)


def load(folder, split):
    files = sorted(Path(folder).rglob('panels/*.parquet'))
    return (pl.concat([pl.scan_parquet(f).filter(pl.col('split') == split) for f in files],
                      how='vertical').collect() if files else None)


def with_gid(df):
    return df.with_columns(gid=pl.concat_str(['mid', 'cond', 'cls'], separator='|'))


def train_ranker(tr, feats, seed):
    tr = tr.sort('gid', maintain_order=True)
    sizes = tr.group_by('gid', maintain_order=True).len()['len'].to_numpy()
    ds = lgb.Dataset(tr.select(feats).to_numpy().astype(np.float32), label=tr['label'].cast(pl.Int32).to_numpy(), group=sizes,
                     feature_name=feats, free_raw_data=False)
    return lgb.train({**PARAMS, 'seed': seed, 'bagging_seed': seed, 'feature_fraction_seed': seed}, ds, num_boost_round=ROUNDS)


def rr_table(df, score):
    """Identity-level RR per (split, subset, cls, cond, key) using ordinal ranks (ties by candidate order, as in production)."""
    r = (df.with_columns(_s=score).with_columns(_rank=pl.col('_s').rank('ordinal', descending=True).over('gid'))
           .group_by(['gid', 'split', 'subset', 'cls', 'cond', 'key', 'truth_coconut'], maintain_order=True)
           .agg(pl.when(pl.col('label')).then(pl.col('_rank')).otherwise(None).min().alias('rank')))
    r = r.with_columns(rr=pl.when(pl.col('rank') <= 25).then(1/pl.col('rank')).otherwise(0.).fill_null(0.),
                       top1=(pl.col('rank') == 1).fill_null(False).cast(pl.Float64))
    return (r.group_by(['split', 'subset', 'cls', 'cond', 'key'])
             .agg(pl.col('rr').mean(), pl.col('top1').mean(), pl.col('truth_coconut').cast(pl.Float64).mean().alias('coconut')))


def cell(t, split, subsets, cls, cond, cov=False):
    x = t.filter((pl.col('split') == split) & pl.col('subset').is_in(subsets) & (pl.col('cls') == cls) & (pl.col('cond') == cond))
    if not x.height:
        return None
    return float((x['rr']*x['coconut']).mean()) if cov else float(x['rr'].mean())


def proxies(t, split, cond):
    c1 = cell(t, split, ['S1', 'S1b'], 'class1', cond)
    a = SHARES[0]*c1+SHARES[1]*cell(t, split, ['S1', 'S1b'], 'class2', cond, True)
    return {'pre': SHARES[0]*c1+SHARES[1]*cell(t, split, ['S2'], 'class2', cond, True)+SHARES[2]*cell(t, split, ['S2'], 'class3', cond, True),
            'class3=0': a, 'class3=S1': a+SHARES[2]*cell(t, split, ['S1', 'S1b'], 'class3', cond, True)}


def boot(t, ref, split, cls, subsets, cond, n=4000, seed=20261119):
    j = (t.filter((pl.col('split') == split) & pl.col('subset').is_in(subsets) & (pl.col('cls') == cls) & (pl.col('cond') == cond))
          .join(ref.filter((pl.col('split') == split) & (pl.col('cls') == cls) & (pl.col('cond') == cond)).select('key', 'subset', pl.col('rr').alias('rr0')),
                on=['key', 'subset']))
    if not j.height:
        return None
    d = (j['rr']-j['rr0']).to_numpy(); b = d[np.random.default_rng(seed).integers(0, len(d), (n, len(d)))].mean(1)
    return {'n': len(d), 'delta': float(d.mean()), 'ci95': [float(np.quantile(b, .025)), float(np.quantile(b, .975))],
            'wins': int((d > 0).sum()), 'losses': int((d < 0).sum())}


def main():
    p = argparse.ArgumentParser()
    for n in ['eval', 'train', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    p.add_argument('--fp', type=Path, default=None)
    p.add_argument('--dev-only', action='store_true', help='early look: DEV tables only, CONFIRM stays closed')
    a = p.parse_args()
    require_development_only(a.dev_only)
    a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    ev = with_gid(load(a.eval, 'DEV')); tr = with_gid(load(a.train, 'TRAIN'))
    split_check = check_split_keys(tr['key'].to_list(), ev['key'].to_list())
    FPF = []
    if a.fp is not None:   # fold-safe fingerprint-network scores (fpnet excluded every harness identity)
        def add_fp(df, part):
            f = pl.read_parquet(next(Path(a.fp).rglob(f'fp_features_{part}.parquet')))
            cols = [c for c in f.columns if c.startswith('fp_')]
            df = df.join(f, on=['mid', 'cond', 'cand_key'], how='left').with_columns([pl.col(c).fill_null(0.) for c in cols])
            return df.with_columns([(pl.col(c)-pl.col(c).max().over('gid')).alias(c+'_gap') for c in cols]), cols
        ev, cols = add_fp(ev, 'eval'); tr, _ = add_fp(tr, 'train'); FPF = cols+[c+'_gap' for c in cols]
    tr = tr.filter(pl.col('label').any().over('gid'))          # only panels where the truth is a candidate carry ranking signal
    report = {**development_scope(), **split_check, 'eval_rows': ev.height, 'train_rows': tr.height, 'train_groups': tr['gid'].n_unique(), 'train_identities': tr['key'].n_unique()}
    print(json.dumps(report), flush=True)

    # ---- class-mixed rankers (fixed params, 3 seeds); ablations ----
    sets = {'R': ALL, 'R+repeat': ALL+NAMES_V3,
            'R-noV2': [f for f in ALL if f not in NAMES_V2], 'R-noEnt': [f for f in ALL if f not in ('emax', 'emargin', 'n_ehit05')]}
    if FPF:
        sets['R+fp'] = ALL+FPF
    avail = set(ev.columns) & set(tr.columns)        # panels predating a feature family (e.g. rep_* v3) simply lack it
    sets = {k: [f for f in v if f in avail] for k, v in sets.items()}
    sets = {k: v for k, v in sets.items() if k == 'R' or v != sets['R']}
    report['feature_sets'] = {k: len(v) for k, v in sets.items()}
    scores, importance = {}, {}
    for name, feats in sets.items():
        models = [train_ranker(tr, feats, s) for s in SEEDS]
        X = ev.select(feats).to_numpy().astype(np.float32)
        scores[name] = np.mean([m.predict(X, num_threads=4) for m in models], axis=0)
        if name == 'R':
            gain = np.mean([m.feature_importance('gain') for m in models], axis=0)
            importance = dict(sorted(zip(feats, (gain/gain.sum()).round(4).tolist()), key=lambda x: -x[1])[:15])
        mdir = a.out/'rankers'/name.replace('+', 'plus'); mdir.mkdir(parents=True, exist_ok=True)
        for i, m in enumerate(models):
            m.save_model(str(mdir/f'classmixed_ranker_seed{SEEDS[i]}.txt'))
        (mdir/'features.json').write_text(json.dumps(feats))
        print(json.dumps({'trained': name, 'seconds': round(time.monotonic()-t0)}), flush=True)
    report['R_gain_importance_top15'] = importance

    # ---- candidate scorings (all on the same eval panels) ----
    fus, dmax, emax = pl.col('fusion'), pl.col('dmax'), pl.col('emax')
    big = lambda cond, val: pl.when(cond).then(10.*(1.+val)).otherwise(0.)
    ev = ev.with_columns([pl.Series(k, v) for k, v in scores.items()])
    rrf = lambda c: 1/(10+pl.col(c).rank('ordinal', descending=True).over('gid'))
    cands = {'V4a': fus, 'V4': fus+big(dmax >= .7, dmax)}
    for te in (.6, .7, .8):
        cands[f'E{te}'] = fus+big(emax >= te, emax)
        cands[f'D&E{te}'] = fus+big((dmax >= .7) & (emax >= te), emax)
    for name in scores:
        cands[name] = pl.col(name)
        if name in ('R', 'R+fp'):
            cands[name+'+V4'] = rrf(name)+big(dmax >= .7, dmax)
    if FPF:
        cands['fp_only'] = pl.col('fp_ens') if 'fp_ens' in FPF else pl.col(FPF[0])
    tables = {k: rr_table(ev, v) for k, v in cands.items()}
    s0 = pl.read_parquet(next(Path(a.eval).rglob('summary_eval.parquet')))
    v0 = (s0.filter(pl.col('variant') == 'V0').group_by(['split', 'subset', 'cls', 'cond', 'key'])
            .agg(pl.col('rr').mean(), (pl.col('rr') == 1).cast(pl.Float64).mean().alias('top1'), pl.col('truth_coconut').cast(pl.Float64).mean().alias('coconut')))
    tables['V0'] = v0
    # consistency: panel-derived V4 must equal the inline harness V4
    v4s = s0.filter(pl.col('variant') == 'V4').group_by(['split', 'subset', 'cls', 'cond', 'key']).agg(pl.col('rr').mean())
    chk = tables['V4'].join(v4s, on=['split', 'subset', 'cls', 'cond', 'key'], suffix='_inline')
    report['panel_vs_inline_V4_max_abs_diff'] = float((chk['rr']-chk['rr_inline']).abs().max())

    # best entropy override on DEV (pre-registered small grid), then R + best-E
    def objective(name, cond='clean'):
        pv, p4 = proxies(tables[name], 'DEV', cond), proxies(tables['V4'], 'DEV', cond)
        return min(pv[k]-p4[k] for k in pv)
    best_e = max([k for k in cands if k.startswith(('E', 'D&E'))], key=objective)
    cands['R+'+best_e] = rrf('R')+(big(emax >= float(best_e.split('E')[-1]), emax) if best_e.startswith('E') else
                                   big((dmax >= .7) & (emax >= float(best_e.split('E')[-1])), emax))
    tables['R+'+best_e] = rr_table(ev, cands['R+'+best_e])

    # ---- DEV table, objective, constraints ----
    dev = {}
    for name, t in tables.items():
        row = {'proxy_clean': proxies(t, 'DEV', 'clean'), 'proxy_perturbed': proxies(t, 'DEV', 'perturbed')}
        for cond in ('clean', 'perturbed'):
            for subsets, tag in ((['S1', 'S1b'], 'S1+S1b'), (['S2'], 'S2')):
                for cls in ('class1', 'class2', 'class3'):
                    v = cell(t, 'DEV', subsets, cls, cond)
                    if v is not None:
                        row[f'{cond}|{tag}|{cls}'] = v
        dev[name] = row
    eligible = {}
    for name in tables:
        if name in ('V0', 'V4', 'V4a', 'R-noV2', 'R-noEnt', 'fp_only'):
            continue
        g_clean, g_pert = objective(name), objective(name, 'perturbed')
        worst = min(dev[name].get(k, 0)-dev['V4'].get(k, 0) for k in dev['V4'] if k.startswith('clean|'))
        eligible[name] = {'gain_clean_min_proxy': g_clean, 'gain_perturbed_min_proxy': g_pert, 'worst_cell_vs_V4': worst,
                          'ok': g_pert >= 0 and worst >= -.03}
    ok = {k: v for k, v in eligible.items() if v['ok'] and v['gain_clean_min_proxy'] > 0}
    winner = max(ok, key=lambda k: ok[k]['gain_clean_min_proxy']) if ok else 'V4'
    report.update(dev=dev, selection=eligible, best_entropy_override=best_e, winner=winner)

    # ---- isomer panel (truth + same-mass candidates) on DEV for key variants ----
    iso = ev.filter(pl.col('split') == 'DEV').with_columns(tmass=pl.when(pl.col('label')).then(pl.col('mass')).otherwise(None).max().over('gid'))
    iso = iso.filter((pl.col('mass')-pl.col('tmass')).abs() < 1e-3)
    report['isomer_panel_dev'] = {k: float(rr_table(iso, cands[k]).filter(pl.col('cond') == 'clean')['rr'].mean())
                                  for k in ('V4a', 'V4', 'R', 'R-noV2', 'R+fp', 'fp_only', winner) if k in cands}

    if a.dev_only:
        report.update(seconds=time.monotonic()-t0, confirm='closed (dev-only run)', pandas_imported='pandas' in sys.modules)
        (a.out/'v3_analysis_dev.json').write_text(json.dumps(report, indent=1)); print(json.dumps({'winner_dev': winner}), flush=True); return
    # ---- CONFIRM: opened once, winner vs V4 and V0 ----
    conf = {'proxy_clean': {k: proxies(tables[k], 'CONFIRM', 'clean') for k in {winner, 'V4', 'V0'}},
            'proxy_perturbed': {k: proxies(tables[k], 'CONFIRM', 'perturbed') for k in {winner, 'V4', 'V0'}}}
    for ref in ('V4', 'V0'):
        for cond in ('clean', 'perturbed'):
            for subsets, tag in ((['S1', 'S1b'], 'S1+S1b'), (['S2'], 'S2')):
                for cls in ('class1', 'class2', 'class3'):
                    b = boot(tables[winner], tables[ref], 'CONFIRM', cls, subsets, cond)
                    if b:
                        conf[f'{winner}-{ref}|{cond}|{tag}|{cls}'] = b
    report['confirm'] = conf; report['seconds'] = time.monotonic()-t0; report['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'v3_analysis.json').write_text(json.dumps(report, indent=1))
    # driver config (experiments/final_notebook/casmi_final.py): winner name, ranker dir + feature order, gate
    base = winner.split('+V4')[0].split('+E')[0].split('+D&E')[0] if winner.startswith('R') else None
    cfg = {'winner': winner, 'ranker_subdir': base.replace('+', 'plus') if base else None,
           'features': json.loads((a.out/'rankers'/base.replace('+', 'plus')/'features.json').read_text()) if base else None,
           'selected_on': 'DEV (pre-registered objective)', 'confirm': {k: v for k, v in conf.items() if k.startswith('proxy')}}
    (a.out/'final_config.json').write_text(json.dumps(cfg, indent=1))
    print(json.dumps({'winner': winner, 'best_e': best_e, 'confirm_proxy_clean': conf['proxy_clean']}, indent=1), flush=True)


if __name__ == '__main__':
    main()
