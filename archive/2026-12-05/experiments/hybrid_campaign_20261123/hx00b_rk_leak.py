"""HX-00b (23/24-11, Claude): the frozen-engine score `rk` and `fusion` still carry the novel truth's catalogue COCONUT flag.

Finding (HX-00 shortcut probe, casmi26-h2a/hx00): on corrected T2u DEV class-3 groups `rk` ALONE reaches MRR@25 0.25 (uniform 0.03,
production B 0.05). Cause: harness_t9 computes rk = engine.model.predict(pair_features(recs) + v1) with int(r['coconut']) from the
truth's own catalogue row, and fusion = .25 rrf(analog) + .75 rrf(rk). The corrected treatment (analyze_h2a/h2b/h2c prep) zeroes
the `coconut` column but leaves rk/fusion as computed with coconut = 1. At test time a novel truth enters via expansion/PubChem with
coconut = 0, so its rk is lower.

This job recomputes rk and fusion exactly with the frozen engine (sha e82e3775...), once as a sanity check on the raw panel
(must reproduce the stored rk/fusion) and once with coconut = 0 for every novel-truth row (rk_corr, fusion_corr). It then
evaluates PROD, H2b (V16/V17 ranker) and H2c arms on T2u DEV and H1-PCP300 DEV under both versions with the same scoring as
analyze_h2b/analyze_h2c (their own prep functions, imported), paired per identity, W .25/.20/.55, deterministic cand_key ties.
Decision-relevant output: the rk-corrected deltas vs PROD (and PROD's own rk-corrected class-3 level).
Kaggle CPU, no pandas. Attribution: Claude (Opus 5.5).
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb

W = {'class1': .25, 'class2': .20, 'class3': .55}


def recompute(t, engine, fix_truth):
    """rk/fusion from the frozen engine on the panel's own FEATURES+NAMES columns; fix_truth -> coconut 0 for novel truths."""
    names = engine.feature_name()
    x = t.select([pl.when((pl.col('catv') == 'novel') & pl.col('label')).then(0.).otherwise(pl.col(c).cast(pl.Float64)).alias(c)
                  if (c == 'coconut' and fix_truth) else pl.col(c).cast(pl.Float64) for c in names]).to_numpy().astype(np.float32)
    rk = engine.predict(x, num_threads=4)
    t = t.with_columns(pl.Series('_rk', rk), pl.int_range(pl.len()).alias('_row'))
    rrf = lambda c: 1./(10.+pl.col(c).rank('ordinal', descending=True).over('gid'))   # ordinal = stable order of appearance
    t = t.with_columns((.25*rrf('analog')+.75*rrf('_rk')).alias('_fusion'))
    return t


def rr_of(df, score):
    r = (df.with_columns(_s=score).sort(['gid', '_s', 'cand_key'], descending=[False, True, False])
           .with_columns(_rank=pl.int_range(1, pl.len()+1).over('gid'))
           .group_by(['gid', 'key', 'cls']).agg(pl.when(pl.col('label')).then(pl.col('_rank')).otherwise(None).min().alias('rank')))
    r = r.with_columns(rr=pl.when(pl.col('rank') <= 25).then(1/pl.col('rank')).otherwise(0.).fill_null(0.))
    return r.group_by(['key', 'cls']).agg(pl.col('rr').mean())


def compare(res, ref='PROD', seed=20261124):
    J = res[ref].rename({'rr': ref})
    for k, v in res.items():
        if k != ref:
            J = J.join(v.rename({'rr': k}), on=['key', 'cls'], how='left')
    rng = np.random.default_rng(seed); out = {'mrr': {k: {c: float(J.filter(pl.col('cls') == c)[k].mean() or 0.) for c in W} for k in res}}
    out['lb'] = {k: sum(W[c]*out['mrr'][k][c] for c in W) for k in res}
    for k in [c for c in J.columns if c not in ('key', 'cls', ref)]:
        byc = {c: J.filter(pl.col('cls') == c).select((pl.col(k)-pl.col(ref)).alias('d'))['d'].to_numpy() for c in W}
        boots = [sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W if len(byc[c])) for _ in range(2000)]
        out.setdefault('vs_'+ref, {})[k] = {'d_lb': float(sum(W[c]*(byc[c].mean() if len(byc[c]) else 0.) for c in W)), 'lo90': float(np.quantile(boots, .10)),
                                           'd_class': {c: float(byc[c].mean()) if len(byc[c]) else 0. for c in W}}
    return out


def main():
    ap = argparse.ArgumentParser()
    for n in ('rankers', 'h2b', 'h2c', 'engine', 'pop', 'popfull', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--t2u', type=Path, action='append', required=True); ap.add_argument('--h1', type=Path, action='append', required=True)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    from analyze_v3 import with_gid
    from analyze_v4 import load
    import analyze_h2b as B, analyze_h2c as C
    engine = lgb.Booster(model_file=str(a.engine))
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    bundle = lambda d: (json.loads((d/'features.json').read_text()), [lgb.Booster(model_file=str(m)) for m in sorted(d.glob('classmixed_ranker_seed*.txt'))])
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    M = {'prod': bundle(rdir)}
    for name in ('H2b_bal', 'H2b_nococo'):
        M[name] = bundle(next(q.parent for q in a.h2b.rglob('features.json') if q.parent.name == name))
    for name in ('H2c_bal_h6', 'H2c_nococo_h6', 'H2c_spec_only'):
        M[name] = bundle(next(q.parent for q in a.h2c.rglob('features.json') if q.parent.name == name))
    pred = lambda df, key: np.mean([m.predict(df.select(M[key][0]).to_numpy().astype(np.float32), num_threads=4) for m in M[key][1]], 0)
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    rep = {'engine_features': engine.feature_name(), 'suites': {}}
    for suite, dirs, mode in (('T2u', a.t2u, 't2u'), ('H1_PCP300', a.h1, 'h1_pcp300')):
        raw = with_gid(pl.concat([load(d, ['DEV']) for d in dirs], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
        chk = recompute(raw, engine, fix_truth=False)
        san = {'rk_maxabs': float((chk['_rk']-chk['rk']).abs().max()), 'fusion_maxabs': float((chk['_fusion']-chk['fusion']).abs().max())}
        cor = recompute(raw, engine, fix_truth=True); nt = (pl.col('catv') == 'novel') & pl.col('label')
        tr_ = cor.filter(nt).with_columns(
            (pl.col('_rk') < pl.col('rk')).alias('lower'), (pl.col('_rk')-pl.col('rk')).alias('drk'))
        san.update(novel_truth_rows=tr_.height, truth_coconut_share=float(raw.filter(nt)['truth_coconut'].mean() or 0.),
                   rk_lowered_share=float(tr_['lower'].mean() or 0.), rk_delta_median=float(tr_['drk'].median() or 0.))
        log(stage='sanity', suite=suite, **san)
        assert san['rk_maxabs'] < 1e-4, f'rk not reproduced: {san}'
        res = {}
        for ver, df in (('raw', raw), ('rkcorr', cor.with_columns(pl.col('_rk').cast(pl.Float32).alias('rk'), pl.col('_fusion').cast(pl.Float32).alias('fusion')))):
            df = df.drop([c for c in ('_rk', '_fusion', '_row') if c in df.columns])
            pb = B.prep_panel(df, pop, ppop, mode=mode); pc = C.prep_panel(df, pop, ppop, mode=mode)
            pb = pb.with_columns(pl.Series('s_prod', pred(pb, 'prod')), pl.Series('s_bal', pred(pb, 'H2b_bal')), pl.Series('s_nc', pred(pb, 'H2b_nococo')))
            pc = pc.with_columns(pl.Series('s_prod', pred(pc, 'prod')), pl.Series('s_bal6', pred(pc, 'H2c_bal_h6')), pl.Series('s_nc6', pred(pc, 'H2c_nococo_h6')),
                                 pl.Series('s_spec', pred(pc, 'H2c_spec_only')))
            arms = {'PROD': rr_of(pb, z('s_prod')+.15*pl.col('pop_e1')),
                    'H2b_nococo': rr_of(pb, z('s_nc')+.15*pl.col('pop_e1')),
                    'H2b_ens_all3': rr_of(pb, .40*z('s_prod')+.30*z('s_bal')+.30*z('s_nc')+.15*pl.col('pop_e1')),
                    'H2c_spec_only': rr_of(pc, z('s_spec')+.15*pl.col('pop_e1')),
                    'H2c_ens_all3': rr_of(pc, .35*z('s_prod')+.35*z('s_bal6')+.30*z('s_nc6')+.15*pl.col('pop_e1'))}
            res[ver] = compare(arms)
            log(stage='eval', suite=suite, version=ver, lb=res[ver]['lb'], c3={k: v['class3'] for k, v in res[ver]['mrr'].items()})
        rep['suites'][suite] = {'sanity': san, **res}
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'hx00b_rk_leak.json').write_text(json.dumps(rep, indent=1, default=float)); log(stage='done')


if __name__ == '__main__':
    main()
