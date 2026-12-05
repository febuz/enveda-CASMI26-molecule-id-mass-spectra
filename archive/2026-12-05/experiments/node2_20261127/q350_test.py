"""Q350: fingerprint quantisation and compression test for the L350 layer (Claude, 27-11; pre-registered AUDIT 23:50 UTC).
node2, system Python, CPU only (4 BLAS threads, Kaggle-like). Inputs:
  - L350 layer: runs/L350/layer/gen_*.parquet and runs/L350/pubchem_q/pubchem_q_*.parquet;
  - FPNet V6 bundle (~/casmi26/data/v6/out) and fpnet_train.py, the production classes and peaks_of;
  - FRESHDEV query groups (groups_eval{0,1}.parquet: mid -> train.parquet rows, key);
  - train.parquet (~/casmi26/data/train.parquet).
Arms: E (exact Morgan r2/4096, dense), S (the same bits, sparse/lossless; same scores as E, differs in size and speed),
F2048/F1024/F512/F256 (OR-fold i % f; the query is folded by noisy-OR). Score = probability-Tanimoto (driver X7 prefilter on
probs['ens'] = mean of the V6 TF and MLP outputs). Truth inserted into its +-10 ppm window if absent (counted).
Output: runs/L350/Q350_report.json with the pre-registered decision."""
from __future__ import annotations
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[_v] = '4'
import argparse, glob, io, json, resource, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
import pyarrow.parquet as pq
assert 'pandas' not in sys.modules
T0 = time.monotonic(); FOLDS = (2048, 1024, 512, 256); KS = (100, 300, 1000, 3000)


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}, default=float), flush=True)


def _winit():
    global _GEN
    from rdkit import RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*'); _GEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)


def onbits(smiles):
    from rdkit import Chem
    out = []
    for s in smiles:
        m = Chem.MolFromSmiles(s) if s else None
        out.append(np.fromiter(_GEN.GetFingerprint(m).GetOnBits(), dtype=np.uint16) if m is not None else np.zeros(0, np.uint16))
    return out


def dense(bits_list, nb=4096):
    C = np.zeros((len(bits_list), nb), np.float32)
    for i, b in enumerate(bits_list):
        C[i, b] = 1.
    return C


def ptan(C, p):
    inter = C @ p
    return inter/(p.sum()+C.sum(1)-inter+1e-6)


def fold_bits(C, f):
    return C.reshape(C.shape[0], 4096//f, f).max(1)


def fold_prob(p, f):
    return 1.-np.prod(1.-p.reshape(4096//f, f).astype(np.float64), 0).astype(np.float32)


def query_fps(a):
    """FRESHDEV mid -> (truth key, truth SMILES, p_ens 4096) with the production V6 inference (fpnet_train classes, peaks_of, META)."""
    import torch
    sys.path.insert(0, str(a.fpnet_src)); import fpnet_train as FT
    torch.set_num_threads(8)
    groups = {}
    for f in a.groups:
        for r in pl.read_parquet(f).to_dicts():
            groups[r['mid']] = (r['key'], [int(x) for x in r['rows']])
    excl = set(json.loads((a.v6/'fpnet_excluded_identities.json').read_text()))
    keys = {k for k, _ in groups.values()}
    import hashlib as _h   # fold safety: excluded identities, or the fpval validation cohort (sha256(ik14+'fpval')%100<3) that FPNet never trains on
    fpval = {k for k in keys if int.from_bytes(_h.sha256((k+'fpval').encode()).digest()[:8], 'big') % 100 < 3}
    assert keys <= (excl | fpval), f'{len(keys-excl-fpval)} query keys neither excluded nor fpval (not fold-safe)'
    want = sorted({r for _, rs in groups.values() for r in rs}); pos = {r: i for i, r in enumerate(want)}
    pf = pq.ParquetFile(a.train); has_ce = 'collision_energy_ev' in pf.schema_arrow.names
    cols = ['inchikey14', 'normalized_smiles', 'ionization_mode', 'adduct', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities'] + (['collision_energy_ev'] if has_ce else [])
    rows = {}; off = 0; wa = np.array(want)
    for b in pf.iter_batches(batch_size=65536, columns=cols):
        lo, hi = np.searchsorted(wa, off), np.searchsorted(wa, off+len(b))
        if hi > lo:
            t = pl.from_arrow(b.take(wa[lo:hi]-off))
            if has_ce and isinstance(t.schema['collision_energy_ev'], (pl.List, pl.Array)):
                t = t.with_columns(pl.col('collision_energy_ev').list.mean())
            for rid, d in zip(wa[lo:hi], t.to_dicts()):
                rows[int(rid)] = d
        off += len(b)
    assert len(rows) == len(want)
    cfg = json.loads((a.v6/'fpnet_config.json').read_text()); ad = {x: i for i, x in enumerate(cfg['adducts'])}; models = {}
    for fam, cls in (('mlp', FT.MLP), ('tf', FT.PeakTransformer)):
        m = cls(cfg['meta_dim'], **(cfg.get('arch') or {}).get(fam, {})); m.load_state_dict(torch.load(a.v6/f'fpnet_{fam}.pt', map_location='cpu', weights_only=True)); models[fam] = m.eval()
    out = {}
    with torch.inference_mode():
        for mid, (key, rs) in groups.items():
            n = len(rs); M = np.zeros((n, FT.NPEAK), np.float32); V = np.zeros_like(M); P = np.zeros(n, np.float32); X = np.zeros((n, cfg['meta_dim']), np.float32); NP = np.zeros(n, np.float32)
            for i, r in enumerate(rs):
                d = rows[r]; pm, pv = FT.peaks_of(d['ms2_mzs'], d['ms2_normalized_intensities'], d['precursor_mz']); M[i, :len(pm)] = pm; V[i, :len(pv)] = pv; NP[i] = len(pm)
                ce = d.get('collision_energy_ev'); ce = float(ce) if ce is not None and np.isfinite(ce) else np.nan
                P[i] = d['precursor_mz']; X[i, :4] = [P[i]/1000., 1. if str(d['ionization_mode']).lower() == 'positive' else -1., 0. if np.isnan(ce) else ce/100., float(np.isnan(ce))]
                X[i, 4+ad.get(d['adduct'], len(cfg['adducts']))] = 1.
            keep = V.max(1) > 0
            if not keep.any():
                continue
            w = np.log1p(np.maximum(NP[keep], 1.)); w = torch.from_numpy((w/w.sum()).astype(np.float32))[:, None]
            t = [torch.from_numpy(x[keep]) for x in (M, V, X, P)]
            fam = {k: (torch.sigmoid(m(*t))*w).sum(0).numpy() for k, m in models.items()}
            out[mid] = (key, rows[rs[0]]['normalized_smiles'], (0.5*(fam['tf']+fam['mlp'])).astype(np.float32))
    log(stage='query_fps', queries=len(out), spectra=len(want)); return out


def window(R, mass, ppm=10.):
    lo, hi = mass*(1-ppm*1e-6), mass*(1+ppm*1e-6); parts = []
    for b in sorted({int(lo//50*50), int(hi//50*50)}):
        g, pc = R/f'layer/gen_{b:04d}.parquet', R/f'pubchem_q/pubchem_q_{b:04d}.parquet'
        if g.exists():
            parts.append(pl.scan_parquet(g).filter(pl.col('mass').is_between(lo, hi)).select(pl.col('smiles'), pl.col('fp512'), pl.lit('gen').alias('src')).collect())
        if pc.exists():
            parts.append(pl.scan_parquet(pc).filter(pl.col('mono_mass').is_between(lo, hi)).select(pl.col('smiles_rd').alias('smiles'), pl.col('fp512'), pl.lit('pubchem').alias('src')).collect())
    return pl.concat(parts).drop_nulls('smiles') if parts else pl.DataFrame(schema={'smiles': pl.String, 'fp512': pl.Binary, 'src': pl.String})


def boot_diff(x, y, n=2000, seed=20261128):
    d = np.asarray(x, float)-np.asarray(y, float); r = np.random.default_rng(seed); b = d[r.integers(0, len(d), (n, len(d)))].mean(1)
    return {'delta': float(d.mean()), 'lo90': float(np.quantile(b, .05)), 'hi90': float(np.quantile(b, .95))}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--root', type=Path, default=Path('/mnt/pmem0/casmi26'))
    ap.add_argument('--v6', type=Path, default=Path('/home/knight2/casmi26/data/v6/out')); ap.add_argument('--train', type=Path, default=Path('/home/knight2/casmi26/data/train.parquet'))
    ap.add_argument('--fpnet-src', type=Path, default=Path('/mnt/pmem0/casmi26/src')); ap.add_argument('--groups', type=Path, nargs='+', required=True)
    ap.add_argument('--workers', type=int, default=48); ap.add_argument('--sample', type=int, default=1_000_000)
    a = ap.parse_args(); R = a.root/'runs/L350'
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    Q = query_fps(a); per = []; fp512_mismatch = 0; fp512_checked = 0; t_score = {k: [] for k in ('E_dense', 'S_sparse', *[f'F{f}' for f in FOLDS])}
    with Pool(a.workers, initializer=_winit) as pool:
        for qi, (mid, (key, tsmi, p)) in enumerate(Q.items()):
            tm = Chem.MolFromSmiles(tsmi)
            if tm is None:
                continue
            Chem.RemoveStereochemistry(tm); tcan = Chem.MolToSmiles(tm, isomericSmiles=False); mass = ExactMolWt(tm)
            w = window(R, mass); sm = w['smiles'].to_list(); present = tcan in set(sm)
            if not present:
                sm = sm+[tcan]
            ti = sm.index(tcan)
            bits = [x for part in pool.map(onbits, [sm[i:i+2000] for i in range(0, len(sm), 2000)]) for x in part]
            C = dense(bits)
            if w.height:   # the stored quants must equal the fold of the exact bits
                chk = np.packbits(fold_bits(C[:w.height], 512).astype(np.uint8), axis=1)
                stored = np.frombuffer(b''.join(w['fp512'].to_list()), np.uint8).reshape(-1, 64)
                fp512_mismatch += int((chk != stored).any(1).sum()); fp512_checked += w.height
            t = time.perf_counter(); sE = ptan(C, p); t_score['E_dense'].append(time.perf_counter()-t)
            idx = np.concatenate(bits).astype(np.int64); offs = np.r_[0, np.cumsum([len(b) for b in bits])[:-1]]; cnt = np.array([len(b) for b in bits], np.float32)
            t = time.perf_counter(); inter = np.add.reduceat(p[idx], offs) if len(idx) else np.zeros(len(bits)); sS = inter/(p.sum()+cnt-inter+1e-6); t_score['S_sparse'].append(time.perf_counter()-t)
            rE = int((sE > sE[ti]).sum())+1; rec = {'mid': mid, 'key': key, 'window': len(sm), 'truth_present': present, 'rank_E': rE, 'rr_E': 1./rE if rE <= 25 else 0.,
                                                   'S_equals_E': bool(np.allclose(sS, sE, atol=1e-5))}
            for f in FOLDS:
                Cf = fold_bits(C, f); pf = fold_prob(p, f)
                t = time.perf_counter(); sF = ptan(Cf, pf); t_score[f'F{f}'].append(time.perf_counter()-t)
                rF = int((sF > sF[ti]).sum())+1; rec[f'rank_F{f}'] = rF
                for K in KS:   # two-stage: top-K by the fold, then exact E rerank inside that top-K
                    if rF <= K:
                        top = np.argpartition(-sF, min(K, len(sF))-1)[:K] if len(sF) > K else np.arange(len(sF))
                        r2 = int((sE[top] > sE[ti]).sum())+1; rec[f'rr2_F{f}_K{K}'] = 1./r2 if r2 <= 25 else 0.
                    else:
                        rec[f'rr2_F{f}_K{K}'] = 0.
                if len(sF) > 5:
                    from scipy.stats import spearmanr
                    s = np.random.default_rng(qi).choice(len(sF), min(5000, len(sF)), replace=False); rec[f'spearman_F{f}'] = float(spearmanr(sF[s], sE[s]).statistic)
                    tE, tF = set(np.argsort(-sE)[:25]), set(np.argsort(-sF)[:25]); rec[f'top25_overlap_F{f}'] = len(tE & tF)/25.
            per.append(rec)
            if qi % 25 == 0:
                log(stage='queries', done=qi+1, of=len(Q), window=len(sm), rank_E=rE, rank_F512=rec['rank_F512'])
    P = pl.DataFrame(per); n = P.height; rep = {'queries': n, 'truth_inserted': int((~P['truth_present']).sum()),
         'window': {'median': float(P['window'].median()), 'p90': float(P['window'].quantile(.9)), 'max': int(P['window'].max())},
         'fp512_layer_matches_exact_fold': {'checked': fp512_checked, 'mismatch': fp512_mismatch}, 'S_equals_E_all': bool(P['S_equals_E'].all()),
         'mrr25_E': float(P['rr_E'].mean()), 'arms': {}}
    big = P['window'] >= P['window'].quantile(.9)
    for K in KS:
        rep.setdefault('recall_E', {})[K] = float((P['rank_E'] <= K).mean())
    for f in FOLDS:
        arm = {'recall': {}, 'recall_vs_E': {}, 'two_stage_mrr25': {}, 'two_stage_vs_E': {}, 'recall_big10pct': {}}
        for K in KS:
            hitF, hitE = (P[f'rank_F{f}'] <= K).to_numpy(), (P['rank_E'] <= K).to_numpy()
            arm['recall'][K] = float(hitF.mean()); arm['recall_vs_E'][K] = boot_diff(hitF, hitE)
            arm['two_stage_mrr25'][K] = float(P[f'rr2_F{f}_K{K}'].mean()); arm['two_stage_vs_E'][K] = boot_diff(P[f'rr2_F{f}_K{K}'], P['rr_E'])
            arm['recall_big10pct'][K] = float(hitF[big.to_numpy()].mean())
        arm['spearman_median'] = float(P[f'spearman_F{f}'].median()); arm['top25_overlap_mean'] = float(P[f'top25_overlap_F{f}'].mean())
        rep['arms'][f'F{f}'] = arm
    rep['score_ms_per_window_4threads'] = {k: round(1000*float(np.mean(v)), 3) for k, v in t_score.items() if v}
    # compression on a sample of the layer
    files = sorted(glob.glob(str(R/'layer/gen_*.parquet'))) + sorted(glob.glob(str(R/'pubchem_q/pubchem_q_*.parquet')))
    rng = np.random.default_rng(7); smp = []
    for f in rng.choice(files, min(len(files), 12), replace=False):
        d = pl.read_parquet(f); col = 'smiles' if 'smiles_rd' not in d.columns else 'smiles_rd'
        smp.append(d.select(pl.col(col).alias('smiles')).sample(min(d.height, a.sample//12), seed=7))
    sm = pl.concat(smp)['smiles'].drop_nulls().to_list()
    with Pool(a.workers, initializer=_winit) as pool:
        bits = [x for part in pool.map(onbits, [sm[i:i+5000] for i in range(0, len(sm), 5000)]) for x in part]
    def size_of(df):
        buf = io.BytesIO(); df.write_parquet(buf, compression='zstd'); return buf.tell()/df.height
    C = None; comp = {'sample_rows': len(bits), 'mean_on_bits_4096': float(np.mean([len(b) for b in bits]))}
    comp['S_sparse_uint16_list'] = size_of(pl.DataFrame({'b': [b.tolist() for b in bits]}, schema={'b': pl.List(pl.UInt16)}))
    comp['S_sparse_delta_list'] = size_of(pl.DataFrame({'b': [np.diff(np.sort(b), prepend=0).astype(np.uint16).tolist() for b in bits]}, schema={'b': pl.List(pl.UInt16)}))
    for f in (4096,)+FOLDS:
        packed = [np.packbits(np.bincount(np.asarray(b, np.int64) % f, minlength=f).clip(0, 1).astype(np.uint8)).tobytes() for b in bits]
        comp[f'dense_{f}'] = size_of(pl.DataFrame({'b': packed}, schema={'b': pl.Binary}))
    gm = [f for f in files if '/layer/' in f][:3]
    comp['smiles_mass_meta_gen'] = float(np.mean([Path(f).stat().st_size/pq.ParquetFile(f).metadata.num_rows for f in gm])) if gm else None
    rep['compression_bytes_per_candidate_zstd'] = comp
    n_total = sum(pq.ParquetFile(f).metadata.num_rows for f in files); rep['layer_rows'] = n_total
    base = 27.3   # measured: own PubChem layer smiles+mono_mass+pop = 2.8 GB / 102.8 M rows
    rep['projected_dataset_GB'] = {k: round(n_total*(base+v)/1e9, 1) for k, v in comp.items() if k.startswith(('S_', 'dense_'))}
    rep['peak_rss_GB'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6, 1)
    # pre-registered decision
    adm = []
    for K in (1000, 3000):
        for f in FOLDS:
            arm = rep['arms'][f'F{f}']
            if arm['recall_vs_E'][K]['delta'] >= -0.01 and arm['recall_vs_E'][K]['lo90'] >= -0.02 and arm['two_stage_vs_E'][K]['delta'] >= -0.002:
                adm.append((K, f))
        if adm:
            break
    rep['decision'] = {'admissible_(K,fold)': adm, 'S_lossless_projected_GB': rep['projected_dataset_GB'].get('S_sparse_delta_list'),
                       'rule': 'admissible: recall loss <= 0.01 (lo90 >= -0.02) and two-stage MRR25 >= E-0.002; choose smallest <= 60 GB; S first if <= 60 GB and speed ok; K=3000 only if none at K=1000'}
    (R/'Q350_report.json').write_text(json.dumps(rep, indent=1, default=float)); P.write_parquet(R/'Q350_per_query.parquet'); log(stage='done', decision=rep['decision'])


if __name__ == '__main__':
    main()
