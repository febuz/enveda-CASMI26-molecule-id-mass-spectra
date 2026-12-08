"""V39ag design read (Claude, 8 December 2026): how much of the V39af dev gain survives when the rankers use only features
that exist at test time, on top-100 groups (owner: rank 100, not 25)?

Facts this read starts from:
* V39af node2 validation (bus #2006): FRESHDEV baseline 0.3268 -> cascade 0.4489 (+0.122). LB: V39ba 0.373 vs its base
  V39ac v2 0.383 (-0.010). So the dev gain did not transfer.
* 15 of the 84 panel features are absent from the production e5_dump (arm_deploy_20261206/v39aa_v2_out/e5_dump.parquet) and
  were filled with 0.0 at test time in V39ba/V39bc (pc_rank, pc_pop, pc_rank2, rep_*, fusion, cas9_*, fp_density_gap,
  pop, parent_pop, grp_dmax_max). The dump has pop under the name pop_e1 (patch_driver.py: "pop_e1 (= pop)").
* Some shared features are degenerate in the dump (p10 = p90, e.g. emargin = -1 everywhere) but not in the panels.

Read (diagnostic on node2 CPU, LightGBM lambdarank only; no notebook, no submission):
* groups cut to the incumbent's top-K (K=100, by `baseline`, the panel/dump M1 incumbent); truth beyond K counts as a miss;
* feature sets: ALL (84, as V39af trained), SAFE (in the dump, + pop via pop_e1, minus dump-degenerate), SAFE_Z (SAFE
  without the raw _s* ranker scores), and SAFE on full groups (no cut) for comparison;
* fit on R3TRAIN, early stop on R3DEV ndcg@25 (first metric only), report R3DEV and FRESHDEV MRR@25 per class and wcomp
  (class weights 0.25/0.20/0.55), each with the incumbent rank-1 lock + RRF (w in 0.75, 1, 1.5, 3) as in the V39af apply;
* identity overlap between cohorts (key) is reported.
Usage: python3 parity_ablation.py E5FULL_DIR E5_DUMP_PARQUET THREADS OUT_JSON
"""
import json, sys, time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import polars as pl

W = {'class1': 0.25, 'class2': 0.20, 'class3': 0.55}
EXC = {'_group', 'key', 'cls', 'mid', 'catv', 'cond', 'cohort', 'cand_key', 'label', 'draw', 'n_cand', 'n_spectra', 'baseline'}
TOK = ('truth_', 'inchikey', 'cand_key', 'cohort', 'label')
K = 100


def panel_features(schema):
    return [c for c in schema if c not in EXC and not any(t in c.lower() for t in TOK)]


def load(files, cohorts, feats):
    out = []
    for i, f in enumerate(files):
        d = pl.read_parquet(f, columns=['_group', 'key', 'cls', 'cohort', 'label', 'baseline'] + feats)
        d = d.filter(pl.col('cohort').is_in(cohorts))
        out.append(d.with_columns((pl.lit(f'p{i}_') + pl.col('_group').cast(pl.Utf8)).alias('qgroup')))
    d = pl.concat(out, how='vertical_relaxed')
    return d.with_columns(pl.col('baseline').rank('ordinal', descending=True).over('qgroup').alias('brank')).sort(['qgroup', 'brank'])


def arrays(d, feats, k):
    if k:
        d = d.filter(pl.col('brank') <= k)
    X = np.nan_to_num(d.select(feats).to_numpy().astype(np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    g = d.group_by('qgroup', maintain_order=True).agg(pl.len().alias('n'), pl.col('cls').first())
    return X, d['label'].to_numpy().astype(np.int32), g['n'].to_numpy(), g['cls'].to_numpy(), d['baseline'].to_numpy().astype(np.float64)


def rr25(score, y, sizes):
    out, pos = np.zeros(len(sizes)), 0
    for j, n in enumerate(sizes):
        s, l = score[pos:pos + n], y[pos:pos + n]; pos += n
        if l.sum():
            o = np.argsort(-s, kind='mergesort')[:25]; h = np.flatnonzero(l[o] > 0)
            out[j] = 1.0 / (h[0] + 1) if len(h) else 0.0
    return out


def lock_rrf(model, base, sizes, w):
    """Incumbent rank-1 stays rank 1; the rest by RRF 1/(3+rank_incumbent) + w/(3+rank_model) (the V39af apply rule)."""
    out, pos = np.empty_like(model), 0
    for n in sizes:
        b, m = base[pos:pos + n], model[pos:pos + n]
        rb = np.argsort(np.argsort(-b, kind='mergesort')) + 1; rm = np.argsort(np.argsort(-m, kind='mergesort')) + 1
        r = 1.0 / (3.0 + rb) + w / (3.0 + rm); r[rb == 1] = 1e9
        out[pos:pos + n] = r; pos += n
    return out


def wcomp(rr, cls):
    res = {c: round(float(rr[cls == c].mean()), 4) if (cls == c).any() else None for c in W}
    res['wcomp'] = round(sum(W[c] * (res[c] or 0.0) for c in W), 4)
    return res


def boot(a, b, cls, n=2000, seed=20261208):
    rng, d = np.random.default_rng(seed), np.zeros(n)
    for c, wt in W.items():
        idx = np.flatnonzero(cls == c)
        if len(idx):
            d += wt * (a - b)[idx][rng.integers(0, len(idx), (n, len(idx)))].mean(1)
    return {'mean': round(float(d.mean()), 4), 'lo95': round(float(np.percentile(d, 2.5)), 4), 'hi95': round(float(np.percentile(d, 97.5)), 4)}


def main():
    e5, dump, threads, out = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
    t0 = time.monotonic()
    r3 = [f for f in sorted(e5.glob('r3_p0[0-7].parquet'))]; fr = sorted(e5.glob('FRESHDEV_panels_FRESHDEV_p[0-1].parquet'))
    allf = panel_features(pl.read_parquet_schema(r3[0]))
    ds = pl.read_parquet_schema(dump); dname = {c: c for c in allf if c in ds}
    if 'pop' in allf and 'pop' not in ds and 'pop_e1' in ds:
        dname['pop'] = 'pop_e1'
    missing = [c for c in allf if c not in dname]
    dd = pl.read_parquet(dump, columns=sorted(set(dname.values())))
    pv = pl.read_parquet(r3[0], columns=allf + ['cohort']).filter(pl.col('cohort') == 'R3DEV')
    degenerate = []
    for c, dc in dname.items():
        a = dd[dc].cast(pl.Float64).drop_nulls().to_numpy(); b = pv[c].cast(pl.Float64).drop_nulls().to_numpy()
        if len(a) and len(b) and np.percentile(a, 10) == np.percentile(a, 90) and np.percentile(b, 10) != np.percentile(b, 90):
            degenerate.append(c)
    safe = [c for c in allf if c in dname and c not in degenerate]
    safe_z = [c for c in safe if not c.startswith('_s')]
    tr = load(r3, ['R3TRAIN'], allf); dv = load(r3, ['R3DEV'], allf); fh = load(fr, ['FRESHDEV'], allf)
    ktr, kdv, kfh = (set(x['key'].unique().to_list()) for x in (tr, dv, fh))
    res = dict(k=K, features_all=len(allf), missing_in_dump=missing, degenerate_in_dump=degenerate, safe=len(safe), safe_z=len(safe_z),
               identity_overlap=dict(train_dev=len(ktr & kdv), train_fresh=len(ktr & kfh), dev_fresh=len(kdv & kfh),
                                     train=len(ktr), dev=len(kdv), fresh=len(kfh)), arms={})
    print(json.dumps({k: v for k, v in res.items() if k != 'arms'}), flush=True)
    for arm, feats, k in (('ALL_top100', allf, K), ('SAFE_top100', safe, K), ('SAFE_Z_top100', safe_z, K), ('SAFE_full', safe, 0)):
        Xt, yt, gt, _, _ = arrays(tr, feats, k); Xd, yd, gd, cd, bd = arrays(dv, feats, k); Xf, yf, gf, cf, bf = arrays(fh, feats, k)
        m = lgb.LGBMRanker(objective='lambdarank', n_estimators=3000, learning_rate=0.04, num_leaves=31, max_depth=7, min_child_samples=40,
                           subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=2.0, lambdarank_truncation_level=k or 100,
                           n_jobs=threads, random_state=20261208, verbose=-1)
        m.fit(Xt, yt, group=gt, eval_set=[(Xd, yd)], eval_group=[gd], eval_at=[25],
              callbacks=[lgb.early_stopping(100, first_metric_only=True, verbose=False)])
        sd, sf = m.predict(Xd), m.predict(Xf)
        a = dict(features=len(feats), best_iter=int(m.best_iteration_), train_rows=int(len(yt)),
                 dev=dict(base=wcomp(rr25(bd, yd, gd), cd), model=wcomp(rr25(sd, yd, gd), cd)),
                 fresh=dict(base=wcomp(rr25(bf, yf, gf), cf), model=wcomp(rr25(sf, yf, gf), cf),
                            boot_model_vs_base=boot(rr25(sf, yf, gf), rr25(bf, yf, gf), cf)))
        for w in (0.75, 1.0, 1.5, 3.0):
            a['dev'][f'lock_rrf_{w}'] = wcomp(rr25(lock_rrf(sd, bd, gd, w), yd, gd), cd)
            a['fresh'][f'lock_rrf_{w}'] = wcomp(rr25(lock_rrf(sf, bf, gf, w), yf, gf), cf)
        imp = m.booster_.feature_importance('gain'); imp = imp / max(imp.sum(), 1e-12)
        a['gain_share_missing_in_dump'] = round(float(sum(imp[i] for i, c in enumerate(feats) if c in missing)), 4)
        a['top10_gain'] = [(feats[i], round(float(imp[i]), 4)) for i in np.argsort(-imp)[:10]]
        a['seconds'] = round(time.monotonic() - t0, 1)
        res['arms'][arm] = a
        print(arm, json.dumps(a), flush=True)
    out.write_text(json.dumps(res, indent=2)); print('PARITY_ABLATION_DONE', round(time.monotonic() - t0, 1), flush=True)


if __name__ == '__main__':
    main()
