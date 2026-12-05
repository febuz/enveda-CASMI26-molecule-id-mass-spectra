"""Lever lab (Claude, 28-11): own rebuilds of the post-processing levers learned from the public-stack ablation, measured on
FRESHDEV with the same class weights and paired bootstrap as the S1 screen. Own code and allowed data only.
Input: dump_S1d_v7_Blend.parquet (per-candidate E5_M1 of the production line = V26e) written by worker_leverlab_dump.py.
Levers (each reorders ranks 2-25 unless stated; weights cross-fitted with a 2-fold split by identity key, never tuned on the
fold that is scored):
  UNIQ   - within one draw (= one simulated test set), a rank-1 structure shared by several queries stays rank 1 only for the
           query with the largest E5 margin; the others swap ranks 1 and 2. Parameter-free.
  NPX    - LightGBM NP-likeness on Morgan-2048 bits: positives COCONUT catalogue + quantized NP library, negatives enveda-180
           structures absent from the NP tables; FRESHDEV/NP-DEV keys excluded from training. score += w * clip(logit p, -3, 3).
  APRIOR - per-adduct LightGBM P(adduct observed | structure) trained on enveda-180 identities (timsTOF, the test instrument),
           FRESHDEV/NP-DEV keys excluded; ll = sum_obs log p + h * sum_absent log(1-p) over the top adducts; score += w * z(ll).
  MASS   - timsTOF-style mass prior: score -= w * ((err - off) / sd)^2, off/sd = median/MAD of precursor_error_ppm per
           instrument from train; |err| clipped at 20 ppm.
Output: runs/leverlab/out/leverlab_report.json with d_lb, lo90, d_class per lever and for the combination.
Gate per lever (pre-registered in AUDIT): d_lb > 0 and lo90 > -0.002; combination d_lb >= +0.003."""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
import numpy as np
import polars as pl
assert 'pandas' not in sys.modules
T0 = time.monotonic(); SEED = 20261128
R = Path('/mnt/pmem1/casmi26'); OUT = R/'runs/leverlab/out'


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}, default=float), flush=True)


def morgan(smiles, n=2048):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*'); g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=n)
    X = np.zeros((len(smiles), n), np.uint8); ok = np.zeros(len(smiles), bool)
    for i, s in enumerate(smiles):
        m = Chem.MolFromSmiles(s) if s else None
        if m is not None:
            X[i, list(g.GetFingerprint(m).GetOnBits())] = 1; ok[i] = True
    return X, ok


def fp_parallel(smiles, workers=48):
    from multiprocessing import Pool
    ch = [smiles[i:i+4000] for i in range(0, len(smiles), 4000)]
    with Pool(workers) as p:
        res = p.map(morgan, ch)
    return np.concatenate([r[0] for r in res]), np.concatenate([r[1] for r in res])


def rr_table(df, col):
    d = df.with_columns(pl.col(col).rank('ordinal', descending=True).over('gid').alias('_r'))
    t = d.filter(pl.col('label')).group_by('gid').agg(pl.col('_r').min())
    g = df.select('gid', 'key', 'cls').unique('gid').join(t, on='gid', how='left')
    g = g.with_columns(pl.when(pl.col('_r') <= 25).then(1.0/pl.col('_r')).otherwise(0.0).fill_null(0.0).alias('rr'))
    return g.group_by('key', 'cls').agg(pl.col('rr').mean())


def boot(c, b, W, n=4000):
    J = b.rename({'rr': 'b'}).join(c.rename({'rr': 'c'}), on=['key', 'cls'], how='full', coalesce=True).fill_null(0.0)
    byc = {k: J.filter(pl.col('cls') == k).select((pl.col('c')-pl.col('b')).alias('d'))['d'].to_numpy() for k in W}
    rng = np.random.default_rng(SEED)
    bt = np.asarray([sum(W[k]*rng.choice(byc[k], len(byc[k])).mean() for k in W if len(byc[k])) for _ in range(n)])
    dc = {k: float(byc[k].mean()) if len(byc[k]) else 0. for k in W}
    return {'d_lb': round(sum(W[k]*dc[k] for k in W), 6), 'lo90': round(float(np.quantile(bt, .05)), 6), 'hi90': round(float(np.quantile(bt, .95)), 6),
            'd_class': {k: round(v, 6) for k, v in dc.items()}, 'wins': int(sum((byc[k] > 1e-12).sum() for k in W)), 'losses': int(sum((byc[k] < -1e-12).sum() for k in W))}


def tail_add(df, base_col, add, w, out_col):
    """Reorder ranks 2-25 by z(base) + w*add; rank 1 stays locked (as in the public levers)."""
    z = (pl.col(base_col)-pl.col(base_col).mean().over('gid'))/(pl.col(base_col).std(ddof=0).over('gid')+1e-9)
    d = df.with_columns(pl.Series('_add', add), pl.col(base_col).rank('ordinal', descending=True).over('gid').alias('_r0'))
    d = d.with_columns((z + w*pl.col('_add')).alias('_s'))
    top = pl.col('_r0') == 1
    return d.with_columns(pl.when(top).then(1e6).otherwise(pl.col('_s')).alias(out_col)).drop('_add', '_r0', '_s')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--workers', type=int, default=48); a = ap.parse_args()
    W = json.loads((OUT/'w_comp.json').read_text())
    df = pl.read_parquet(OUT/'dump_S1d_v7_Blend.parquet').with_columns(pl.col('label').cast(pl.Boolean))
    base = rr_table(df, 'E5_M1'); log(stage='base', rows=df.height, gids=df['gid'].n_unique(), keys=df['key'].n_unique())
    hold = set(json.loads((R/'src/holdout_freshdev_npdev.json').read_text())) | set(df['key'].unique().to_list())
    keys = sorted(df['key'].unique().to_list()); rng = np.random.default_rng(SEED); fold = dict(zip(keys, rng.permutation(len(keys)) % 2))
    df = df.with_columns(pl.col('key').replace_strict(fold, default=0).alias('_fold'))
    cand_smi = df['cand_smiles'].fill_null('').to_list(); uniq_smi = sorted(set(cand_smi))
    Xc, okc = fp_parallel(uniq_smi, a.workers); cidx = {s: i for i, s in enumerate(uniq_smi)}; ci = np.array([cidx[s] for s in cand_smi])
    import lightgbm as lgb
    P = dict(objective='binary', learning_rate=0.05, num_leaves=63, min_data_in_leaf=50, feature_fraction=0.5, bagging_fraction=0.8, bagging_freq=1, seed=7, verbose=-1, num_threads=a.workers)
    tr = pl.scan_parquet('/home/knight2/casmi26/data/train.parquet')
    # NPX
    np_smi = pl.concat([pl.read_parquet(R/'data/ensemble_assets/coconut_catalog.parquet', columns=['smiles', 'raw_key']).rename({'raw_key': 'k'}),
                        pl.read_parquet(next((R/'data/quantized_np').glob('**/meta.parquet')), columns=['smiles', 'ik14']).rename({'ik14': 'k'})]).unique('k')
    npkeys = set(np_smi['k'].to_list())
    e180 = tr.filter(pl.col('ingest_lib') == 'enveda-180').select('inchikey14', 'normalized_smiles').unique('inchikey14').collect()
    neg = e180.filter(~pl.col('inchikey14').is_in(list(npkeys | hold)))
    pos = np_smi.filter(~pl.col('k').is_in(list(hold))).sample(n=min(np_smi.height, 4*neg.height, 400000), seed=SEED)
    Xp, okp = fp_parallel(pos['smiles'].to_list(), a.workers); Xn, okn = fp_parallel(neg['normalized_smiles'].to_list(), a.workers)
    Xnp = np.concatenate([Xp[okp], Xn[okn]]); ynp = np.r_[np.ones(okp.sum()), np.zeros(okn.sum())]
    m_np = lgb.train(P, lgb.Dataset(Xnp, ynp), num_boost_round=300); pnp = m_np.predict(Xc)
    lp = np.clip(np.log(pnp+1e-6)-np.log(1-pnp+1e-6), -3, 3); log(stage='npx_trained', pos=int(okp.sum()), neg=int(okn.sum()))
    npx_add = lp[ci]
    # APRIOR: adducts observed per enveda-180 identity
    top_add = tr.filter(pl.col('ingest_lib') == 'enveda-180').group_by('adduct').len().sort('len', descending=True).head(8).collect()['adduct'].to_list()
    obs = tr.filter((pl.col('ingest_lib') == 'enveda-180') & ~pl.col('inchikey14').is_in(list(hold))).group_by('inchikey14').agg(
        pl.col('normalized_smiles').first(), pl.col('adduct').unique()).collect()
    Xa, oka = fp_parallel(obs['normalized_smiles'].to_list(), a.workers); adl = obs['adduct'].to_list()
    PA = np.zeros((len(uniq_smi), len(top_add)))
    for j, ad in enumerate(top_add):
        y = np.array([ad in (x or []) for x in adl], float)[oka]
        PA[:, j] = lgb.train(P, lgb.Dataset(Xa[oka], y), num_boost_round=200).predict(Xc)
    log(stage='aprior_trained', identities=int(oka.sum()), adducts=top_add)
    G = pl.concat([pl.read_parquet(f) for f in sorted((R/'runs/s1v7/panels').glob('**/groups_eval*.parquet'))]) if list((R/'runs/s1v7/panels').glob('**/groups_eval*.parquet')) else \
        pl.concat([pl.read_parquet(R/f'src/groups_eval{i}.parquet') for i in (0, 1)])
    import pyarrow.parquet as pq
    T = pq.read_table('/home/knight2/casmi26/data/train.parquet', columns=['adduct', 'instrument_type', 'precursor_error_ppm'])
    qa, qi = {}, {}
    for mid, rows in zip(G['mid'].to_list(), G['rows'].to_list()):
        t = T.take(list(rows)); qa[mid] = set(t.column('adduct').to_pylist()); qi[mid] = (t.column('instrument_type').to_pylist() or [None])[0]
    mids = df['mid'].to_list(); ll = np.zeros(df.height)
    for h in (1.0,):
        for r_, (m_, c_) in enumerate(zip(mids, ci)):
            A = qa.get(m_, set()); p = np.clip(PA[c_], 1e-4, 1-1e-4)
            ll[r_] = sum(np.log(p[j]) if ad in A else h*np.log(1-p[j]) for j, ad in enumerate(top_add))
    llz = df.with_columns(pl.Series('_ll', ll)).select(((pl.col('_ll')-pl.col('_ll').mean().over('gid'))/(pl.col('_ll').std(ddof=0).over('gid')+1e-9)).fill_nan(0.)).to_series().to_numpy()
    # MASS prior per instrument
    st = tr.select('instrument_type', 'precursor_error_ppm').drop_nulls().group_by('instrument_type').agg(
        pl.col('precursor_error_ppm').median().alias('off'), (pl.col('precursor_error_ppm')-pl.col('precursor_error_ppm').median()).abs().median().alias('mad')).collect()
    offs = {r['instrument_type']: (r['off'], max(1.4826*r['mad'], 0.5)) for r in st.to_dicts()}
    err = np.clip(df['mass_error_ppm'].fill_null(20.).to_numpy(), -20, 20)
    o_s = np.array([offs.get(qi.get(m_), (0., 3.)) for m_ in mids]); mass_add = -((err-o_s[:, 0])/o_s[:, 1])**2/10.
    log(stage='mass_offsets', timsTOF=offs.get('timsTOF'))
    # UNIQ
    def uniq(d):   # d is the scored frame; its gid->key/cls map is used for the collision groups
        dd = d.with_columns(pl.col('E5_M1').rank('ordinal', descending=True).over('gid').alias('_r'))
        top = dd.filter(pl.col('_r') <= 2).sort('gid', '_r').group_by('gid', maintain_order=True).agg(pl.col('cand_key'), pl.col('E5_M1'), pl.col('draw').first())
        top = top.with_columns(pl.col('cand_key').list.get(0).alias('k1'), (pl.col('E5_M1').list.get(0)-pl.col('E5_M1').list.get(1, null_on_oob=True)).fill_null(9.).alias('mg'))
        top = top.join(d.select('gid', 'key', 'cls').unique('gid'), on='gid', how='left')   # fix 28-11: a FRESHDEV key has one gid per class condition;
        top = top.with_columns(pl.col('mg').rank('ordinal', descending=True).over('draw', 'cls', 'k1').alias('_own'))   # collisions only between different molecules of one simulated test set (draw x class)
        losers = set(top.filter(pl.col('_own') > 1)['gid'].to_list())
        s = dd.with_columns(pl.when(pl.col('gid').is_in(list(losers)) & (pl.col('_r') == 1)).then(pl.col('E5_M1')-1e3).otherwise(pl.col('E5_M1')).alias('UNIQ'))
        return s.drop('_r'), len(losers)
    res = {}
    du, nl = uniq(df); res['UNIQ'] = {**boot(rr_table(du, 'UNIQ'), base, W), 'queries_demoted': nl}
    for name, add, grid in (('NPX', npx_add, (0.1, 0.2, 0.35, 0.5)), ('APRIOR', llz, (0.1, 0.2, 0.35, 0.5)), ('MASS', mass_add, (0.1, 0.2, 0.35, 0.5))):
        # cross-fit: choose w on fold f, score fold 1-f
        parts = []
        for f in (0, 1):
            tr_d, te_d = df.filter(pl.col('_fold') == f), df.filter(pl.col('_fold') != f)
            tr_add, te_add = add[(df['_fold'] == f).to_numpy()], add[(df['_fold'] != f).to_numpy()]
            best = max(grid, key=lambda w: boot(rr_table(tail_add(tr_d, 'E5_M1', tr_add, w, 'S'), 'S'), rr_table(tr_d, 'E5_M1'), W, n=200)['d_lb'])
            parts.append((best, tail_add(te_d, 'E5_M1', te_add, best, 'S')))
        sc = pl.concat([p[1] for p in parts]); res[name] = {**boot(rr_table(sc, 'S'), base, W), 'w_chosen': [p[0] for p in parts]}
        log(stage='lever', lever=name, **res[name])
    log(stage='lever', lever='UNIQ', **res['UNIQ'])
    # combination with each lever's median chosen weight, then UNIQ
    wn = float(np.median(res['NPX']['w_chosen'])); wa = float(np.median(res['APRIOR']['w_chosen'])); wm = float(np.median(res['MASS']['w_chosen']))
    comb = tail_add(df, 'E5_M1', wn*npx_add + wa*llz + wm*mass_add, 1.0, 'C').with_columns(pl.col('C').alias('E5_M1'))
    cu, _ = uniq(comb); res['COMBINED'] = {**boot(rr_table(cu, 'UNIQ'), base, W), 'weights': {'npx': wn, 'aprior': wa, 'mass': wm}, 'note': 'weights = median of cross-fitted choices (mild optimism)'}
    log(stage='lever', lever='COMBINED', **res['COMBINED'])
    (OUT/'leverlab_report.json').write_text(json.dumps({'base_rows': df.height, 'levers': res, 'class_weights': W, 'seconds': round(time.monotonic()-T0)}, indent=1))
    log(stage='done')


if __name__ == '__main__':
    main()
