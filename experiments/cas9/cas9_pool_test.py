"""CAS9 on PubChem pools (Claude 29-11; AUDIT pre-registration #1b): the production-like test that the blind isomer test cannot
replace (V26f lesson).
Pools: the PubChem rows (src == 1) of the L350-F prefilter top-300, the same pools as interaction_test.py and lwft_pool_test.py:
FRESHDEV 297, NP-DEV 324, BLIND 2,000 fpval. Fold safety: CAS9 never trained on the 3,110 excluded identities or the fpval cohort.
Arms, all against RAW (v7 probability-Tanimoto), MRR@25 with all queries in the denominator:
  CAS9      : sum over the query's spectra of w * cos(z_spec, z_mol), with w = log1p(n_peaks) normalised (as in tri_rr)
  LR_A3-A0  : LambdaRank on (RAW, z, rank) vs the same plus (CAS9, z, rank), 5-fold by query
  swapped   : the CAS9 query embedding is taken from the query with the nearest truth mass (another identity)
Query spectra are prepared exactly like the CAS9 training rows: cas9_pilot peaks_of, the META rule and the CE cast.
Molecule vectors come from build_pc_index.feats, the same generators and descriptor scaling as the CAS9 cache.
Gate (pre-registered): LR_A3 - A0 >= +0.005 with lo90 > 0 on two of the three sets, no set below -0.005, and swapped share <= 0.5.
Usage: CUDA_VISIBLE_DEVICES=1 CAS9_SIZE=30M CAS9_TAG=_pooltest P57T_INIT=... python3 -u cas9_pool_test.py"""
import argparse, json, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import torch

SRC = '/mnt/pmem1/casmi26/src'
_s = Path(SRC, 'cas9_pilot.py').read_text(); _cut = _s.rfind('\n# ====', 0, _s.index('# TRAIN 1: Pad 7a'))
exec(compile(_s[:_cut], 'cas9_prefix', 'exec'))
sys.path.insert(0, SRC)
import q350_test as Q
import build_pc_index as BPI
L = Path('/mnt/pmem1/casmi26/runs/L350F')   # same pools and helpers as interaction_test.py (copied: that module asserts no pandas at import)
SETS = [('FRESHDEV', ['groups_eval0.parquet', 'groups_eval1.parquet'], 'prefilter'), ('NP-DEV', ['groups_npdev.parquet'], 'prefilter_npdev'),
        ('BLIND', ['groups_blind.parquet'], 'prefilter_blind')]


def mrr_vec(s, y, g, qs):
    out = np.zeros(len(qs))
    for k, q in enumerate(qs):
        i = np.flatnonzero(g == q)
        if y[i].sum() == 0:
            continue
        o = i[np.argsort(-s[i], kind='stable')]; rk = int(np.flatnonzero(y[o] == 1)[0]) + 1; out[k] = 1 / rk if rk <= 25 else 0.
    return out


def boot(d, nq, rng):
    b = [rng.choice(d, len(d)).sum() / nq for _ in range(4000)]
    return {'delta': float(d.sum() / nq), 'lo90': float(np.quantile(b, .05)), 'hi90': float(np.quantile(b, .95))}
CKPT = os.environ.get('CAS9_EVAL_CKPT', '/home/knight2/casmi26/runs/cas9_30M_ep8/out/cas9.pt')
cas = CAS9(META_DIM, CAS9_CFG).to(DEV).eval(); cas.load_state_dict(torch.load(CKPT, map_location='cpu', weights_only=True))


def query_arrays(gfiles):
    groups_ = {}
    for f in gfiles:
        for r in pl.read_parquet(Path(SRC) / f).to_dicts():
            groups_[str(r['mid'])] = (r['key'], [int(x) for x in r['rows']])
    want = np.array(sorted({r for _, rs in groups_.values() for r in rs})); pf = pq.ParquetFile(TRAIN_PQ); cols = ['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'ionization_mode', 'adduct', 'normalized_smiles'] + (['collision_energy_ev'] if has_ce else [])
    parts, off = [], 0
    for b in pf.iter_batches(batch_size=65536, columns=cols):
        lo_, hi_ = np.searchsorted(want, off), np.searchsorted(want, off + len(b))
        if hi_ > lo_:
            parts.append(pl.from_arrow(b.take(want[lo_:hi_] - off)).with_columns(pl.Series('row', want[lo_:hi_])))
        off += len(b)
    d = pl.concat(parts)
    if has_ce and isinstance(d.schema['collision_energy_ev'], (pl.List, pl.Array)):   # identical to the CAS9 prefix (list mean)
        d = d.with_columns(pl.col('collision_energy_ev').list.mean())
    n = d.height; Mq = np.zeros((n, NPEAK), np.float32); Vq = np.zeros_like(Mq); NPq = np.zeros(n, np.float32)
    Pq = d['precursor_mz'].to_numpy().astype(np.float32)
    for i, (mz, it, p) in enumerate(zip(d['ms2_mzs'].to_list(), d['ms2_normalized_intensities'].to_list(), Pq)):
        pm, pv = peaks_of(mz, it, p); Mq[i, :len(pm)] = pm; Vq[i, :len(pv)] = pv; NPq[i] = len(pm)
    pol = (d['ionization_mode'].cast(pl.String).str.to_lowercase() == 'positive').to_numpy().astype(np.float32) * 2 - 1
    ce = d['collision_energy_ev'].cast(pl.Float64, strict=False).to_numpy() if has_ce else np.full(n, np.nan)   # identical to the CAS9 META rule
    ad_ = np.zeros((n, len(adducts) + 1), np.float32); ad_[np.arange(n), [ad_index.get(x, len(adducts)) for x in d['adduct'].to_list()]] = 1.0
    Xq = np.c_[Pq / 1000., pol, np.nan_to_num(ce / 100.), np.isnan(ce).astype(np.float32), ad_].astype(np.float32)
    assert Xq.shape[1] == META_DIM
    Z = []
    with torch.inference_mode():
        for s in range(0, n, 512):
            t = [torch.from_numpy(x[s:s + 512]).to(DEV) for x in (Mq, Vq, Xq, Pq)]
            with torch.autocast('cuda', dtype=AMP_DTYPE):
                Z.append(cas.encode_spec(*t).float().cpu().numpy())
    Z = np.concatenate(Z); pos = {int(r): i for i, r in enumerate(d['row'].to_list())}; out = {}
    for mid, (key, rs) in groups_.items():
        ii = [pos[r] for r in rs if NPq[pos[r]] > 0]
        if ii:
            w = np.log1p(np.maximum(NPq[ii], 1.)); w = w / w.sum(); out[mid] = (Z[ii], w)
    return out


def mol_emb(smis):
    with Pool(48) as pool:
        res = pool.map(BPI.feats, [smis[i:i + 2000] for i in range(0, len(smis), 2000)])
    r2 = np.concatenate([r[2] for r in res]); r3 = np.concatenate([r[3] for r in res]); mc = np.concatenate([r[4] for r in res]); de = np.concatenate([r[5] for r in res]).astype(np.float32)
    E = []
    with torch.inference_mode():
        for s in range(0, len(smis), 4096):
            x = torch.cat([unpack_gpu(torch.from_numpy(r2[s:s + 4096]).to(DEV), NBITS_R2), unpack_gpu(torch.from_numpy(r3[s:s + 4096]).to(DEV), NBITS_R3),
                           unpack_gpu(torch.from_numpy(mc[s:s + 4096]).to(DEV), NBITS_MACCS), torch.from_numpy(de[s:s + 4096]).to(DEV)], 1)
            with torch.autocast('cuda', dtype=AMP_DTYPE):
                E.append(cas.encode_mol(x).float().cpu().numpy())
    return dict(zip(smis, np.concatenate(E)))


def main():
    import lightgbm as lgb
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog('rdApp.*'); rng = np.random.default_rng(20261130); res = {}; data = {}
    pools = {n: pl.read_parquet(L / pd / 'topk.parquet').filter(pl.col('src') == 1).with_columns(pl.col('mid').cast(pl.Utf8)) for n, _, pd in SETS}
    allsmi = sorted(set().union(*[set(p['smiles'].to_list()) for p in pools.values()]))
    emb = mol_emb(allsmi); print(json.dumps({'stage': 'mol_emb', 'n': len(emb)}), flush=True)
    with Pool(48, initializer=Q._winit) as pool:
        bits = dict(zip(allsmi, [x for part in pool.map(Q.onbits, [allsmi[i:i + 2000] for i in range(0, len(allsmi), 2000)]) for x in part]))
    for name, gfiles, pdir in SETS:
        nq = pl.read_parquet(L / pdir / 'per_query.parquet').height
        qa = argparse.Namespace(v6=Path('/home/knight2/casmi26/runs/fpnet_v7/out'), train=Path(TRAIN_PQ), fpnet_src=Path(SRC), groups=[Path(SRC) / g for g in gfiles])
        v7 = Q.query_fps(qa); qz = query_arrays(gfiles)
        tm = {mid: (lambda m: ExactMolWt(m) if m is not None else np.nan)(Chem.MolFromSmiles(t)) for mid, (_, t, _) in v7.items()}
        P = pools[name].filter(pl.col('mid').is_in([m for m in v7 if m in qz])).sort('mid', 'rank')
        g = P['mid'].to_numpy(); y = P['is_truth'].cast(pl.Int8).to_numpy().astype(float); sm = P['smiles'].to_list(); qs = np.unique(g)
        qm = np.array([tm.get(q, np.nan) for q in qs]); swap = {}
        for i, q in enumerate(qs):
            dd = np.abs(qm - qm[i]); dd[i] = np.inf; dd[np.isnan(dd)] = np.inf; swap[q] = qs[int(np.argmin(dd))]
        raw = np.zeros(len(sm)); c9 = np.zeros(len(sm)); c9s = np.zeros(len(sm))
        for j, (q, s_) in enumerate(zip(g, sm)):
            b = np.asarray(bits[s_], np.int64); p = v7[q][2]; it = p[b].sum() if len(b) else 0.; raw[j] = it / (p.sum() + len(b) - it + 1e-6)
            e = emb[s_]; Zq, w = qz[q]; c9[j] = float(w @ (Zq @ e)); Zs, ws = qz[swap[q]]; c9s[j] = float(ws @ (Zs @ e))
        S = {'RAW': raw, 'CAS9': c9, 'CAS9_SW': c9s}
        def zr(v):
            z = np.zeros(len(v)); rk = np.zeros(len(v))
            for q in qs:
                i = np.flatnonzero(g == q); x = v[i]; z[i] = (x - x.mean()) / (x.std() + 1e-9); rk[i] = np.argsort(np.argsort(-x)) + 1
            return z, rk
        zR, rR = zr(raw); zC, rC = zr(c9); zS, rS = zr(c9s)
        fold = dict(zip(qs, rng.permutation(len(qs)) % 5)); fq = np.array([fold[q] for q in g])
        prm = dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[25], learning_rate=.05, num_leaves=15, min_data_in_leaf=50,
                   bagging_fraction=.8, bagging_freq=1, seed=7, verbose=-1, num_threads=16, max_bin=1023, lambdarank_truncation_level=30)
        for an, X in (('LR_A0', np.c_[raw, zR, rR]), ('LR_A3', np.c_[raw, zR, rR, c9, zC, rC]), ('LR_A3_SW', np.c_[raw, zR, rR, c9s, zS, rS])):
            s = np.zeros(len(sm))
            for k in range(5):
                tr = fq != k; o = np.argsort(g[tr], kind='stable'); _, cnt = np.unique(g[tr][o], return_counts=True)
                s[fq == k] = lgb.train(prm, lgb.Dataset(X[tr][o], y[tr][o], group=cnt), num_boost_round=300).predict(X[fq == k])
            S[an] = s
        data[name] = dict(X0=np.c_[raw, zR, rR], X3=np.c_[raw, zR, rR, c9, zC, rC], X3s=np.c_[raw, zR, rR, c9s, zS, rS], raw=raw, y=y, g=g, qs=qs, nq=nq)
        np.savez_compressed(L / f'cas9_pool_feats_{name}.npz', **{k: v for k, v in data[name].items() if k != 'nq'}, nq=nq, swap_q=np.array([swap[q] for q in qs]))
        V = {an: mrr_vec(s, y, g, qs) for an, s in S.items()}
        d3 = boot(V['LR_A3'] - V['LR_A0'], nq, rng); d3s = boot(V['LR_A3_SW'] - V['LR_A0'], nq, rng)
        res[name] = {'queries': nq, 'scored_queries': int(len(qs)), 'mrr25': {an: float(v.sum() / nq) for an, v in V.items()},
                     'CAS9_minus_RAW': boot(V['CAS9'] - V['RAW'], nq, rng), 'LR_A3_minus_A0': d3, 'swapped_LR_A3_minus_A0': d3s,
                     'swapped_share': float(d3s['delta'] / d3['delta']) if abs(d3['delta']) > 1e-9 else None}
        print(json.dumps({name: res[name]}), flush=True)
    # transfer (pre-registered 30-11): LambdaRank trained on all BLIND queries, applied unchanged to FRESHDEV and NP-DEV, against RAW
    B = data['BLIND']; o = np.argsort(B['g'], kind='stable'); _, cnt = np.unique(B['g'][o], return_counts=True); tr_res = {}
    mods = {k: lgb.train(prm, lgb.Dataset(B[k][o], B['y'][o], group=cnt), num_boost_round=300) for k in ('X0', 'X3', 'X3s')}
    # #1c (pre-registered 30-11): residual rankers, init_score = z(RAW) (column 1), prediction = trees + z(RAW), ties broken by RAW
    rmods = {k: lgb.train(prm, lgb.Dataset(B[k][o], B['y'][o], group=cnt, init_score=B[k][o][:, 1]), num_boost_round=300) for k in ('X0', 'X3', 'X3s')}
    for name in ('FRESHDEV', 'NP-DEV'):
        Dd = data[name]; Vr = mrr_vec(Dd['raw'], Dd['y'], Dd['g'], Dd['qs']); Vt = {k: mrr_vec(m.predict(Dd[k]), Dd['y'], Dd['g'], Dd['qs']) for k, m in mods.items()}
        Vt.update({f'TB_{k}': mrr_vec(m.predict(Dd[k]) + 1e-9 * Dd['raw'], Dd['y'], Dd['g'], Dd['qs']) for k, m in mods.items()})
        Vt.update({f'R_{k}': mrr_vec(m.predict(Dd[k]) + Dd[k][:, 1] + 1e-9 * Dd['raw'], Dd['y'], Dd['g'], Dd['qs']) for k, m in rmods.items()})
        pr0 = mods['X0'].predict(Dd['X0']); ties = float(np.mean([len(np.unique(pr0[Dd['g'] == q])) < (Dd['g'] == q).sum() for q in Dd['qs']]))
        tr_res[name] = {'mrr25': {'RAW': float(Vr.sum() / Dd['nq']), **{f'T_{k}': float(v.sum() / Dd['nq']) for k, v in Vt.items()}},
                        'T_X3_minus_RAW': boot(Vt['X3'] - Vr, Dd['nq'], rng), 'T_X3_minus_T_X0': boot(Vt['X3'] - Vt['X0'], Dd['nq'], rng),
                        'T_X3s_minus_RAW': boot(Vt['X3s'] - Vr, Dd['nq'], rng), 'share_queries_with_ties_T_X0': ties,
                        'TB_X0_minus_RAW': boot(Vt['TB_X0'] - Vr, Dd['nq'], rng),
                        'R_X0_minus_RAW': boot(Vt['R_X0'] - Vr, Dd['nq'], rng), 'R_X3_minus_RAW': boot(Vt['R_X3'] - Vr, Dd['nq'], rng),
                        'R_X3s_minus_RAW': boot(Vt['R_X3s'] - Vr, Dd['nq'], rng), 'R_X3_minus_R_X0': boot(Vt['R_X3'] - Vt['R_X0'], Dd['nq'], rng)}
        print(json.dumps({'transfer_' + name: tr_res[name]}), flush=True)
    t_good = any(tr_res[n]['T_X3_minus_RAW']['delta'] >= .005 and tr_res[n]['T_X3_minus_RAW']['lo90'] > 0 for n in tr_res)
    t_bad = any(tr_res[n]['T_X3_minus_RAW']['delta'] < -.005 for n in tr_res)
    res['transfer'] = tr_res
    r_good = any(tr_res[n]['R_X3_minus_RAW']['delta'] >= .005 and tr_res[n]['R_X3_minus_RAW']['lo90'] > 0 for n in tr_res)
    r_bad = any(tr_res[n]['R_X3_minus_RAW']['delta'] < -.005 for n in tr_res)
    r_spec = all(tr_res[n]['R_X3s_minus_RAW']['delta'] <= .5 * tr_res[n]['R_X3_minus_RAW']['delta'] for n in tr_res if tr_res[n]['R_X3_minus_RAW']['delta'] > 0)
    good = sum(res[s]['LR_A3_minus_A0']['delta'] >= .005 and res[s]['LR_A3_minus_A0']['lo90'] > 0 for s in ('FRESHDEV', 'NP-DEV', 'BLIND')) >= 2
    bad = any(res[s]['LR_A3_minus_A0']['delta'] < -.005 for s in ('FRESHDEV', 'NP-DEV', 'BLIND'))
    spectral = all(res[s]['swapped_share'] is None or res[s]['swapped_share'] <= .5 for s in ('FRESHDEV', 'NP-DEV', 'BLIND') if res[s]['LR_A3_minus_A0']['delta'] > 0)
    dec = {'LR_A3': bool(good and not bad and spectral), 'spectral_control_passed': bool(spectral), 'transfer_X3_vs_RAW': bool(t_good and not t_bad), 'residual_1c_R_X3_vs_RAW': bool(r_good and not r_bad and r_spec)}
    (L / os.environ.get('CAS9_POOL_OUT', 'cas9_pool_test.json')).write_text(json.dumps({'ckpt': CKPT, 'results': res, 'gate': dec}, indent=1)); print(json.dumps({'gate': dec}), flush=True)


if __name__ == '__main__':
    main()
