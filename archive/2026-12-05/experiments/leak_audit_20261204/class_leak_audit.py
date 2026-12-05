#!/usr/bin/env python3
"""Class-leakage audit of our production rankers (Claude, 04-12; owner: "we need to avoid the class leakage").

Question (from a public post): if the source of the true answer (library catalogue vs pool-only PubChem/expansion) is constant
within a simulated class, then source-coupled features act as a class label, and a ranker learns "promote pool candidates when
the library match is weak". Did our class-mixed rankers (PROD R+fp, H2e E_bal/E_spec, H2g R4 bal/spec) learn that?

On the ranker TRAIN panels (t2u-train p0-p2) and the eval panels (t2u-panels p0-p1), clean condition:
  1. per class: share of groups with the truth in the candidates, distribution of truth_src, and truth vs decoy rates of the
     source-coupled columns (pubchem, expansion, coconut, library == 0, dmax == 0);
  2. a provenance-only rule per class (no spectrum evidence beyond the library hit): pool candidates first when the group's max
     dmax < 0.5, else by dmax; MRR@25 vs random;
  3. which source-coupled features are in each production ranker's features.json, and their share of total LightGBM gain.
Colab CPU, read-only.
"""
import os, sys, json, subprocess, time
from pathlib import Path
T0 = time.monotonic(); W = Path('/content/cleak'); W.mkdir(exist_ok=True)
log = lambda **k: print(json.dumps({**k, 't': round(time.monotonic()-T0, 1)}, default=str), flush=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars', 'pyarrow', 'kaggle==2.2.5', 'lightgbm'], check=True)
os.environ['KAGGLE_API_TOKEN'] = (Path.home()/'.kaggle/access_token').read_text().strip()
import numpy as np, polars as pl, lightgbm as lgb
from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi(); api.authenticate()
K = ['casmi26-t2u-train-p0', 'casmi26-t2u-train-p1', 'casmi26-t2u-train-p2', 'casmi26-t2u-panels-p0', 'casmi26-t2u-panels-p1',
     'casmi26-h2g-regularized-ranker', 'casmi26-h2e-rkfix', 'casmi26-audit-v4-analysis']
for k in K:
    d = W/k
    if not d.exists():
        d.mkdir(); api.kernels_output(f'develuse/{k}', path=str(d), force=True, quiet=True)
        log(stage='downloaded', k=k, files=sum(1 for _ in d.rglob('*')))
SRC = ['pubchem', 'expansion', 'coconut']


def load(names, split):
    fr = []
    for n in names:
        for f in sorted((W/n).rglob('panels/*.parquet')):
            try:
                x = pl.read_parquet(f)
            except Exception:
                continue
            if 'split' in x.columns:
                x = x.filter(pl.col('split') == split)
            fr.append(x)
    return pl.concat(fr, how='diagonal_relaxed') if fr else None


H = np.concatenate([[0.0], np.cumsum(1.0/np.arange(1, 26))])
rep = {}
for tag, names, split in (('TRAIN', K[:3], 'TRAIN'), ('EVAL', K[3:5], 'DEV')):
    t = load(names, split)
    if t is None or not t.height:
        log(stage='no_panels', tag=tag); continue
    if 'cond' in t.columns:
        t = t.filter(pl.col('cond') == 'clean')
    if 'variant' in t.columns:
        t = t.filter(pl.col('variant') == t['variant'][0])
    gid = ['mid', 'cls'] + [c for c in ('draw', 'lib') if c in t.columns]
    log(stage='panel', tag=tag, rows=t.height, cols=[c for c in t.columns if c in SRC + ['library', 'dmax', 'truth_src', 'label', 'cls', 'pc_pop', 'pop']])
    out = {}
    for cls in sorted(t['cls'].unique().to_list()):
        x = t.filter(pl.col('cls') == cls)
        g = x.group_by(gid).agg(pl.col('label').any().alias('has'), pl.col('truth_src').first().alias('src') if 'truth_src' in x.columns else pl.lit(None).alias('src'))
        tr = x.filter(pl.col('label')); de = x.filter(~pl.col('label'))
        rates = {}
        for c in SRC + ['library0', 'dmax0']:
            col = (pl.col('library') == 0) if c == 'library0' else (pl.col('dmax') == 0) if c == 'dmax0' else pl.col(c).cast(pl.Boolean)
            if c in x.columns or c in ('library0', 'dmax0') and ('library' if c == 'library0' else 'dmax') in x.columns:
                rates[c] = {'truth': round(float(tr.select(col.cast(pl.Float64).mean()).item() or 0), 3), 'decoy': round(float(de.select(col.cast(pl.Float64).mean()).item() or 0), 3)}
        # provenance-only rule: pool-first when weak library evidence, else by dmax
        pool = (pl.col('pubchem').cast(pl.Boolean) | pl.col('expansion').cast(pl.Boolean)) if {'pubchem', 'expansion'} <= set(x.columns) else pl.lit(False)
        y = x.with_columns(pool.cast(pl.Float64).alias('_pool'), pl.col('dmax').max().over(gid).alias('_gmax'))
        y = y.with_columns(pl.when(pl.col('_gmax') < 0.5).then(pl.col('_pool') + 0.001*pl.col('dmax')).otherwise(pl.col('dmax')).alias('_s'))
        rr = []; rnd = []
        for _, grp in y.group_by(gid):
            if not grp['label'].any():
                rr.append(0.0); rnd.append(0.0); continue
            s = grp['_s'].to_numpy(); lab = grp['label'].to_numpy(); ts = s[lab].max()
            better = int((s > ts).sum()); ties = int((s == ts).sum())   # expected rank with random tie-break
            ranks = np.arange(better+1, better+ties+1); rr.append(float(np.mean([1/r if r <= 25 else 0 for r in ranks])))
            n = len(s); rnd.append(H[min(n, 25)]/n)
        out[cls] = {'groups': g.height, 'truth_in_cands': round(float(g['has'].mean()), 3),
                    'truth_src': dict(g.group_by('src').len().iter_rows()) if 'src' in g.columns else None,
                    'rates': rates, 'provenance_rule_mrr25': round(float(np.mean(rr)), 4), 'random_mrr25': round(float(np.mean(rnd)), 4)}
        log(stage='class', tag=tag, cls=cls, **out[cls])
    rep[tag] = out

# rankers: source-coupled features and their gain share
srcfeat = lambda f: any(s in f for s in ('pubchem', 'expansion', 'coconut', 'pc_', 'pop', 'library', 'log_candidate_count', 'source', 'src', 't2'))
rk = {}
for fj in sorted(W.rglob('features.json')):
    feats = json.loads(fj.read_text()); models = sorted(fj.parent.glob('classmixed_ranker_seed*.txt'))
    gain = np.zeros(len(feats))
    for m in models:
        b = lgb.Booster(model_file=str(m)); gi = b.feature_importance('gain'); names = b.feature_name()
        for i, nme in enumerate(names):
            if nme in feats: gain[feats.index(nme)] += gi[i]
    tot = gain.sum() or 1.0
    sf = {f: round(float(gain[i]/tot), 4) for i, f in enumerate(feats) if srcfeat(f)}
    rk[str(fj.parent.relative_to(W))] = {'n_features': len(feats), 'source_coupled': sf, 'source_gain_share': round(float(sum(sf.values())), 4),
                                         'top5': sorted(((f, round(float(gain[i]/tot), 3)) for i, f in enumerate(feats)), key=lambda x: -x[1])[:5]}
    log(stage='ranker', ranker=str(fj.parent.relative_to(W)), **rk[str(fj.parent.relative_to(W))])
(W/'class_leak_audit.json').write_text(json.dumps({'panels': rep, 'rankers': rk}, indent=1, default=str)); log(stage='done')
