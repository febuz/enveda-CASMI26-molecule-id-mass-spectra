"""Theory-weighted ranking on harness v4 NP DEV (owner principle 21-11: use library recognition, do not lean on it).

Pre-registered in docs/AUDIT_2026-11-19.rst. Variants (+0.15*pop each): C0 frozen R+fp; T theory-only ranker (library-blind);
D full ranker trained with library-feature dropout (50% of TRAIN groups by gid hash); B blend z(z(R+fp)+z(T)).
Reports per class/condition MRR/top-1, perturbed retention and library reliance (share of gain importance on library features).
"""
from pathlib import Path
import argparse, hashlib, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from analyze_v3 import with_gid, train_ranker, rr_table, boot, SEEDS
from analyze_v4 import load, proxies, cellv, MIX

LIB = ['analog', 'library', 'dmax', 'dmargin', 'n_hit05', 'n_hit07', 'top1cnt', 'emax', 'emargin', 'n_ehit05', 'rk']


def add_fp(df, fpdir, part):
    f = pl.read_parquet(next(fpdir.rglob(f'fp_features_{part}.parquet'))); cols = [c for c in f.columns if c.startswith('fp_')]
    df = df.join(f, on=['mid', 'cond', 'cand_key'], how='left').with_columns([pl.col(c).fill_null(0.) for c in cols])
    return df.with_columns([(pl.col(c)-pl.col(c).max().over('gid')).alias(c+'_gap') for c in cols])


def reliance(models, feats):
    g = np.mean([m.feature_importance('gain') for m in models], axis=0); g = g/g.sum()
    return float(sum(v for f, v in zip(feats, g) if f in LIB)), dict(sorted(zip(feats, g.round(4).tolist()), key=lambda x: -x[1])[:12])


def main():
    p = argparse.ArgumentParser()
    for n in ['eval', 'train', 'fp', 'rankers', 'pop', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    ev = add_fp(with_gid(load(a.eval, ['DEV'])), a.fp, 'eval'); tr = add_fp(with_gid(load(a.train, ['TRAIN'])), a.fp, 'train')
    assert set(ev['split'].unique().to_list()) == {'DEV'} and not set(tr['key'].unique().to_list()) & set(ev['key'].unique().to_list())
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    feats = json.loads((rdir/'features.json').read_text()); theory = [f for f in feats if f not in LIB]
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ev = ev.join(pop, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
    trp = tr.filter(pl.col('label').any().over('gid'))
    drop = trp['gid'].map_elements(lambda g: int(hashlib.sha256((g+'libdrop').encode()).hexdigest(), 16) % 2 == 0, return_dtype=pl.Boolean)
    trd = trp.with_columns([pl.when(drop).then(0.).otherwise(pl.col(c)).alias(c) for c in LIB if c in trp.columns])
    c0 = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]; assert len(c0) == 3
    mt = [train_ranker(trp, theory, s) for s in SEEDS]; md = [train_ranker(trd, feats, s) for s in SEEDS]
    log(stage='trained', theory_features=len(theory), library_features=len([f for f in feats if f in LIB]))
    X, XT = ev.select(feats).to_numpy().astype(np.float32), ev.select(theory).to_numpy().astype(np.float32)
    pr = lambda ms, x: np.mean([m.predict(x, num_threads=4) for m in ms], axis=0)
    ev = ev.with_columns(pl.Series('s_c0', pr(c0, X)), pl.Series('s_t', pr(mt, XT)), pl.Series('s_d', pr(md, X)))
    zx = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    ev = ev.with_columns(z_c0=zx('s_c0'), z_t=zx('s_t'), z_d=zx('s_d')).with_columns(blend=pl.col('z_c0')+pl.col('z_t')).with_columns(z_b=zx('blend'))
    popx = .15*pl.col('pop')
    cands = {'C0': pl.col('z_c0')+popx, 'T': pl.col('z_t')+popx, 'D': pl.col('z_d')+popx, 'B': pl.col('z_b')+popx}
    tables = {k: rr_table(ev, v) for k, v in cands.items()}
    rel = {'C0': reliance(c0, feats), 'T': reliance(mt, theory), 'D': reliance(md, feats)}
    rep = {'population': 'harness v4 NP DEV only', 'library_features': LIB, 'reliance': {k: {'library_share': v[0], 'top_gain': v[1]} for k, v in rel.items()},
           'proxies': {}, 'cells': {}, 'boot': {}, 'decision': {}}
    for k, t in tables.items():
        rep['proxies'][k] = {c: proxies(t, 'DEV', c) for c in ('clean', 'perturbed')}
        for cond in ('clean', 'perturbed'):
            for cls in ('class1', 'class2', 'class3'):
                x = t.filter((pl.col('split') == 'DEV') & (pl.col('subset') == 'NP') & (pl.col('cls') == cls) & (pl.col('cond') == cond))
                rep['cells'][f'{k}|{cond}|{cls}'] = {'mrr': float(x['rr'].mean()) if x.height else None, 'top1': float(x['top1'].mean()) if x.height else None}
    for k in ('T', 'D', 'B'):
        for cond in ('clean', 'perturbed'):
            for cls in ('class1', 'class2', 'class3'):
                rep['boot'][f'{k}-C0|{cond}|{cls}'] = boot(tables[k], tables['C0'], 'DEV', cls, ['NP'], cond)
        g = {c: min(rep['proxies'][k][c][m]-rep['proxies']['C0'][c][m] for m in MIX) for c in ('clean', 'perturbed')}
        worst = min(cellv(tables[k], 'DEV', ['NP'], c, 'clean')-cellv(tables['C0'], 'DEV', ['NP'], c, 'clean') for c in ('class1', 'class2', 'class3'))
        lib_share = rel[k][0] if k in rel else (rel['C0'][0]+rel['T'][0])/2
        reduction = 1-lib_share/max(rel['C0'][0], 1e-9)
        rep['decision'][k] = {'gain_clean_min_proxy': g['clean'], 'gain_perturbed_min_proxy': g['perturbed'], 'worst_np_class_clean': worst,
                              'library_share': lib_share, 'library_reliance_reduction': reduction,
                              'promote': bool(g['clean'] >= .011 and g['perturbed'] >= 0 and worst >= -.01),
                              'preferred_candidate': bool(g['clean'] >= -.005 and (g['perturbed'] >= .011 or reduction >= .30))}
    rep['seconds'] = time.monotonic()-t0; rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'theory_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', decision=rep['decision'], reliance={k: v['library_share'] for k, v in rep['reliance'].items()})


if __name__ == '__main__':
    main()
