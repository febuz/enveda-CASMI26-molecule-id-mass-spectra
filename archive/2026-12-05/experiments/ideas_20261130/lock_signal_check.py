"""Are the 297 library locks genuine or timsTOF-noise artefacts? (Claude, 30-11). For each locked test molecule: its V26e rank-1 identity's
enveda-180 train spectra (same polarity); best cosine between any test spectrum of the molecule and any of those library spectra, computed
(a) on all peaks and (b) on signal peaks only (>= 1% of base peak), sqrt intensities, 0.01 Da greedy matching, precursor region removed.
Control: the same molecule against a random enveda-180 identity within +-30 ppm of the test mass (a mass-matched decoy), if one exists.
Genuine locks keep a high signal-only cosine; noise-driven locks collapse on signal peaks and look like the decoys. Diagnostic, no labels."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import polars as pl
from rdkit import Chem, RDLogger
from rdkit.Chem.Descriptors import ExactMolWt
RDLogger.DisableLog('rdApp.*')
DM = {'[M+H]+': 1.007276, '[M-H]-': -1.007276, '[M+Na]+': 22.989218, '[M+NH4]+': 18.033823, '[M+K]+': 38.963158, '[M+CH2O2-H]-': 44.998201,
      '[M+Cl]-': 34.969402, '[M-H2O+H]+': -17.003289, '[M]+': -0.000549}


def prep(mz, it, prec, signal):
    mz, it = np.asarray(mz or [], float), np.asarray(it or [], float)
    if not len(it):
        return mz, it
    keep = mz < (prec - 1.0) if prec else np.ones(len(mz), bool)
    if signal:
        keep &= it >= 0.01*it.max()
    return mz[keep], np.sqrt(it[keep])


def cos(a, b, tol=0.01):
    (ma, ia), (mb, ib) = a, b
    if not len(ia) or not len(ib):
        return 0.
    ia, ib = ia/np.linalg.norm(ia), ib/np.linalg.norm(ib); d = np.abs(ma[:, None]-mb[None, :]); i, j = np.nonzero(d <= tol)
    used_a, used_b, s = set(), set(), 0.
    for p, x, y in sorted(zip(ia[i]*ib[j], i, j), reverse=True):
        if x not in used_a and y not in used_b:
            used_a.add(x); used_b.add(y); s += p
    return float(s)


def main():
    rng = np.random.default_rng(20261130)
    det = [json.loads(l) for l in open('molecule_detail.jsonl') if l.strip()]; locked = [d for d in det if d['library_lock']]
    te = pl.read_parquet('/home/knight2/casmi26/data/test.parquet', columns=['molecule_id', 'precursor_mz', 'adduct', 'ionization_mode', 'ms2_mzs', 'ms2_normalized_intensities'])
    ik = lambda s: (lambda m: Chem.MolToInchiKey(m)[:14] if m else None)(Chem.MolFromSmiles(s or ''))
    tr = pl.scan_parquet('/home/knight2/casmi26/data/train.parquet').filter(pl.col('ingest_lib') == 'enveda-180').select(
        'inchikey14', 'normalized_smiles', 'ionization_mode', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities').collect()
    ids = tr.group_by('inchikey14').agg(pl.col('normalized_smiles').first()).with_columns(
        pl.col('normalized_smiles').map_elements(lambda s: ExactMolWt(Chem.MolFromSmiles(s)) if Chem.MolFromSmiles(s) else None, return_dtype=pl.Float64).alias('m')).drop_nulls('m').sort('m')
    im, ik_list = ids['m'].to_numpy(), ids['inchikey14'].to_list(); by = tr.partition_by('inchikey14', as_dict=True)
    recs = []
    for d in locked:
        q = te.filter(pl.col('molecule_id').cast(pl.String) == d['molecule_id'])
        ms = [float(p)-DM[a] for p, a in zip(q['precursor_mz'], q['adduct']) if a in DM]
        if not ms:
            continue
        m = float(np.median(ms)); key = ik(d['smiles'][0]); pol = q['ionization_mode'][0]
        lo, hi = np.searchsorted(im, m-m*30e-6), np.searchsorted(im, m+m*30e-6); pool = [ik_list[i] for i in range(lo, hi) if ik_list[i] != key]
        decoy = rng.choice(pool) if pool else None
        def best(k, signal):
            g = by.get((k,))
            if g is None:
                return None
            g = g.filter(pl.col('ionization_mode') == pol)
            return max((cos(prep(a, b, p1, signal), prep(c, e, p2, signal)) for a, b, p1 in q.select('ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz').iter_rows()
                        for c, e, p2 in g.select('ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz').head(6).iter_rows()), default=None)
        recs.append({'mid': d['molecule_id'], 'n_mass_matched_e180': len(pool)+1, 'lock_all': best(key, False), 'lock_signal': best(key, True),
                     'decoy_all': best(decoy, False) if decoy else None, 'decoy_signal': best(decoy, True) if decoy else None})
    R = pl.DataFrame(recs); R.write_parquet('lock_signal.parquet')
    q = lambda c: [round(float(x), 3) for x in R[c].drop_nulls().quantile([.1, .5, .9]).to_list()] if hasattr(R[c].drop_nulls(), 'quantile') else None
    rep = {c: [round(R[c].drop_nulls().quantile(x), 3) for x in (.1, .25, .5, .75, .9)] for c in ('lock_all', 'lock_signal', 'decoy_all', 'decoy_signal')}
    rep['n'] = R.height; rep['decoy_available'] = int(R['decoy_all'].is_not_null().sum()); rep['mass_matched_e180_median'] = float(R['n_mass_matched_e180'].median())
    rep['lock_signal_ge_0_7_share'] = round(float((R['lock_signal'].fill_null(0) >= .7).mean()), 3); rep['decoy_signal_ge_0_7_share'] = round(float((R['decoy_signal'].drop_nulls() >= .7).mean()), 3)
    Path('lock_signal_report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    sys.exit(main())
