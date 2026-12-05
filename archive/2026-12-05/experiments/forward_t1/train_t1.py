"""T1 training + pre-registered evaluation (23-11). Kaggle GPU (bounded), no pandas.
Train: [M+H]+ spectra of train.parquet, excluding every FPNet-excluded (DEV/HOLDOUT) identity; generative loss -S(G_true|x).
Eval (pre-registered rule): on the FPNet-excluded identities with [M+H]+ spectra, pairs (truth, same-formula real train isomer)
under the truth spectrum -> pair accuracy for T1 and for our fold-safe FPNet (probability-Tanimoto); swap consistency on
same-formula pairs that both have spectra; subset with nearest-train-neighbour Tanimoto < 0.70 reported separately.
Attribution: Claude (Opus 5.5), 23-11.
"""
from pathlib import Path
import argparse, json, sys, time, random, importlib.util
from multiprocessing import Pool
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import rdFingerprintGenerator
from t1_fragments import channels
from t1_model import T1, to_tensors, peak_match

RDLogger.DisableLog('rdApp.*'); MH = '[M+H]+'


def ce_value(x):   # collision energy can be a scalar or a list (ramp): use the mean of the finite values
    try:
        if isinstance(x, (list, tuple)) or hasattr(x, '__len__') and not isinstance(x, (str, bytes)):
            v = [float(y) for y in x if y is not None]
            v = [y for y in v if np.isfinite(y)]
            return float(np.mean(v)) if v else np.nan
        return float(x) if x is not None and np.isfinite(float(x)) else np.nan
    except (TypeError, ValueError):
        return np.nan


def tokens(inst, ce):
    t1 = hash(str(inst)) % 40; c = ce_value(ce)
    t2 = 40 + min(int(c//10), 20) if np.isfinite(c) else 61
    return torch.tensor([t1, t2])


def _ch(s):
    try:
        return s, channels(s)
    except Exception:
        return s, None


def main():
    ap = argparse.ArgumentParser()
    for n in ('train', 'fpnet', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--max-structures', type=int, default=40000); ap.add_argument('--epochs', type=int, default=2)
    ap.add_argument('--budget', type=float, default=18000); ap.add_argument('--workers', type=int, default=4); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic(); log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'; torch.manual_seed(20261123); random.seed(20261123)
    excl = set(json.loads((a.fpnet/'fpnet_excluded_identities.json').read_text()))
    cols = ['inchikey14', 'normalized_smiles', 'molecular_formula', 'adduct', 'instrument_type', 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']
    sch = pl.read_parquet_schema(a.train); cols = [c for c in cols if c in sch]
    df = pl.read_parquet(a.train, columns=cols).filter(pl.col('adduct') == MH)
    if 'instrument_type' not in df.columns:
        df = df.with_columns(pl.lit('unknown').alias('instrument_type'))
    if 'collision_energy_ev' not in df.columns:
        df = df.with_columns(pl.lit(None, pl.Float64).alias('collision_energy_ev'))
    ev = df.filter(pl.col('inchikey14').is_in(list(excl))); tr = df.filter(~pl.col('inchikey14').is_in(list(excl)))
    keys = tr['inchikey14'].unique().to_list(); random.shuffle(keys); keys = set(keys[:a.max_structures])
    tr = tr.filter(pl.col('inchikey14').is_in(list(keys))).group_by('inchikey14', maintain_order=True).head(3)
    log(stage='data', train_spectra=tr.height, train_structures=len(keys), eval_spectra=ev.height, eval_identities=ev['inchikey14'].n_unique(), device=dev)
    smiles = sorted(set(tr['normalized_smiles'].to_list()) | set(ev['normalized_smiles'].to_list()))
    # isomer pool for evaluation: same-formula train structures (never answers in eval)
    iso = tr.group_by('molecular_formula').agg(pl.col('normalized_smiles').unique().head(8)); iso_map = dict(iso.iter_rows())
    smiles = sorted(set(smiles) | {s for v in iso_map.values() for s in v})
    with Pool(a.workers) as pool:
        CH = dict(pool.map(_ch, smiles, chunksize=200))
    log(stage='channels', structures=len(CH), ok=sum(v is not None for v in CH.values()))
    model = T1().to(dev); opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    rows = [r for r in tr.iter_rows(named=True) if CH.get(r['normalized_smiles']) is not None]
    for ep in range(a.epochs):
        random.shuffle(rows); tot, n = 0., 0; opt.zero_grad()
        for i, r in enumerate(rows):
            if time.monotonic()-t0 > a.budget*0.7:
                log(stage='train_budget_stop', epoch=ep, step=i); break
            ch = CH[r['normalized_smiles']]; pk = peak_match(ch, r['ms2_mzs'] or [], r['ms2_normalized_intensities'] or [], float(r['precursor_mz']))
            if pk is None:
                continue
            g = to_tensors(ch, dev); pk = {k: v.to(dev) for k, v in pk.items()}
            loss = -model.score(g, tokens(r['instrument_type'], r['collision_energy_ev']).to(dev), pk)/32.; loss.backward(); tot += float(loss)*32; n += 1
            if n % 32 == 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), 5.); opt.step(); opt.zero_grad()
            if i % 20000 == 0:
                log(stage='train', epoch=ep, step=i, of=len(rows), mean_negS=tot/max(1, n))
        log(stage='epoch_done', epoch=ep, mean_negS=tot/max(1, n))
    torch.save(model.state_dict(), a.out/'t1_model.pt'); model.eval()
    # ---------- evaluation ----------
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    trfps = [gen.GetFingerprint(Chem.MolFromSmiles(s)) for s in tr['normalized_smiles'].unique().to_list() if Chem.MolFromSmiles(s) is not None]
    fpm = load_fpnet(a.fpnet, dev)

    def S(smi, r):
        ch = CH.get(smi)
        if ch is None:
            return None
        pk = peak_match(ch, r['ms2_mzs'] or [], r['ms2_normalized_intensities'] or [], float(r['precursor_mz']))
        if pk is None:
            return None
        with torch.no_grad():
            return float(model.score(to_tensors(ch, dev), tokens(r['instrument_type'], r['collision_energy_ev']).to(dev), {k: v.to(dev) for k, v in pk.items()}))
    res = []; nn07 = {}
    for r in ev.group_by('inchikey14', maintain_order=True).head(2).iter_rows(named=True):
        truth = r['normalized_smiles']; isos = [s for s in iso_map.get(r['molecular_formula'], []) if s != truth][:5]
        if not isos:
            continue
        if truth not in nn07:
            m = Chem.MolFromSmiles(truth); nn07[truth] = max(DataStructs.BulkTanimotoSimilarity(gen.GetFingerprint(m), trfps)) if m is not None else 1.
        st = S(truth, r); fpt = fpnet_scores(fpm, r, [truth]+isos, dev)
        for j, s in enumerate(isos):
            si = S(s, r)
            if st is None or si is None:
                continue
            res.append({'key': r['inchikey14'], 't1_win': st > si, 't1_tie': st == si, 'fp_win': None if fpt is None else fpt[0] > fpt[j+1], 'nn': nn07[truth]})
    R = pl.DataFrame(res); acc = lambda d, c: (lambda v: None if v is None else float(v))(d[c].cast(pl.Float64).mean()) if d.height else None
    ident = R.group_by('key').agg(pl.col('t1_win').cast(pl.Float64).mean(), pl.col('fp_win').cast(pl.Float64).mean(), pl.col('nn').first())
    rep = {'pairs': R.height, 'identities': ident.height, 'pair_acc_t1': acc(ident, 't1_win'), 'pair_acc_fpnet': acc(ident, 'fp_win'),
           'disjoint_lt07': {'identities': ident.filter(pl.col('nn') < .7).height, 't1': acc(ident.filter(pl.col('nn') < .7), 't1_win'),
                             'fpnet': acc(ident.filter(pl.col('nn') < .7), 'fp_win')}}
    # swap consistency: same-formula eval pairs that both have spectra
    byf = {}
    for r in ev.group_by('inchikey14', maintain_order=True).head(1).iter_rows(named=True):
        byf.setdefault(r['molecular_formula'], []).append(r)
    sw = []
    for rs in byf.values():
        for i in range(len(rs)):
            for j in range(i+1, min(len(rs), i+4)):
                A_, B_ = rs[i], rs[j]; sa_a, sb_a, sa_b, sb_b = S(A_['normalized_smiles'], A_), S(B_['normalized_smiles'], A_), S(A_['normalized_smiles'], B_), S(B_['normalized_smiles'], B_)
                if None not in (sa_a, sb_a, sa_b, sb_b):
                    sw.append(float(sa_a > sb_a and sb_b > sa_b))
    rep['swap_consistency'] = float(np.mean(sw)) if sw else None; rep['swap_pairs'] = len(sw)
    mt, mf = rep['pair_acc_t1'] or 0., rep['pair_acc_fpnet'] or 0.
    rep['rule'] = {'proceed': bool(rep['pair_acc_fpnet'] is not None and mt >= .60 and (rep['swap_consistency'] or 0) >= .60 and mt-mf >= .04), 'kill': bool(mt < .56)}   # no comparator -> no proceed
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'t1_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **rep)


def load_fpnet(fpdir, dev):
    try:
        from fpnet_train import MLP, PeakTransformer, peaks_of, NPEAK, NBITS
        G4 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=NBITS, includeChirality=False)   # same definition as fp_score.cand_fp

        def cand_fp(smiles, cache):
            if smiles not in cache:
                m = Chem.MolFromSmiles(smiles); bits = np.zeros(NBITS, np.float32)
                if m is not None:
                    bits[list(G4.GetFingerprint(m).GetOnBits())] = 1
                cache[smiles] = bits
            return cache[smiles]
    except Exception as e:
        print(json.dumps({'fpnet_unavailable': str(e)[:120]})); return None
    cfg = json.loads((fpdir/'fpnet_config.json').read_text()); mods = {}
    for name, klass in (('mlp', MLP), ('tf', PeakTransformer)):
        p = fpdir/f'fpnet_{name}.pt'
        if p.exists():
            m = klass(cfg['meta_dim'], **(cfg.get('arch') or {}).get(name, {})); m.load_state_dict(torch.load(p, map_location='cpu', weights_only=True)); m.eval(); mods[name] = m.to(dev)
    return {'cfg': cfg, 'mods': mods, 'peaks_of': peaks_of, 'NPEAK': NPEAK, 'cand_fp': cand_fp, 'cache': {}, 'ad': {x: i for i, x in enumerate(cfg['adducts'])}}


def fpnet_scores(F, r, smis, dev):
    """Probability-Tanimoto of the fold-safe FPNet (mlp/tf ensemble) for candidates under one spectrum (same definition as fp_score.py)."""
    if F is None or not F['mods']:
        return None
    cfg = F['cfg']; pm, pv = F['peaks_of'](r['ms2_mzs'] or [], r['ms2_normalized_intensities'] or [], r['precursor_mz'])
    M = np.zeros((1, F['NPEAK']), np.float32); V = np.zeros_like(M); M[0, :len(pm)] = pm; V[0, :len(pv)] = pv
    P = np.asarray([r['precursor_mz']], np.float32); MT = np.zeros((1, cfg['meta_dim']), np.float32)
    ce = ce_value(r.get('collision_energy_ev'))
    MT[0, :4] = [P[0]/1000., 1., 0. if np.isnan(ce) else ce/100., float(np.isnan(ce))]; MT[0, 4+F['ad'].get(MH, len(cfg['adducts']))] = 1.
    with torch.no_grad():
        pr = np.mean([torch.sigmoid(m(*(torch.from_numpy(x).to(dev) for x in (M, V, MT, P)))).cpu().numpy()[0] for m in F['mods'].values()], 0)
    out = []
    for s in smis:
        try:
            c = F['cand_fp'](s, F['cache']); inter = float(c@pr); out.append(inter/(pr.sum()+c.sum()-inter+1e-6))
        except Exception:
            out.append(-1.)
    return out


if __name__ == '__main__':
    sys.exit(main())
