"""v2 copy of experiments/ultrams_v39z_20261206/src/ums_pool_test.py (sha 086f65e8); only change: EMB from UMS_EMB_DIR, and the head
file may be a v2 ft_epXX.pt (its "head" entry is used). UltraMS U-head on the CAS9 pool harness (Claude 06-12; experiments/ultrams_v39z_20261206/PREREGISTRATION.md, primary gate =
the harness's CAS9 pool gate applied to U). CAS9-base arms run through cas9_pool_test.py's own functions unchanged
(CAS9_EVAL_CKPT = cas9_30M_ep80). U query vectors: row-aligned frozen UltraMS embeddings + the harness's META rule -> U-head (fp32);
weights log1p(n_peaks) with n_peaks = UltraMS-prepared peak count (<= 150); package-rejected spectra are left out.
Writes only to OUTDIR. Usage: CUDA_VISIBLE_DEVICES=g python ums_pool_test.py OUTDIR HEAD.pt"""
import json, os, sys
from pathlib import Path
os.environ['CAS9_EVAL_CKPT'] = '/home/knight2/casmi26/runs/cas9_30M_ep80/out/cas9.pt'
HERE = Path(__file__).resolve().parent
OUT, HEAD = Path(sys.argv[1]), sys.argv[2]; OUT.mkdir(parents=True, exist_ok=True); sys.argv = sys.argv[:1]
sys.path.insert(0, '/mnt/pmem1/casmi26/src'); sys.path.insert(0, str(HERE)); sys.path.insert(1, '/media/knight2/claude-data/knight1/casmi26_ultrams/src')   # v2: ums_head_model lives in v1's src
import cas9_pool_test as PT
from ums_head_model import make_uhead
import numpy as np, polars as pl, pyarrow.parquet as pq, torch
from multiprocessing import Pool
torch.backends.cuda.matmul.allow_tf32 = False
EMB = Path(os.environ.get('UMS_EMB_DIR', '/media/knight2/claude-data/knight1/casmi26_ultrams/emb'))   # v2: fine-tuned table
Eall = np.concatenate([np.load(EMB / 'E_0_1480000.npy', mmap_mode='r'), np.load(EMB / 'E_1480000_2539608.npy', mmap_mode='r')])
OKall = np.concatenate([np.load(EMB / 'OK_0_1480000.npy'), np.load(EMB / 'OK_1480000_2539608.npy')])
head = make_uhead(PT.META_DIM, PT.MOL_DIM, PT.NBITS_R2, PT.ResBlock).to(PT.DEV)
_sd = torch.load(HEAD, map_location='cpu', weights_only=True); _sd = _sd['head'] if 'head' in _sd else _sd
head.load_state_dict(_sd); head.eval()
DEV = PT.DEV


def query_arrays_u(gfiles):
    groups_ = {}
    for f in gfiles:
        for r in pl.read_parquet(Path(PT.SRC) / f).to_dicts():
            groups_[str(r['mid'])] = (r['key'], [int(x) for x in r['rows']])
    want = np.array(sorted({r for _, rs in groups_.values() for r in rs})); pf = pq.ParquetFile(PT.TRAIN_PQ)
    cols = ['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'ionization_mode', 'adduct'] + (['collision_energy_ev'] if PT.has_ce else [])
    parts, off = [], 0
    for b in pf.iter_batches(batch_size=65536, columns=cols):
        lo_, hi_ = np.searchsorted(want, off), np.searchsorted(want, off + len(b))
        if hi_ > lo_:
            parts.append(pl.from_arrow(b.take(want[lo_:hi_] - off)).with_columns(pl.Series('row', want[lo_:hi_])))
        off += len(b)
    d = pl.concat(parts)
    if PT.has_ce and isinstance(d.schema['collision_energy_ev'], (pl.List, pl.Array)):
        d = d.with_columns(pl.col('collision_energy_ev').list.mean())
    n = d.height; Pq = d['precursor_mz'].to_numpy().astype(np.float32)
    pol = (d['ionization_mode'].cast(pl.String).str.to_lowercase() == 'positive').to_numpy().astype(np.float32) * 2 - 1
    ce = d['collision_energy_ev'].cast(pl.Float64, strict=False).to_numpy() if PT.has_ce else np.full(n, np.nan)
    ad_ = np.zeros((n, len(PT.adducts) + 1), np.float32); ad_[np.arange(n), [PT.ad_index.get(x, len(PT.adducts)) for x in d['adduct'].to_list()]] = 1.0
    Xq = np.c_[Pq / 1000., pol, np.nan_to_num(ce / 100.), np.isnan(ce).astype(np.float32), ad_].astype(np.float32)
    assert Xq.shape[1] == PT.META_DIM
    rows_d = d['row'].to_numpy(); okq = OKall[rows_d]
    npk = np.array([min(150, int(((lambda a, b: (np.isfinite(a) & np.isfinite(b) & (a > 0)).sum())(np.asarray(m if m is not None else [], float), np.asarray(i if i is not None else [], float)))))
                    for m, i in zip(d['ms2_mzs'].to_list(), d['ms2_normalized_intensities'].to_list())], np.float32)
    Z = []
    with torch.inference_mode():
        for s in range(0, n, 4096):
            Z.append(head.encode_uspec(torch.from_numpy(np.asarray(Eall[rows_d[s:s + 4096]], np.float32)).to(DEV), torch.from_numpy(Xq[s:s + 4096]).to(DEV)).cpu().numpy())
    Z = np.concatenate(Z); pos = {int(r): i for i, r in enumerate(rows_d.tolist())}; out = {}; skipped = 0
    for mid, (key, rs) in groups_.items():
        ii = [pos[r] for r in rs if okq[pos[r]]]; skipped += len(rs) - len(ii)
        if ii:
            w = np.log1p(np.maximum(npk[ii], 1.)); w = w / w.sum(); out[mid] = (Z[ii], w)
    print(json.dumps({'stage': 'u_queries', 'groups': len(groups_), 'with_vectors': len(out), 'spectra_skipped': skipped}), flush=True)
    return out


def mol_emb_u(smis):
    with Pool(48) as pool:
        res = pool.map(PT.BPI.feats, [smis[i:i + 2000] for i in range(0, len(smis), 2000)])
    r2 = np.concatenate([r[2] for r in res]); r3 = np.concatenate([r[3] for r in res]); mc = np.concatenate([r[4] for r in res]); de = np.concatenate([r[5] for r in res]).astype(np.float32)
    E = []
    with torch.inference_mode():
        for s in range(0, len(smis), 4096):
            x = torch.cat([PT.unpack_gpu(torch.from_numpy(r2[s:s + 4096]).to(DEV), PT.NBITS_R2), PT.unpack_gpu(torch.from_numpy(r3[s:s + 4096]).to(DEV), PT.NBITS_R3),
                           PT.unpack_gpu(torch.from_numpy(mc[s:s + 4096]).to(DEV), PT.NBITS_MACCS), torch.from_numpy(de[s:s + 4096]).to(DEV)], 1)
            E.append(head.encode_mol(x).cpu().numpy())
    return dict(zip(smis, np.concatenate(E)))


def main():
    import lightgbm as lgb
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog('rdApp.*'); rng = np.random.default_rng(20261130); res = {}; L = PT.L
    pools = {n: pl.read_parquet(L / pd / 'topk.parquet').filter(pl.col('src') == 1).with_columns(pl.col('mid').cast(pl.Utf8)) for n, _, pd in PT.SETS}
    allsmi = sorted(set().union(*[set(p['smiles'].to_list()) for p in pools.values()]))
    emb = PT.mol_emb(allsmi); embu = mol_emb_u(allsmi); print(json.dumps({'stage': 'mol_emb', 'n': len(emb)}), flush=True)
    with Pool(48, initializer=PT.Q._winit) as pool:
        bits = dict(zip(allsmi, [x for part in pool.map(PT.Q.onbits, [allsmi[i:i + 2000] for i in range(0, len(allsmi), 2000)]) for x in part]))
    prm = dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[25], learning_rate=.05, num_leaves=15, min_data_in_leaf=50,
               bagging_fraction=.8, bagging_freq=1, seed=7, verbose=-1, num_threads=16, max_bin=1023, lambdarank_truncation_level=30)
    for name, gfiles, pdir in PT.SETS:
        nq = pl.read_parquet(L / pdir / 'per_query.parquet').height
        import argparse
        qa = argparse.Namespace(v6=Path('/home/knight2/casmi26/runs/fpnet_v7/out'), train=Path(PT.TRAIN_PQ), fpnet_src=Path(PT.SRC), groups=[Path(PT.SRC) / g for g in gfiles])
        v7 = PT.Q.query_fps(qa); qz = PT.query_arrays(gfiles); qu = query_arrays_u(gfiles)
        tm = {mid: (lambda m: ExactMolWt(m) if m is not None else np.nan)(Chem.MolFromSmiles(t)) for mid, (_, t, _) in v7.items()}
        P = pools[name].filter(pl.col('mid').is_in([m for m in v7 if m in qz])).sort('mid', 'rank')   # the harness's query set, unchanged
        g = P['mid'].to_numpy(); y = P['is_truth'].cast(pl.Int8).to_numpy().astype(float); sm = P['smiles'].to_list(); qs = np.unique(g)
        qm = np.array([tm.get(q, np.nan) for q in qs]); swap = {}
        for i, q in enumerate(qs):
            dd = np.abs(qm - qm[i]); dd[i] = np.inf; dd[np.isnan(dd)] = np.inf; swap[q] = qs[int(np.argmin(dd))]
        raw = np.zeros(len(sm)); c9 = np.zeros(len(sm)); c9s = np.zeros(len(sm)); u = np.zeros(len(sm)); us = np.zeros(len(sm))
        for j, (q, s_) in enumerate(zip(g, sm)):
            b = np.asarray(bits[s_], np.int64); p = v7[q][2]; it = p[b].sum() if len(b) else 0.; raw[j] = it / (p.sum() + len(b) - it + 1e-6)
            e = emb[s_]; Zq, w = qz[q]; c9[j] = float(w @ (Zq @ e)); Zs, ws = qz[swap[q]]; c9s[j] = float(ws @ (Zs @ e))
            eu = embu[s_]
            if q in qu:
                Zu, wu = qu[q]; u[j] = float(wu @ (Zu @ eu))
            if swap[q] in qu:
                Zus, wus = qu[swap[q]]; us[j] = float(wus @ (Zus @ eu))
        S = {'RAW': raw, 'CAS9': c9, 'U': u, 'U_SW': us}
        def zr(v):
            z = np.zeros(len(v)); rk = np.zeros(len(v))
            for q in qs:
                i = np.flatnonzero(g == q); x = v[i]; z[i] = (x - x.mean()) / (x.std() + 1e-9); rk[i] = np.argsort(np.argsort(-x)) + 1
            return z, rk
        zR, rR = zr(raw); zC, rC = zr(c9); zU, rU = zr(u); zUs, rUs = zr(us)
        fold = dict(zip(qs, rng.permutation(len(qs)) % 5)); fq = np.array([fold[q] for q in g])
        X = {'LR_A0': np.c_[raw, zR, rR], 'LR_A3': np.c_[raw, zR, rR, c9, zC, rC], 'LR_AU': np.c_[raw, zR, rR, u, zU, rU],
             'LR_AU_SW': np.c_[raw, zR, rR, us, zUs, rUs], 'LR_A3U': np.c_[raw, zR, rR, c9, zC, rC, u, zU, rU]}
        for an, Xa in X.items():
            s = np.zeros(len(sm))
            for k in range(5):
                tr = fq != k; o = np.argsort(g[tr], kind='stable'); _, cnt = np.unique(g[tr][o], return_counts=True)
                s[fq == k] = lgb.train(prm, lgb.Dataset(Xa[tr][o], y[tr][o], group=cnt), num_boost_round=300).predict(Xa[fq == k])
            S[an] = s
        np.savez_compressed(OUT / f'ums_pool_feats_{name}.npz', g=g, y=y, qs=qs, nq=nq, raw=raw, c9=c9, u=u, us=us, swap_q=np.array([swap[q] for q in qs]), smiles=np.array(sm))
        V = {an: PT.mrr_vec(s, y, g, qs) for an, s in S.items()}
        du = PT.boot(V['LR_AU'] - V['LR_A0'], nq, rng); dus = PT.boot(V['LR_AU_SW'] - V['LR_A0'], nq, rng)
        res[name] = {'queries': nq, 'scored_queries': int(len(qs)), 'queries_with_u': int(sum(q in qu for q in qs)), 'mrr25': {an: float(v.sum() / nq) for an, v in V.items()},
                     'LR_AU_minus_A0': du, 'swapped_LR_AU_minus_A0': dus, 'swapped_share': float(dus['delta'] / du['delta']) if abs(du['delta']) > 1e-9 else None,
                     'LR_A3U_minus_A3': PT.boot(V['LR_A3U'] - V['LR_A3'], nq, rng), 'LR_A3_minus_A0': PT.boot(V['LR_A3'] - V['LR_A0'], nq, rng),
                     'U_minus_RAW': PT.boot(V['U'] - V['RAW'], nq, rng), 'U_minus_CAS9': PT.boot(V['U'] - V['CAS9'], nq, rng)}
        print(json.dumps({name: res[name]}), flush=True)
    sets = ('FRESHDEV', 'NP-DEV', 'BLIND')
    good = sum(res[s]['LR_AU_minus_A0']['delta'] >= .005 and res[s]['LR_AU_minus_A0']['lo90'] > 0 for s in sets) >= 2
    bad = any(res[s]['LR_AU_minus_A0']['delta'] < -.005 for s in sets)
    spectral = all(res[s]['swapped_share'] is None or res[s]['swapped_share'] <= .5 for s in sets if res[s]['LR_AU_minus_A0']['delta'] > 0)
    dec = {'primary_LR_AU': bool(good and not bad and spectral), 'good_2of3': bool(good), 'no_set_below': bool(not bad), 'spectral_control_passed': bool(spectral)}
    (OUT / 'ums_pool_test.json').write_text(json.dumps({'head': HEAD, 'cas9_ckpt': PT.CKPT, 'results': res, 'gate': dec}, indent=1)); print(json.dumps({'gate': dec}), flush=True)


if __name__ == '__main__':
    main()
