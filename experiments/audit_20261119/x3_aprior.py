"""X3 APRIOR (pre-registered 22-11; chapter 80 §4): adduct-pattern likelihood P(A|s) as a Bayesian factor on top of V9.
Fold-safe: trained on train.parquet structures OUTSIDE the evaluated (DEV/HOLDOUT) identities; evaluated on NP DEV panels with
w cross-fitted on two DEV halves. Attribution: Claude (Opus 5.5), 22-11. No pandas.
"""
from pathlib import Path
import argparse, hashlib, json, sys, time, importlib.util, argparse as _ap
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from rdkit import Chem, RDLogger
from rdkit.Chem import rdFingerprintGenerator
from x_experiments import prepare, summarize
from analyze_v4 import proxies
from analyze_v3 import rr_table

RDLogger.DisableLog('rdApp.*'); GEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
SMARTS = {k: Chem.MolFromSmarts(v) for k, v in {'cooh': 'C(=O)[OH]', 'phenol': 'c[OH]', 'amine_basic': '[NX3;H2,H1,H0;!$(NC=O);!$(N-a)]', 'aromN': 'n',
                                                'sulfonate': 'S(=O)(=O)[OH]', 'phosphate': 'P(=O)[OH]', 'carbonyl': '[CX3]=O', 'ether_O': '[OD2]([#6])[#6]'}.items()}


def feats(smi):
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return None
    b = np.zeros(2048 + len(SMARTS) + 3, np.float32); b[list(GEN.GetFingerprint(m).GetOnBits())] = 1
    for i, p in enumerate(SMARTS.values()):
        b[2048+i] = len(m.GetSubstructMatches(p))
    b[-3] = sum(a.GetSymbol() == 'N' for a in m.GetAtoms()); b[-2] = sum(a.GetSymbol() == 'O' for a in m.GetAtoms()); b[-1] = m.GetNumHeavyAtoms()
    return b


def main():
    ap = argparse.ArgumentParser()
    for n in ('train', 'test', 'assets', 'validation_manifest', 'panels', 'fp', 'rankers', 'pop', 'popfull', 'out'):
        ap.add_argument('--'+n.replace('_', '-'), type=Path, required=True)
    ap.add_argument('--audit-keys-json', required=True); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    # 1. query adducts per DEV group (exact group reproduction as fp_score.py)
    from harness_v4 import build_groups_np
    summ = pl.read_parquet(next(a.panels.rglob('summary_eval.parquet')))
    ns = dict(summ.filter(pl.col('cond') == 'clean').group_by('mid').agg(pl.col('n_spectra').first()).iter_rows())
    args = _ap.Namespace(train=a.train, test=a.test, validation_manifest=a.validation_manifest, audit_keys_json=a.audit_keys_json, part='eval', assets=a.assets, n_override=ns)
    G = build_groups_np(args); meta = G['meta']; evaluated = G['evaluated']
    add_of = dict(meta.select('row_id', 'adduct').iter_rows())
    qadd = {g['mid']: sorted({add_of[r] for r in g['rows'] if r in add_of}) for g in G['groups']}
    # 2. APRIOR model on structures outside the evaluated identities
    tr = meta.filter(~pl.col('inchikey14').is_in(list(evaluated))).group_by('inchikey14').agg(pl.col('normalized_smiles').first(), pl.col('adduct').unique())
    top = meta.filter(~pl.col('inchikey14').is_in(list(evaluated)))['adduct'].value_counts().sort('count', descending=True).head(6)['adduct'].to_list()
    tr = tr.sample(min(60000, tr.height), seed=17)
    X, keep = [], []
    for i, s in enumerate(tr['normalized_smiles'].to_list()):
        f = feats(s)
        if f is not None:
            X.append(f); keep.append(i)
    X = np.stack(X); tr = tr[keep]; models = {}
    for ad in top:
        y = np.array([ad in (x or []) for x in tr['adduct'].to_list()], np.int32)
        if 50 < y.sum() < len(y)-50:
            models[ad] = lgb.train({'objective': 'binary', 'learning_rate': .05, 'num_leaves': 63, 'min_data_in_leaf': 40, 'feature_fraction': .5, 'verbose': -1, 'seed': 17},
                                   lgb.Dataset(X, y), num_boost_round=300)
    log(stage='aprior_trained', structures=tr.height, adducts=list(models))
    # 3. DEV panels: V9 base + candidate adduct likelihood
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ev, _ = prepare(a.panels, a.fp, a.rankers, pop)
    smi = dict(pl.read_parquet(a.popfull, columns=['inchikey14', 'smiles']).drop_nulls().unique('inchikey14').iter_rows())
    keys = ev['cand_key'].unique().to_list(); P = {}
    batch = [(k, feats(smi[k])) for k in keys if k in smi]; batch = [(k, f) for k, f in batch if f is not None]
    if batch:
        Xc = np.stack([f for _, f in batch])
        preds = {ad: m.predict(Xc) for ad, m in models.items()}
        for i, (k, _) in enumerate(batch):
            P[k] = {ad: float(preds[ad][i]) for ad in models}
    def logA(mid, key):
        p = P.get(key)
        if p is None:
            return 0.
        return float(sum(np.log(max(p[ad], 1e-4)) for ad in qadd.get(mid, []) if ad in p))
    ev = ev.with_columns(pl.struct(['mid', 'cand_key']).map_elements(lambda r: logA(r['mid'], r['cand_key']), return_dtype=pl.Float64).alias('logA'))
    ev = ev.with_columns(((pl.col('logA')-pl.col('logA').mean().over('gid'))/(pl.col('logA').std(ddof=0).over('gid')+1e-9)).alias('z_logA'))
    half = {k: int(hashlib.sha256(k.encode()).hexdigest(), 16) % 2 for k in ev['key'].unique().to_list()}
    ev = ev.with_columns(pl.col('key').replace_strict(half, default=0).alias('half'))
    grid = [.05, .1, .2, .4]; chosen = {}; parts = []
    for h in (0, 1):
        trh = ev.filter(pl.col('half') == h)
        best = max(grid, key=lambda w: np.mean(list(proxies(rr_table(trh, pl.col('v9')+w*pl.col('z_logA')), 'DEV', 'clean').values())))
        chosen[f'w_chosen_on_half{h}'] = best; parts.append(rr_table(ev.filter(pl.col('half') == 1-h), pl.col('v9')+best*pl.col('z_logA')))
    res = {**chosen, **summarize(pl.concat(parts), rr_table(ev, pl.col('v9')))}
    rep = {'population': 'harness v4 NP DEV', 'aprior_adducts': list(models), 'candidate_coverage': len(P)/max(1, len(keys)),
           'query_adduct_coverage': float(np.mean([bool(v) for v in qadd.values()])), 'X3': res, 'seconds': round(time.monotonic()-t0),
           'attribution': 'Claude (Opus 5.5), pre-registered 22-11 (chapter 80 §4)', 'pandas_imported': 'pandas' in sys.modules}
    (a.out/'x3_aprior.json').write_text(json.dumps(rep, indent=1, default=float)); print(json.dumps({'adopt': res['adopt'], 'gain': res['gain_min_proxy']}, default=float))


if __name__ == '__main__':
    main()
