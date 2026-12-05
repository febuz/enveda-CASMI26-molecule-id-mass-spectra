"""Harness v4 cascade with per-level models, path ensemble and answer bands. TRAIN fits, DEV evaluates; HOLDOUT never read.

Pre-registered 21-11 in docs/AUDIT_2026-11-19.rst (cascade section + owner addendum on multiple ensembled paths):
  L1 class router P(class 1 | query), L2 coverage router P(truth in list | query): query-level aggregates; three estimators
     (LightGBM, logistic regression, isotonic on the strongest single TRAIN feature), probabilities averaged.
  L3 per-level rankers: R1 (class-1 TRAIN groups), R23 (class-2/3 TRAIN groups), R+fp features, seeds 17/41/83.
  L4 C0 = z(R+fp)+.15pop (reference); C1 soft cascade; C2 hard cascade; C3 class-1 specialist only; C4 path ensemble.
  Answer bands: P(top-1 correct) and E[RR] per molecule, 2-fold identity cross-fit on DEV, three estimators averaged.
  Decision: adopt best of C1-C4 iff clean min-proxy gain >= +0.011, perturbed >= 0, no NP class loses > 0.01.
"""
from pathlib import Path
import argparse, hashlib, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from analyze_v3 import with_gid, train_ranker, rr_table, boot, SEEDS
from analyze_v4 import load, proxies, cellv, MIX

QF = ['dmax', 'dmargin', 'n_hit05', 'n_hit07', 'top1cnt', 'emax', 'emargin', 'n_ehit05', 'analog', 'library', 'fp_mlp']
CLF = dict(objective='binary', learning_rate=.05, num_leaves=15, min_data_in_leaf=20, feature_fraction=.9, bagging_fraction=.8,
           bagging_freq=1, verbose=-1, num_threads=4)
REG = {**CLF, 'objective': 'regression'}


def add_fp(df, fpdir, part):
    f = pl.read_parquet(next(fpdir.rglob(f'fp_features_{part}.parquet'))); cols = [c for c in f.columns if c.startswith('fp_')]
    df = df.join(f, on=['mid', 'cond', 'cand_key'], how='left').with_columns([pl.col(c).fill_null(0.) for c in cols])
    return df.with_columns([(pl.col(c)-pl.col(c).max().over('gid')).alias(c+'_gap') for c in cols])


def second(c):
    return pl.col(c).sort(descending=True).slice(1, 1).first().fill_null(0.)


def query_table(df):
    aggs = [pl.col(c).max().alias('q_max_'+c) for c in QF]
    aggs += [(pl.col('dmax').max()-second('dmax')).alias('q_gap_dmax'), (pl.col('fp_mlp').max()-second('fp_mlp')).alias('q_gap_fp'),
             pl.len().log1p().alias('q_log_n'), pl.col('cut_spectrum_count').max().alias('q_spectra'),
             (pl.col('cls').first() == 'class1').alias('y_c1'), pl.col('label').any().alias('y_cov'),
             *[pl.col(c).first() for c in ('key', 'split', 'subset', 'cls', 'cond')]]
    return df.group_by('gid', maintain_order=True).agg(aggs)


QCOLS = ['q_max_'+c for c in QF]+['q_gap_dmax', 'q_gap_fp', 'q_log_n', 'q_spectra']


def auc(p, y):
    y = np.asarray(y, bool); r = np.argsort(np.argsort(p))+1.
    n1, n0 = y.sum(), (~y).sum()
    return float((r[y].sum()-n1*(n1+1)/2)/(n1*n0)) if n1 and n0 else None


def pav_fit(x, y):
    o = np.argsort(x, kind='stable'); xs, ys = x[o], y[o].astype(float)
    v, w, n = [], [], []
    for yi in ys:
        v.append(yi); w.append(1.); n.append(1)
        while len(v) > 1 and v[-2] > v[-1]:
            tw = w[-2]+w[-1]; tv = (v[-2]*w[-2]+v[-1]*w[-1])/tw; tn = n[-2]+n[-1]
            v.pop(); w.pop(); n.pop(); v[-1], w[-1], n[-1] = tv, tw, tn
    return xs, np.repeat(v, n)


def logit_fit(X, y, lam=1.):
    mu, sd = X.mean(0), X.std(0)+1e-9; Z = np.c_[np.ones(len(X)), (X-mu)/sd]; b = np.zeros(Z.shape[1])
    for _ in range(50):   # Newton / IRLS with L2 penalty (intercept unpenalised)
        p = 1/(1+np.exp(-Z@b)); W = p*(1-p)+1e-9; P = lam*np.eye(len(b)); P[0, 0] = 0
        b -= np.linalg.solve(Z.T@(Z*W[:, None])+P, Z.T@(p-y)+P@b)
    return lambda Xn: 1/(1+np.exp(-np.c_[np.ones(len(Xn)), (Xn-mu)/sd]@b))


def ridge_fit(X, y, lam=1.):
    mu, sd = X.mean(0), X.std(0)+1e-9; Z = np.c_[np.ones(len(X)), (X-mu)/sd]; P = lam*np.eye(Z.shape[1]); P[0, 0] = 0
    b = np.linalg.solve(Z.T@Z+P, Z.T@y)
    return lambda Xn: np.c_[np.ones(len(Xn)), (Xn-mu)/sd]@b


def three_estimators(Xtr, ytr, Xte, binary):
    """LightGBM + logistic/ridge + isotonic on the strongest single training feature; returns dict incl. 'ensemble'."""
    out = {}
    out['lgbm'] = np.mean([lgb.train({**(CLF if binary else REG), 'seed': s, 'bagging_seed': s, 'feature_fraction_seed': s},
                                     lgb.Dataset(Xtr, label=ytr.astype(float)), num_boost_round=300).predict(Xte) for s in SEEDS], axis=0)
    out['linear'] = (logit_fit if binary else ridge_fit)(Xtr, ytr.astype(float))(Xte)
    score = [abs(np.corrcoef(Xtr[:, j], ytr)[0, 1]) if Xtr[:, j].std() > 0 else 0. for j in range(Xtr.shape[1])]
    j = int(np.nanargmax(score)); xs, fs = pav_fit(Xtr[:, j], ytr)
    out['isotonic'] = np.interp(Xte[:, j], xs, fs); out['isotonic_feature'] = j
    ens = np.mean([out['lgbm'], out['linear'], out['isotonic']], axis=0)
    out['ensemble'] = np.clip(ens, 0, 1)
    return out


def ece(p, y, bins=10):
    e = 0.; edges = np.linspace(0, 1, bins+1)
    for a, b in zip(edges[:-1], edges[1:]):
        m = (p >= a) & ((p < b) if b < 1 else (p <= b))
        if m.any():
            e += m.mean()*abs(p[m].mean()-y[m].mean())
    return float(e)


def main():
    p = argparse.ArgumentParser()
    for n in ['eval', 'train', 'fp', 'rankers', 'pop', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    ev = add_fp(with_gid(load(a.eval, ['DEV'])), a.fp, 'eval'); tr = add_fp(with_gid(load(a.train, ['TRAIN'])), a.fp, 'train')
    assert set(ev['split'].unique().to_list()) == {'DEV'}, 'HOLDOUT must not be read'
    assert not set(tr['key'].unique().to_list()) & set(ev['key'].unique().to_list())
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    feats = json.loads((rdir/'features.json').read_text())
    pt = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls()
    pt = pt.group_by('inchikey14').agg(pl.col('pop').max())
    ev = ev.join(pt, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
    log(stage='loaded', dev_rows=ev.height, train_rows=tr.height)
    # L1 / L2 routers
    qtr, qev = query_table(tr), query_table(ev)
    Xtr, Xev = qtr.select(QCOLS).to_numpy().astype(float), qev.select(QCOLS).to_numpy().astype(float)
    rep = {'population': 'harness v4 NP DEV only; routers/rankers fit on TRAIN', 'routers': {}, 'cells': {}, 'proxies': {}, 'boot': {}, 'bands': {}}
    for name, col in (('L1_class1', 'y_c1'), ('L2_coverage', 'y_cov')):
        ytr, yev = qtr[col].to_numpy().astype(float), qev[col].to_numpy().astype(float)
        est = three_estimators(Xtr, ytr, Xev, True)
        rep['routers'][name] = {k: {'auc': auc(v, yev), 'brier': float(np.mean((v-yev)**2))} for k, v in est.items() if k in ('lgbm', 'linear', 'isotonic', 'ensemble')}
        rep['routers'][name]['isotonic_feature'] = QCOLS[est['isotonic_feature']]; rep['routers'][name]['train_rate'] = float(ytr.mean()); rep['routers'][name]['dev_rate'] = float(yev.mean())
        qev = qev.with_columns(pl.Series('P1' if name.startswith('L1') else 'Pcov', est['ensemble']))
    log(stage='routers', **{k: v['ensemble'] for k, v in rep['routers'].items()})
    # L3 rankers
    trp = tr.filter(pl.col('label').any().over('gid'))
    r1 = [train_ranker(trp.filter(pl.col('cls') == 'class1'), feats, s) for s in SEEDS]
    r23 = [train_ranker(trp.filter(pl.col('cls') != 'class1'), feats, s) for s in SEEDS]
    rfp = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]; assert len(rfp) == 3
    X = ev.select(feats).to_numpy().astype(np.float32)
    pred = lambda ms: np.mean([m.predict(X, num_threads=4) for m in ms], axis=0)
    ev = ev.with_columns(pl.Series('r1', pred(r1)), pl.Series('r23', pred(r23)), pl.Series('rfp', pred(rfp)))
    ev = ev.join(qev.select('gid', 'P1', 'Pcov'), on='gid', how='left', maintain_order='left')
    log(stage='rankers')
    # L4 final orders (intermediate z-scores materialised as columns: polars forbids nested window expressions)
    zx = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    P1, pop, dmax = pl.col('P1'), .15*pl.col('pop'), pl.col('dmax')
    gate = pl.when(dmax >= .7).then(10.*(1.+dmax)).otherwise(0.)
    ev = ev.with_columns(zr1=zx('r1'), zr23=zx('r23'), zrfp=zx('rfp'), zfus=zx('fusion'))
    ev = ev.with_columns(soft=P1*pl.col('zr1')+(1-P1)*pl.col('zr23'), spec1=P1*pl.col('zr1')+(1-P1)*pl.col('zrfp'), v5path=pl.col('zfus')+gate)
    ev = ev.with_columns(zsoft=zx('soft'), zspec1=zx('spec1'), zv5=zx('v5path'))
    ev = ev.with_columns(ens=(pl.col('zrfp')+pl.col('zsoft')+pl.col('zspec1')+pl.col('zv5'))/4)
    ev = ev.with_columns(zens=zx('ens'))
    cands = {'C0': pl.col('zrfp')+pop, 'C1': pl.col('zsoft')+pop, 'C2': pl.when(P1 >= .5).then(pl.col('zr1')).otherwise(pl.col('zr23'))+pop,
             'C3': pl.col('zspec1')+pop, 'C4': pl.col('zens')+pop, 'R1_only': pl.col('zr1')+pop, 'R23_only': pl.col('zr23')+pop}
    # score store for the model registry (DEV only): candidate-level scores of every path, for later ensemble search
    ev.select('gid', 'key', 'cls', 'cond', 'subset', 'split', 'cand_key', 'label', 'P1', 'Pcov', 'pop',
              *[pl.col(c).alias('score_'+c) for c in ('rfp', 'r1', 'r23', 'fusion', 'dmax', 'emax')]).write_parquet(a.out/'score_store_np_dev.parquet')
    tables = {k: rr_table(ev, v) for k, v in cands.items()}
    for k, t in tables.items():
        rep['proxies'][k] = {c: proxies(t, 'DEV', c) for c in ('clean', 'perturbed')}
        for cond in ('clean', 'perturbed'):
            for cls in ('class1', 'class2', 'class3'):
                x = t.filter((pl.col('split') == 'DEV') & (pl.col('subset') == 'NP') & (pl.col('cls') == cls) & (pl.col('cond') == cond))
                rep['cells'][f'{k}|{cond}|NP|{cls}'] = {'mrr': float(x['rr'].mean()) if x.height else None, 'top1': float(x['top1'].mean()) if x.height else None}
    for k in ('C1', 'C2', 'C3', 'C4'):
        for cond in ('clean', 'perturbed'):
            for cls in ('class1', 'class2', 'class3'):
                rep['boot'][f'{k}-C0|{cond}|NP|{cls}'] = boot(tables[k], tables['C0'], 'DEV', cls, ['NP'], cond)
    dec = {}
    for k in ('C1', 'C2', 'C3', 'C4'):
        g = lambda cond: min(rep['proxies'][k][cond][m]-rep['proxies']['C0'][cond][m] for m in MIX)
        worst = min(cellv(tables[k], 'DEV', ['NP'], c, 'clean')-cellv(tables['C0'], 'DEV', ['NP'], c, 'clean') for c in ('class1', 'class2', 'class3'))
        dec[k] = {'gain_clean_min_proxy': g('clean'), 'gain_perturbed_min_proxy': g('perturbed'), 'worst_np_class_clean': worst}
        dec[k]['ok'] = bool(dec[k]['gain_clean_min_proxy'] >= .011 and dec[k]['gain_perturbed_min_proxy'] >= 0 and worst >= -.01)
    ok = {k: v for k, v in dec.items() if v['ok']}
    rep['decision'] = {'candidates': dec, 'winner': max(ok, key=lambda k: ok[k]['gain_clean_min_proxy']) if ok else 'C0'}
    log(stage='decision', winner=rep['decision']['winner'])
    # answer bands for C0 and the winner: per-molecule P(top-1 correct) and E[RR], 2-fold identity cross-fit on DEV
    for k in sorted({'C0', rep['decision']['winner'], 'C4'}):
        g = (ev.with_columns(_s=cands[k]).sort(['gid', '_s'], descending=[False, True])
               .group_by('gid', maintain_order=True)
               .agg(pl.col('_s').first().alias('s1'), pl.col('_s').slice(1, 1).first().fill_null(0.).alias('s2'), pl.col('pop').first().alias('pop1'),
                    pl.len().log1p().alias('logn'), pl.col('label').cast(pl.Int8).arg_max().alias('pos'), pl.col('label').any().alias('cov'),
                    *[pl.col(c).first() for c in ('P1', 'Pcov', 'key', 'cls', 'cond', 'subset')]))
        g = g.with_columns(rank=pl.when(pl.col('cov')).then(pl.col('pos')+1).otherwise(None))
        g = g.with_columns(rr=pl.when(pl.col('rank') <= 25).then(1/pl.col('rank')).otherwise(0.).fill_null(0.),
                           top1=(pl.col('rank') == 1).fill_null(False).cast(pl.Float64), gap=pl.col('s1')-pl.col('s2'),
                           fold=pl.col('key').map_elements(lambda s: int(hashlib.sha256((s+'band').encode()).hexdigest(), 16) % 2, return_dtype=pl.Int64))
        Xb = g.select('P1', 'Pcov', 'gap', 'pop1', 'logn').to_numpy().astype(float); folds = g['fold'].to_numpy()
        res = {}
        for target, binary in (('top1', True), ('rr', False)):
            y = g[target].to_numpy(); pred_ = {e: np.zeros(len(y)) for e in ('lgbm', 'linear', 'isotonic', 'ensemble')}
            for f in (0, 1):
                te, trn = folds == f, folds != f
                est = three_estimators(Xb[trn], y[trn], Xb[te], binary)
                for e in pred_:
                    pred_[e][te] = est[e]
            res[target] = {e: {'brier' if binary else 'mse': float(np.mean((v-y)**2)), **({'ece': ece(v, y)} if binary else {})} for e, v in pred_.items()}
            g = g.with_columns(pl.Series('pred_'+target, pred_['ensemble']))
        cells = {}
        rng = np.random.default_rng(20261121)
        for (cls, cond), x in g.filter(pl.col('subset') == 'NP').group_by(['cls', 'cond']):
            pk = x.group_by('key').agg(pl.col('rr', 'top1', 'pred_rr', 'pred_top1').mean())
            arr = pk.select('rr', 'pred_rr', 'top1', 'pred_top1').to_numpy(); b = rng.integers(0, len(arr), (4000, len(arr)))
            bm = arr[b].mean(1)
            cells[f'{cls}|{cond}'] = {'n': len(arr), 'mrr_realized': float(arr[:, 0].mean()), 'mrr_predicted': float(arr[:, 1].mean()),
                                      'mrr_predicted_band95': [float(np.quantile(bm[:, 1], .025)), float(np.quantile(bm[:, 1], .975))],
                                      'mrr_realized_band95': [float(np.quantile(bm[:, 0], .025)), float(np.quantile(bm[:, 0], .975))],
                                      'top1_realized': float(arr[:, 2].mean()), 'top1_predicted': float(arr[:, 3].mean())}
        rep['bands'][k] = {'estimators': res, 'cells': cells}
        g.write_parquet(a.out/f'bands_{k}.parquet')
    rep['seconds'] = time.monotonic()-t0; rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'cascade_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', winner=rep['decision']['winner'])


if __name__ == '__main__':
    main()
