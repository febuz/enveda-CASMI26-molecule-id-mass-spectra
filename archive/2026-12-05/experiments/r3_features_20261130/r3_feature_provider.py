"""R3 feature provider: FPNet-LW v2 and CAS9-30M-ep8 columns for R3 candidate panels (Claude 30-11;
docs/R3_KENMERKLEVERANCIER_ONTWERP_2026-11-30.md).

Per (mid, cand_key):
  lw_cos     = cos(p_LW_ens, Morgan r2/4096 bits)   (p_LW from q350_test.query_fps on the LW dir: production V6 inference)
  cas9_bi    = sum_s w_s z_m . z_s / sum_s w_s       (CAS9 dual tower via cas9_overlay; w_s = log1p(n_peaks); the V28 driver loop)
  cas9_jepa  = sum_s w_s g(z_m, x_s) . z_s / sum_s w_s
plus *_z and *_rank within each mid.

Fold safety: query_fps asserts every query key is excluded or fpval, the identities that FPNet-LW and CAS9 never trained on.
Modes:
  --selftest : BLIND pools (L350-F prefilter_blind, first 40 mids). Spearman of cas9_bi against the cas9_pool_test npz
               (training-prefix encoder path) must be >= 0.999 (gate K1).
  default    : every panels/pXX/panels/*.parquet without a sidecar -> panels/pXX/features_claude/<name>.parquet + manifest.
Usage: python3 r3_feature_provider.py [--selftest] [--r3 /mnt/pmem1/casmi26/runs/r3] [--workers 24]"""
from __future__ import annotations
import argparse, glob, hashlib, json, math, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
SRC = Path('/mnt/pmem1/casmi26/src'); sys.path.insert(0, str(SRC))
import q350_test as Q
LW = Path('/home/knight2/casmi26/runs/fpnet_v7_lwft2/out'); CAS9_DIR = Path('/mnt/pmem1/casmi26/assets/cas9_30M_ep8_20261129')
TRAIN = Path('/home/knight2/casmi26/data/train.parquet'); T0 = time.monotonic()
log = lambda **k: print(json.dumps({'t': round(time.monotonic() - T0), **k}), flush=True)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _molfeat(smis):
    import pad57_overlay as P57
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Descriptors, MACCSkeys, rdFingerprintGenerator, rdMolDescriptors
    RDLogger.DisableLog('rdApp.*')
    g2 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=P57.NBITS_R2, includeChirality=False)
    g3 = rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=P57.NBITS_R3, includeChirality=False)
    out = np.zeros((len(smis), 6323), np.float32); ok = np.zeros(len(smis), bool); on = []
    for i, s in enumerate(smis):
        f = P57.make_mol_feature(s, Chem, Descriptors, MACCSkeys, g2, g3, rdMolDescriptors) if s else None
        if f is not None:
            out[i] = f; ok[i] = True; on.append(np.flatnonzero(f[:P57.NBITS_R2] > 0).astype(np.int32))   # r2/4096 block = the FPNet target bits
        else:
            on.append(np.zeros(0, np.int32))
    return out, ok, on


class Provider:
    def __init__(self, workers):
        import torch, cas9_overlay as C9, pad57_overlay as P57
        self.torch, self.P57, self.workers = torch, P57, workers; torch.set_num_threads(16)
        # CRITICAL (found 30-11): the PyTorch MHA fast path (CPU inference, no autocast) mishandles CAS9's per-head float attention bias
        # (encoder mask=); with it on, CAS9 solo pool MRR drops from 0.44 to 0.11. Training/eval ran under CUDA autocast, which disables it.
        torch.backends.mha.set_fastpath_enabled(False)
        man = json.loads((CAS9_DIR/'cas9_asset_manifest.json').read_text())
        assert sha(CAS9_DIR/'cas9.pt') == man['files']['cas9.pt']['sha256'], 'CAS9 asset hash mismatch'
        self.bi = C9.CAS9(17, C9.CAS9_CFG[man['size']]); self.bi.load_state_dict(torch.load(CAS9_DIR/'cas9.pt', map_location='cpu', weights_only=True), strict=True); self.bi.eval()
        cfg7 = json.loads((LW/'fpnet_config.json').read_text()); self.adducts = cfg7['adducts']
        self.hashes = {'cas9.pt': man['files']['cas9.pt']['sha256'], 'lw_fpnet_tf.pt': sha(LW/'fpnet_tf.pt'), 'lw_fpnet_mlp.pt': sha(LW/'fpnet_mlp.pt'), 'provider': sha(__file__)}

    def query_side(self, gfiles):
        """LW ensemble probabilities (query_fps, fold-safety assert inside) and CAS9 per-spectrum embeddings + metas."""
        qa = argparse.Namespace(v6=LW, train=TRAIN, fpnet_src=SRC, groups=[Path(g) for g in gfiles])
        plw = {mid: p for mid, (_, _, p) in Q.query_fps(qa).items()}
        groups = {}
        for f in gfiles:
            for r in pl.read_parquet(f).to_dicts():
                groups[str(r['mid'])] = [int(x) for x in r['rows']]
        want = np.array(sorted({r for rs in groups.values() for r in rs})); pf = __import__('pyarrow.parquet', fromlist=['x']).ParquetFile(TRAIN)
        cols = ['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'ionization_mode', 'adduct', 'collision_energy_ev']; rows = {}; off = 0
        for b in pf.iter_batches(batch_size=65536, columns=cols):
            lo, hi = np.searchsorted(want, off), np.searchsorted(want, off + len(b))
            if hi > lo:
                t = pl.from_arrow(b.take(__import__('pyarrow').array(want[lo:hi] - off, type=__import__('pyarrow').int64())))
                if isinstance(t.schema['collision_energy_ev'], (pl.List, pl.Array)):
                    t = t.with_columns(pl.col('collision_energy_ev').list.mean())
                for rid, d in zip(want[lo:hi], t.to_dicts()):
                    rows[int(rid)] = d
            off += len(b)
        torch = self.torch; zs = {}
        with torch.inference_mode():
            for mid, rs in groups.items():
                Z, M, W = [], [], []
                for r in rs:
                    d = rows[r]; prec = float(d['precursor_mz'] or 0.)
                    mz, it, npk = self.P57.peaks_of(d['ms2_mzs'], d['ms2_normalized_intensities'], prec)
                    if npk == 0 or not np.isfinite(prec) or prec <= 0:
                        continue
                    ce = d.get('collision_energy_ev'); ce = float(ce) if ce is not None and np.isfinite(ce) else float('nan')
                    ad = np.zeros(len(self.adducts) + 1, np.float32); ad[self.adducts.index(d['adduct']) if d['adduct'] in self.adducts else len(self.adducts)] = 1.
                    meta = np.concatenate([np.asarray([prec/1000., 1. if str(d['ionization_mode']).lower() == 'positive' else -1., 0. if not np.isfinite(ce) else ce/100., float(not np.isfinite(ce))], np.float32), ad])
                    mt = torch.from_numpy(meta)[None]
                    Z.append(self.bi.encode_spec(torch.from_numpy(mz)[None], torch.from_numpy(it)[None], mt, torch.tensor([prec], dtype=torch.float32))[0].float().numpy())
                    M.append(meta); W.append(math.log1p(npk))
                if Z:
                    zs[mid] = (np.stack(Z), np.stack(M), np.asarray(W, np.float32))
        return plw, zs

    def candidate_side(self, smis):
        with Pool(self.workers) as pool:
            parts = pool.map(_molfeat, [smis[i:i + 2000] for i in range(0, len(smis), 2000)])
        X = np.concatenate([p[0] for p in parts]); ok = np.concatenate([p[1] for p in parts]); on = [x for p in parts for x in p[2]]
        torch = self.torch; E = np.zeros((len(smis), 512), np.float32)
        with torch.inference_mode():
            for s in range(0, len(smis), 4096):
                E[s:s + 4096] = self.bi.encode_mol(torch.from_numpy(X[s:s + 4096])).float().numpy()
        return X, ok, on, E

    def score(self, df, plw, zs, X, ok, on, E, idx_of):
        torch = self.torch; n = df.height; lw = np.full(n, np.nan); c9 = np.full(n, np.nan); cj = np.full(n, np.nan)
        mids = df['mid'].to_list(); smis = df['cand_smiles'].to_list()
        order = np.argsort(np.asarray(mids), kind='stable'); mids_arr = np.asarray(mids)
        for mid in np.unique(mids_arr):
            ii = order[np.searchsorted(mids_arr[order], mid):np.searchsorted(mids_arr[order], mid, 'right')]
            ci = np.array([idx_of[smis[i]] for i in ii]); good = ok[ci]
            if mid in plw:
                p = plw[mid]; nrm = float(np.linalg.norm(p)) + 1e-9
                lw[ii[good]] = [float(p[on[c]].sum()) / (nrm * math.sqrt(max(len(on[c]), 1))) for c in ci[good]]
            if mid in zs and good.any():
                Zq, Mq, Wq = zs[mid]; zm = E[ci[good]]; tw = float(Wq.sum())
                c9[ii[good]] = (zm @ Zq.T) @ Wq / tw
                with torch.inference_mode():
                    zt = torch.from_numpy(zm); sj = np.zeros(len(zm))
                    for k in range(len(Wq)):
                        sj += Wq[k] * (self.bi.predict_jepa(zt, torch.from_numpy(Mq[k])[None].expand(len(zm), -1)).float().numpy() @ Zq[k])
                cj[ii[good]] = sj / tw
        out = pl.DataFrame({'mid': mids, 'cand_key': df['cand_key'].to_list(), 'lw_cos': lw, 'cas9_bi': c9, 'cas9_jepa': cj})
        for c in ('lw_cos', 'cas9_bi', 'cas9_jepa'):
            out = out.with_columns(((pl.col(c) - pl.col(c).mean().over('mid')) / (pl.col(c).std().over('mid') + 1e-9)).alias(c + '_z'),
                                   pl.col(c).rank('ordinal', descending=True).over('mid').cast(pl.Float32).alias(c + '_rank'))
        return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--selftest', action='store_true'); ap.add_argument('--r3', type=Path, default=Path('/mnt/pmem1/casmi26/runs/r3'))
    ap.add_argument('--workers', type=int, default=24); ap.add_argument('--only', nargs='*', default=None, help='part dirs to process, e.g. p00 p02 (only finished parts)')
    a = ap.parse_args(); P = Provider(a.workers)
    if a.selftest:
        L = Path('/mnt/pmem1/casmi26/runs/L350F'); npz = np.load(L/'cas9_pool_feats_BLIND.npz', allow_pickle=True); qs = list(npz['qs'][:40])
        pool = pl.read_parquet(L/'prefilter_blind/topk.parquet').filter(pl.col('src') == 1).with_columns(pl.col('mid').cast(pl.Utf8)).filter(pl.col('mid').is_in(qs)).sort('mid', 'rank')
        g = pl.read_parquet(SRC/'groups_blind.parquet').with_columns(pl.col('mid').cast(pl.Utf8)).filter(pl.col('mid').is_in(qs)); gf = Path('/tmp/selftest_groups.parquet'); g.write_parquet(gf)
        plw, zs = P.query_side([gf]); smis = sorted(set(pool['smiles'].to_list())); X, ok, on, E = P.candidate_side(smis); idx = {s: i for i, s in enumerate(smis)}
        df = pool.select(pl.col('mid'), pl.col('smiles').alias('cand_smiles'), pl.col('smiles').alias('cand_key')); out = P.score(df, plw, zs, X, ok, on, E, idx)
        sel = np.isin(npz['g'], qs); ref = npz['X3'][sel, 3]; ref_mid = npz['g'][sel]
        rho = []
        for q in qs:   # pool rows of the npz are in the same (mid, rank) order as the topk filter used by cas9_pool_test
            a_ = out.filter(pl.col('mid') == q)['cas9_bi'].to_numpy(); b_ = ref[ref_mid == q]
            if len(a_) == len(b_) and len(a_) > 2:
                rho.append(np.corrcoef(np.argsort(np.argsort(a_)), np.argsort(np.argsort(b_)))[0, 1])
        res = {'K1_cas9_spearman_median': float(np.median(rho)), 'K1_cas9_spearman_min': float(np.min(rho)), 'n': len(rho), 'lw_cos_coverage': float(np.isfinite(out['lw_cos'].to_numpy()).mean()),
               'cas9_coverage': float(np.isfinite(out['cas9_bi'].to_numpy()).mean()), 'K1_pass': bool(np.median(rho) >= 0.999)}
        log(stage='selftest', **res); return
    for pdir in sorted(a.r3.glob('panels/p*')):
        if a.only is not None and pdir.name not in a.only:
            continue
        gfiles = sorted(glob.glob(str(pdir/'groups_*.parquet'))); outd = pdir/'features_claude'; outd.mkdir(exist_ok=True)
        todo = [f for f in sorted((pdir/'panels').glob('*.parquet')) if not (outd/f.name).exists()]
        if not todo or not gfiles:
            continue
        plw, zs = P.query_side(gfiles)
        for f in todo:
            t1 = time.monotonic(); df = pl.read_parquet(f, columns=['mid', 'cand_key', 'cand_smiles']).with_columns(pl.col('mid').cast(pl.Utf8))
            smis = sorted(set(s for s in df['cand_smiles'].to_list() if s)); X, ok, on, E = P.candidate_side(smis); idx = {s: i for i, s in enumerate(smis)}
            df = df.with_columns(pl.col('cand_smiles').fill_null('')); idx[''] = len(smis); ok = np.r_[ok, False]; on = on + [np.zeros(0, np.int32)]; E = np.r_[E, np.zeros((1, 512), np.float32)]
            out = P.score(df, plw, zs, X, ok, on, E, idx); tmp = outd/(f.name + '.tmp'); out.write_parquet(tmp); tmp.rename(outd/f.name)
            cov = {c: float(np.isfinite(out[c].to_numpy()).mean()) for c in ('lw_cos', 'cas9_bi', 'cas9_jepa')}
            (outd/(f.stem + '.manifest.json')).write_text(json.dumps({'panel': str(f), 'panel_sha256': sha(f), 'rows': out.height, 'coverage': cov,
                'unparsable_smiles': int((~ok[:-1]).sum()), 'sec': round(time.monotonic() - t1, 1), 'hashes': P.hashes, 'fold_safety': 'q350_test.query_fps assert (excluded or fpval)'}, indent=1))
            log(stage='sidecar', panel=f.name, rows=out.height, coverage=cov, sec=round(time.monotonic() - t1))


if __name__ == '__main__':
    main()
