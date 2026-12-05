"""Harness v4 (NP protocol) analysis: DEV selection, HOLDOUT opened once.

Pre-registered (21-11, before any v4 panel result was seen):
  candidates   V4 (reference), V4a, R (class-mixed LambdaRank, 3 seeds, fixed params from analyze_v3), R+repeat
               (Codex's rep_* features), R+fp (fold-safe-v4 fingerprint scores, if supplied), R+V4, R+fp+V4.
  NP proxy     mix = .25*c1 + .20*c2 + .55*c3 with c1 from NP+S1 class 1, c2/c3 from NP (all NP truths are in COCONUT);
               sensitivity formulas: c3 weight 0 ('c3=0') and halved ('c3/2'). Objective = min over the three formulas
               of the clean DEV gain vs V4.
  constraints  perturbed min-gain >= 0; no NP class loses > 0.03 vs V4 (clean DEV).
  addendum     (21-11, before any v4 result) entropy override E{0.6,0.7,0.8}: best on NP DEV, then R*+E_best for every ranker.
  winner       best objective among non-reference candidates if > 0, else V4. HOLDOUT: winner, V4, V0 once, paired
               bootstrap (4000) per class; final_config.json written for experiments/final_notebook/casmi_final.py.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from analyze_v3 import ALL, NAMES_V3, SEEDS, with_gid, train_ranker, rr_table, boot

MIX = {'primary': (.25, .20, .55), 'c3=0': (.25, .20, 0.), 'c3/2': (.25, .20, .275)}


def load(folder, splits):
    files = sorted(Path(folder).rglob('panels/*.parquet'))
    return pl.concat([pl.scan_parquet(f).filter(pl.col('split').is_in(splits)) for f in files], how='vertical').collect()


def cellv(t, split, subsets, cls, cond):
    x = t.filter((pl.col('split') == split) & pl.col('subset').is_in(subsets) & (pl.col('cls') == cls) & (pl.col('cond') == cond))
    return float(x['rr'].mean()) if x.height else 0.


def proxies(t, split, cond):
    c1 = cellv(t, split, ['NP', 'S1'], 'class1', cond); c2 = cellv(t, split, ['NP'], 'class2', cond); c3 = cellv(t, split, ['NP'], 'class3', cond)
    return {k: w[0]*c1+w[1]*c2+w[2]*c3 for k, w in MIX.items()}


def main():
    p = argparse.ArgumentParser()
    for n in ['eval', 'train', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    p.add_argument('--fp', type=Path, default=None)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    ev = with_gid(load(a.eval, ['DEV', 'HOLDOUT'])); tr = with_gid(load(a.train, ['TRAIN']))
    overlap = set(tr['key'].unique().to_list()) & set(ev['key'].unique().to_list())
    assert not overlap, f'train/eval identity overlap {len(overlap)}'
    FPF = []
    if a.fp is not None:
        def add_fp(df, part):
            f = pl.read_parquet(next(Path(a.fp).rglob(f'fp_features_{part}.parquet')))
            cols = [c for c in f.columns if c.startswith('fp_')]
            df = df.join(f, on=['mid', 'cond', 'cand_key'], how='left').with_columns([pl.col(c).fill_null(0.) for c in cols])
            return df.with_columns([(pl.col(c)-pl.col(c).max().over('gid')).alias(c+'_gap') for c in cols]), cols
        ev, cols = add_fp(ev, 'eval'); tr, _ = add_fp(tr, 'train'); FPF = cols+[c+'_gap' for c in cols]
    tr = tr.filter(pl.col('label').any().over('gid'))
    avail = set(ev.columns) & set(tr.columns)
    sets = {'R': ALL, 'R+repeat': ALL+NAMES_V3}
    if FPF:
        sets['R+fp'] = ALL+FPF; sets['R+fp+repeat'] = ALL+FPF+NAMES_V3
    sets = {k: [f for f in v if f in avail] for k, v in sets.items()}
    sets = {k: v for k, v in sets.items() if k == 'R' or v != sets['R']}
    report = {'protocol': 'harness_v4_np', 'eval_rows': ev.height, 'train_rows': tr.height, 'train_identities': tr['key'].n_unique(),
              'eval_identities': ev['key'].n_unique(), 'feature_sets': {k: len(v) for k, v in sets.items()}}
    print(json.dumps(report), flush=True)
    scores = {}
    for name, feats in sets.items():
        models = [train_ranker(tr, feats, s) for s in SEEDS]
        scores[name] = np.mean([m.predict(ev.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in models], axis=0)
        mdir = a.out/'rankers'/name.replace('+', 'plus'); mdir.mkdir(parents=True, exist_ok=True)
        for i, m in enumerate(models):
            m.save_model(str(mdir/f'classmixed_ranker_seed{SEEDS[i]}.txt'))
        (mdir/'features.json').write_text(json.dumps(feats))
        if name == 'R':
            g = np.mean([m.feature_importance('gain') for m in models], axis=0)
            report['R_gain_top15'] = dict(sorted(zip(feats, (g/g.sum()).round(4).tolist()), key=lambda x: -x[1])[:15])
        print(json.dumps({'trained': name, 'seconds': round(time.monotonic()-t0)}), flush=True)
    ev = ev.with_columns([pl.Series(k, v) for k, v in scores.items()])
    fus, dmax = pl.col('fusion'), pl.col('dmax')
    big = lambda cond, val: pl.when(cond).then(10.*(1.+val)).otherwise(0.)
    rrf = lambda c: 1/(10+pl.col(c).rank('ordinal', descending=True).over('gid'))
    emax = pl.col('emax')
    cands = {'V4a': fus, 'V4': fus+big(dmax >= .7, dmax)}
    for te in (.6, .7, .8):
        cands[f'E{te}'] = fus+big(emax >= te, emax)
    for name in scores:
        cands[name] = pl.col(name); cands[name+'+V4'] = rrf(name)+big(dmax >= .7, dmax)
    tables = {k: rr_table(ev, v) for k, v in cands.items()}
    # addendum 21-11 (before any v4 result): best entropy override on NP DEV, combined with every ranker
    def dev_min_gain(t):
        return min(proxies(t, 'DEV', 'clean')[k]-proxies(tables['V4'], 'DEV', 'clean')[k] for k in MIX)
    best_e = max((f'E{te}' for te in (.6, .7, .8)), key=lambda k: dev_min_gain(tables[k]))
    te = float(best_e[1:])
    for name in scores:
        cands[name+'+'+best_e] = rrf(name)+big(emax >= te, emax); tables[name+'+'+best_e] = rr_table(ev, cands[name+'+'+best_e])
    report['best_entropy_override'] = best_e
    s0 = pl.read_parquet(next(Path(a.eval).rglob('summary_eval.parquet')))
    tables['V0'] = (s0.filter(pl.col('variant') == 'V0').group_by(['split', 'subset', 'cls', 'cond', 'key'])
                      .agg(pl.col('rr').mean(), (pl.col('rr') == 1).cast(pl.Float64).mean().alias('top1'), pl.col('truth_coconut').cast(pl.Float64).mean().alias('coconut')))
    dev = {}
    for name, t in tables.items():
        row = {'proxy_clean': proxies(t, 'DEV', 'clean'), 'proxy_perturbed': proxies(t, 'DEV', 'perturbed')}
        for cond in ('clean', 'perturbed'):
            for subs, tag in ((['NP'], 'NP'), (['S1'], 'S1')):
                for cls in ('class1', 'class2', 'class3'):
                    row[f'{cond}|{tag}|{cls}'] = cellv(t, 'DEV', subs, cls, cond)
        dev[name] = row
    def gain(name, cond):
        pv, p4 = dev[name]['proxy_'+cond], dev['V4']['proxy_'+cond]
        return min(pv[k]-p4[k] for k in pv)
    sel = {}
    for name in tables:
        if name in ('V0', 'V4', 'V4a') or (name.startswith('E') and '+' not in name):
            continue
        worst = min(dev[name][f'clean|NP|{c}']-dev['V4'][f'clean|NP|{c}'] for c in ('class1', 'class2', 'class3'))
        sel[name] = {'gain_clean': gain(name, 'clean'), 'gain_perturbed': gain(name, 'perturbed'), 'worst_np_class': worst}
        sel[name]['ok'] = sel[name]['gain_perturbed'] >= 0 and worst >= -.03
    ok = {k: v for k, v in sel.items() if v['ok'] and v['gain_clean'] > 0}
    winner = max(ok, key=lambda k: ok[k]['gain_clean']) if ok else 'V4'
    report.update(dev=dev, selection=sel, winner=winner)
    hold = {'proxy_clean': {k: proxies(tables[k], 'HOLDOUT', 'clean') for k in {winner, 'V4', 'V0'}},
            'proxy_perturbed': {k: proxies(tables[k], 'HOLDOUT', 'perturbed') for k in {winner, 'V4', 'V0'}}}
    for ref in ('V4', 'V0'):
        for cond in ('clean', 'perturbed'):
            for cls in ('class1', 'class2', 'class3'):
                b = boot(tables[winner], tables[ref], 'HOLDOUT', cls, ['NP'], cond)
                if b:
                    hold[f'{winner}-{ref}|{cond}|NP|{cls}'] = b
    report['holdout'] = hold; report['seconds'] = time.monotonic()-t0; report['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'v4_analysis.json').write_text(json.dumps(report, indent=1))
    base = winner.split('+V4')[0].split('+E')[0] if winner.startswith('R') else None
    cfg = {'winner': winner, 'ranker_subdir': base.replace('+', 'plus') if base else None,
           'features': json.loads((a.out/'rankers'/base.replace('+', 'plus')/'features.json').read_text()) if base else None,
           'selected_on': 'harness v4 NP DEV (pre-registered)', 'holdout': {k: v for k, v in hold.items() if k.startswith('proxy')}}
    (a.out/'final_config.json').write_text(json.dumps(cfg, indent=1))
    print(json.dumps({'winner': winner, 'holdout_proxy_clean': hold['proxy_clean']}, indent=1), flush=True)


if __name__ == '__main__':
    main()
