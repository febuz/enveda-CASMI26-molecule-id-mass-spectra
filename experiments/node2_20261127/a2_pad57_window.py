"""A2 (Claude, 28-11; sprint "0,50 doorbreken"): rank the FULL PubChem +-10 ppm window per FRESHDEV query with Pad57
TriModal (BiEnc + JEPA + ForwardMS2) instead of only re-ordering the final top-25, and compare with the v7
probability-Tanimoto prefilter that feeds the production PubChem channel (X7).
Leakage check: all 300 FRESHDEV keys are in the 3,110 exclusion list of v7 and Pad57 training.
Candidates: PubChem rows (src == 1) of runs/L350F/layer_sorted.arrow within +-10 ppm of the truth mass (as the L350-F prefilter).
Scores per candidate: v7 = probability-Tanimoto on Morgan r2/4096; bi/jepa/fw = Pad57 cosines averaged over the query's spectra
(weight log1p(n_peaks)); tri = 0.6 z(bi) + 0.3 z(jepa) + 0.4 z(fw) (V26f weights); fus = z(v7) + tri.
Metrics: recall@{25,100,300,1000} and MRR@25 over all queries (truth absent -> 0); paired bootstrap fus - v7 and tri - v7.
Pre-registered gate (AUDIT 28-11): fus recall@300 - v7 recall@300 >= +0.05, or MRR@25 delta >= +0.02 with lo90 > 0.
CPU only (torch threads 32). Usage: python3 a2_pad57_window.py --groups groups_eval0.parquet groups_eval1.parquet"""
from __future__ import annotations
import argparse, json, math, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
sys.path.insert(0, str(Path(__file__).resolve().parent))
import q350_test as Q
import pad57_overlay as P57
assert 'pandas' not in sys.modules
T0 = time.monotonic(); OUT = Path(__import__('os').environ.get('A2_OUT', '/mnt/pmem1/casmi26/runs/L350F/a2_pad57')); OUT.mkdir(parents=True, exist_ok=True)   # A2b: separate output dir


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}, default=float), flush=True)


_G = {}


def _winit():
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Descriptors, MACCSkeys, rdFingerprintGenerator, rdMolDescriptors
    RDLogger.DisableLog('rdApp.*')
    _G.update(Chem=Chem, Descriptors=Descriptors, MACCSkeys=MACCSkeys, rdMolDescriptors=rdMolDescriptors,
              gen2=rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=P57.NBITS_R2, includeChirality=False),
              gen3=rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=P57.NBITS_R3, includeChirality=False))


def feats(smiles):
    out = np.zeros((len(smiles), 6323), np.float32); ok = np.zeros(len(smiles), bool)
    for i, s in enumerate(smiles):
        f = P57.make_mol_feature(s, _G['Chem'], _G['Descriptors'], _G['MACCSkeys'], _G['gen2'], _G['gen3'], _G['rdMolDescriptors'])
        if f is not None:
            out[i] = f; ok[i] = True
    return out, ok


ADDUCT_DM = {'[M+H]+': 1.007276, '[M-H]-': -1.007276, '[M+Na]+': 22.989218, '[M+NH4]+': 18.033823, '[M+K]+': 38.963158, '[M+CH2O2-H]-': 44.998201,
             '[M+Cl]-': 34.969402, '[M-H2O+H]+': -17.003289, '[M]+': -0.000549}
DUMP = __import__('os').environ.get('A2_DUMP') == '1'; DUMPROWS = []   # D1: per-candidate scores for prior experiments
MEASURED = __import__('os').environ.get('A2_MASS') == 'measured'; CAP = int(__import__('os').environ.get('A2_CAP', '0'))   # Codex #926 replay


def z(x):
    return (x - x.mean()) / (x.std() + 1e-9)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--groups', type=Path, nargs='+', required=True)
    ap.add_argument('--v7', type=Path, default=Path('/home/knight2/casmi26/runs/fpnet_v7/out')); ap.add_argument('--train', type=Path, default=Path('/home/knight2/casmi26/data/train.parquet'))
    ap.add_argument('--pad57', type=Path, default=Path('/home/knight2/casmi26/runs/pad57_a6000/out')); ap.add_argument('--workers', type=int, default=48)
    a = ap.parse_args()
    import torch
    torch.set_num_threads(32); dev = torch.device('cpu')
    bi = P57.BiEncJEPA(17); bi.load_state_dict(torch.load(a.pad57/'bienc_jepa.pt', map_location='cpu', weights_only=True), strict=True); bi.eval()
    fw = P57.ForwardMS2Net(17); fw.load_state_dict(torch.load(a.pad57/'forward_ms2.pt', map_location='cpu', weights_only=True), strict=True); fw.eval()
    lay = pl.read_ipc(Path('/mnt/pmem1/casmi26/runs/L350F/layer_sorted.arrow'), memory_map=True); M = lay['mass'].to_numpy(); SM = lay['smiles']; SRC = lay['src'].to_numpy()
    qa = argparse.Namespace(v6=a.v7, train=a.train, fpnet_src=Path(__file__).resolve().parent, groups=a.groups); Qs = Q.query_fps(qa)
    G = pl.concat([pl.read_parquet(g) for g in a.groups]); rows_of = dict(zip(G['mid'].cast(pl.Utf8).to_list(), G['rows'].to_list()))
    import pyarrow.parquet as pq
    T = pq.read_table(a.train, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'adduct', 'ionization_mode', 'collision_energy_ev'])
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    res = []
    with Pool(a.workers, initializer=_winit) as pool:
        for qi, (mid, (key, tsmi, p)) in enumerate(Qs.items()):
            tm = Chem.MolFromSmiles(tsmi)
            if tm is None:
                continue
            Chem.RemoveStereochemistry(tm); tcan = Chem.MolToSmiles(tm, isomericSmiles=False); mass = ExactMolWt(tm)
            if MEASURED:   # production-like window: neutral mass from the measured precursor and adduct (median over spectra)
                nm = [float(r['precursor_mz']) - ADDUCT_DM[r['adduct']] for r in T.take(list(rows_of[str(mid)])).to_pylist() if r['adduct'] in ADDUCT_DM and r['precursor_mz']]
                mass = float(np.median(nm)) if nm else mass
            lo, hi = np.searchsorted(M, mass*(1-10e-6)), np.searchsorted(M, mass*(1+10e-6))
            keep = np.flatnonzero(SRC[lo:hi] == 1); sm = SM.slice(lo, hi-lo).gather(keep).to_list() if len(keep) else []
            rec = {'mid': mid, 'window': len(sm), 'present': tcan in set(sm)}
            if not rec['present']:
                res.append(rec); continue
            parts = pool.map(feats, [sm[i:i+500] for i in range(0, len(sm), 500)])
            X = np.concatenate([x for x, _ in parts]); ok = np.concatenate([o for _, o in parts]); sm = [s for s, o in zip(sm, ok) if o]; X = X[ok]
            if tcan not in sm:
                rec['present'] = False; res.append(rec); continue
            b2 = X[:, :P57.NBITS_R2]; inter = b2 @ p; v7 = inter / (p.sum() + b2.sum(1) - inter + 1e-6)
            specs = []
            for r in T.take(list(rows_of[str(mid)])).to_pylist():
                prec = float(r['precursor_mz'] or 0)
                mzs, its, npk = P57.peaks_of(r['ms2_mzs'], r['ms2_normalized_intensities'], prec)
                if npk == 0 or prec <= 0:
                    continue
                ce = P57.mean_ce(r['collision_energy_ev']); pol = 1.0 if str(r['ionization_mode'] or '').lower() == 'positive' else -1.0
                ad = np.zeros(len(P57.ADDUCTS)+1, np.float32); ad[P57.ADDUCTS.index(r['adduct']) if r['adduct'] in P57.ADDUCTS else len(P57.ADDUCTS)] = 1.0
                meta = np.concatenate([np.asarray([prec/1000., pol, 0. if not np.isfinite(ce) else ce/100., float(not np.isfinite(ce))], np.float32), ad])
                specs.append((mzs, its, prec, meta, math.log1p(npk)))
            if not specs:
                rec['present'] = False; res.append(rec); continue
            xm = torch.from_numpy(X); sb = np.zeros(len(sm)); sj = np.zeros(len(sm)); sf = np.zeros(len(sm)); tw = 0.
            with torch.inference_mode():
                zm = torch.cat([bi.encode_mol(xm[s:s+4096]) for s in range(0, len(xm), 4096)])
                for mzs, its, prec, meta, w in specs:
                    m_ = torch.from_numpy(mzs)[None]; v_ = torch.from_numpy(its)[None]; mt = torch.from_numpy(meta)[None]; pr = torch.tensor([prec], dtype=torch.float32)
                    zq = bi.encode_spec(m_, v_, mt, pr)[0]; qbin = P57.bin_spec(mzs, its, prec, dev)[0]
                    sb += w*(zm @ zq).numpy(); sj += w*torch.cat([bi.predict_jepa(zm[s:s+4096], mt.expand(min(4096, len(zm)-s), -1)) @ zq for s in range(0, len(zm), 4096)]).numpy()
                    sf += w*torch.cat([fw(xm[s:s+2048], mt.expand(min(2048, len(xm)-s), -1)) @ qbin for s in range(0, len(xm), 2048)]).numpy(); tw += w
            sb, sj, sf = sb/tw, sj/tw, sf/tw; tri = 0.6*z(sb) + 0.3*z(sj) + 0.4*z(sf); fus = z(v7) + tri
            ti = sm.index(tcan)
            if DUMP:
                DUMPROWS.append(pl.DataFrame({'mid': [str(mid)]*len(sm), 'smiles': sm, 'v7': v7.astype(np.float32), 'bi': sb.astype(np.float32), 'jepa': sj.astype(np.float32),
                                              'fw': sf.astype(np.float32), 'fus': fus.astype(np.float32), 'is_truth': [i == ti for i in range(len(sm))]}))
            if CAP:   # V26g cap: fusion only over the v7 top-CAP, z within it; the truth outside the cap is a miss for fus/tri
                top = np.argsort(-v7)[:CAP]; inside = np.zeros(len(v7), bool); inside[top] = True
                fus_c = np.full(len(v7), -np.inf); fus_c[top] = z(v7[top]) + 0.6*z(sb[top]) + 0.3*z(sj[top]) + 0.4*z(sf[top]); fus = fus_c
                rec['in_cap'] = bool(inside[ti])
            for nm, s in (('v7', v7), ('bi', sb), ('jepa', sj), ('fw', sf), ('tri', tri), ('fus', fus)):
                rec[nm] = None if not np.isfinite(s[ti]) else int((s > s[ti]).sum()) + 1 + int(((s == s[ti]).sum() - 1) // 2)   # ties: average position
            res.append(rec)
            if qi % 25 == 0:
                log(stage='queries', done=qi+1, of=len(Qs), window=len(sm), **{k: rec.get(k) for k in ('v7', 'tri', 'fus')})
    if DUMP and DUMPROWS:
        pl.concat(DUMPROWS).write_parquet(OUT/'candidates.parquet')
    R = pl.DataFrame(res, infer_schema_length=None); R.write_parquet(OUT/'per_query.parquet'); n = R.height
    def rr(col):
        return np.array([0. if (r is None or r > 25) else 1./r for r in R[col].to_list()]) if col in R.columns else np.zeros(n)
    rep = {'queries': n, 'present': float(R['present'].mean()), 'window_median': float(R['window'].median())}
    for col in ('v7', 'bi', 'jepa', 'fw', 'tri', 'fus'):
        rk = R[col].to_list() if col in R.columns else [None]*n
        rep[col] = {'mrr25': float(rr(col).mean()), **{f'recall@{K}': float(np.mean([r is not None and r <= K for r in rk])) for K in (25, 100, 300, 1000)}}
    rng = np.random.default_rng(20261128)
    for c in ('fus', 'tri'):
        d = rr(c) - rr('v7'); bs = [rng.choice(d, n).mean() for _ in range(4000)]
        rep[f'{c}_minus_v7'] = {'d_mrr25': float(d.mean()), 'lo90': float(np.quantile(bs, .05)), 'hi90': float(np.quantile(bs, .95)),
                                'd_recall300': rep[c]['recall@300'] - rep['v7']['recall@300']}
    g = rep['fus_minus_v7']; rep['gate_passed'] = bool(g['d_recall300'] >= .05 or (g['d_mrr25'] >= .02 and g['lo90'] > 0)); rep['seconds'] = round(time.monotonic()-T0)
    (OUT/'report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **rep)


if __name__ == '__main__':
    main()
