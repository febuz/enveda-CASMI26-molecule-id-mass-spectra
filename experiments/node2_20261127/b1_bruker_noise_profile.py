"""B1: Bruker timsTOF noise profile against Orbitrap/QTOF (Claude, 28-11; DreaMS-B tactic, docs/TACTIEK_1MILJARD_DREAMS_BRUKER_2026-11-28.md).
node2, system Python, CPU. Inputs: ~/casmi26/data/train.parquet and ~/casmi26/data/test.parquet (the test is 100% timsTOF).
Per instrument family (timsTOF, Orbitrap-like, QTOF-like, other) and for the test set it measures:
  - peaks per spectrum;
  - intensity floor (minimum, share of peaks <1% and <5% of the base peak);
  - precursor peak present (|m/z - precursor| <= 0.01 Da);
  - share of intensity below 100 Da;
  - m/z decimal precision;
  - precursor mass error in ppm for [M+H]+ and [M-H]- (formula mass + adduct; train only).
Paired identities (same inchikey14 + adduct on timsTOF and on Orbitrap) also get a binned cosine at 0.01 Da and the
share of timsTOF peaks without an Orbitrap partner (the "extra-peak" or noise rate).
Output: runs/b1/b1_noise_profile.json. Measurement only, no model change."""
from __future__ import annotations
import json, re, sys, time
from pathlib import Path
import numpy as np
import polars as pl
assert 'pandas' not in sys.modules
D = Path('/home/knight2/casmi26/data'); OUT = Path('/mnt/pmem0/casmi26/runs/b1'); OUT.mkdir(parents=True, exist_ok=True); T0 = time.monotonic()
M = {'C': 12.0, 'H': 1.00782503207, 'N': 14.0030740048, 'O': 15.99491461956, 'S': 31.97207100, 'P': 30.97376163, 'F': 18.99840322,
     'Cl': 34.96885268, 'Br': 78.9183371, 'I': 126.904473, 'Na': 22.9897692809, 'K': 38.96370668, 'Si': 27.9769265325, 'B': 11.0093054, 'Se': 79.9165213}
PROTON = 1.007276466812


def fmass(f):
    try:
        return sum(M[e]*(int(n) if n else 1) for e, n in re.findall(r'([A-Z][a-z]?)(\d*)', f or ''))
    except KeyError:
        return None


def family(s):
    s = (s or '').lower()
    if 'tims' in s: return 'timsTOF'
    if any(x in s for x in ('orbitrap', 'qft', 'itft', 'ft')): return 'Orbitrap-like'
    if any(x in s for x in ('qtof', 'tof')): return 'QTOF-like'
    return 'other'


def spec_stats(mz, it, prec):
    mz = np.asarray(mz if mz is not None else [], float); it = np.asarray(it if it is not None else [], float)
    if not len(mz) or it.max() <= 0:
        return None
    r = it/it.max(); dec = [len(f'{x:.6f}'.rstrip('0').split('.')[1]) if '.' in f'{x:.6f}'.rstrip('0') else 0 for x in mz[:20]]
    return {'n': len(mz), 'min_rel': float(r.min()), 'lt1': float((r < .01).mean()), 'lt5': float((r < .05).mean()),
            'prec_present': bool(np.any(np.abs(mz-prec) <= .01)) if prec else None, 'lowmass_int': float(r[mz < 100].sum()/r.sum()),
            'decimals': float(np.median(dec)) if dec else None}


def binvec(mz, it, w=.01):
    mz = np.asarray(mz, float); it = np.sqrt(np.asarray(it, float)/max(np.max(it), 1e-12)); b = np.round(mz/w).astype(np.int64)
    d = {}
    for k, v in zip(b, it): d[k] = max(d.get(k, 0.), v)
    return d


def cos(a, b):
    num = sum(v*b.get(k, 0.) for k, v in a.items()); den = (sum(v*v for v in a.values())**.5)*(sum(v*v for v in b.values())**.5)
    return num/den if den else 0.


def summarise(rows):
    out = {}
    for k in ('n', 'min_rel', 'lt1', 'lt5', 'lowmass_int', 'decimals'):
        v = np.array([r[k] for r in rows if r and r.get(k) is not None], float)
        out[k] = {'median': float(np.median(v)), 'p10': float(np.percentile(v, 10)), 'p90': float(np.percentile(v, 90))} if len(v) else None
    pp = [r['prec_present'] for r in rows if r and r.get('prec_present') is not None]; out['prec_present_share'] = float(np.mean(pp)) if pp else None
    out['spectra'] = len([r for r in rows if r]); return out


def main():
    rng = np.random.default_rng(20261128)
    tr = pl.read_parquet(D/'train.parquet', columns=['inchikey14', 'molecular_formula', 'instrument_type', 'adduct', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities', 'collision_energy_ev'])
    tr = tr.with_columns(pl.col('instrument_type').map_elements(family, return_dtype=pl.String).alias('fam'))
    rep = {'train_family_counts': {k: int(v) for k, v in tr.group_by('fam').len().iter_rows()}}
    prof = {}
    for fam in ('timsTOF', 'Orbitrap-like', 'QTOF-like', 'other'):
        sub = tr.filter(pl.col('fam') == fam)
        if not sub.height:
            continue
        sub = sub.sample(min(50000, sub.height), seed=7)
        rows = [spec_stats(m, i, p) for m, i, p in zip(sub['ms2_mzs'].to_list(), sub['ms2_normalized_intensities'].to_list(), sub['precursor_mz'].to_list())]
        s = summarise(rows)
        ppm = []
        for f, ad, p in zip(sub['molecular_formula'].to_list(), sub['adduct'].to_list(), sub['precursor_mz'].to_list()):
            m0 = fmass(f)
            if m0 and p and ad in ('[M+H]+', '[M-H]-'):
                th = m0+PROTON if ad == '[M+H]+' else m0-PROTON; ppm.append((p-th)/th*1e6)
        ppm = np.array([x for x in ppm if abs(x) < 50])
        s['precursor_ppm'] = {'median': float(np.median(ppm)), 'mad': float(np.median(np.abs(ppm-np.median(ppm)))), 'p05': float(np.percentile(ppm, 5)), 'p95': float(np.percentile(ppm, 95)), 'n': int(len(ppm))} if len(ppm) else None
        prof[fam] = s; print(json.dumps({'t': round(time.monotonic()-T0), 'family': fam, 'spectra': s['spectra']}), flush=True)
    te = pl.read_parquet(D/'test.parquet', columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'instrument_type'])
    prof['TEST_timsTOF'] = summarise([spec_stats(m, i, p) for m, i, p in zip(te['ms2_mzs'].to_list(), te['ms2_normalized_intensities'].to_list(), te['precursor_mz'].to_list())])
    rep['profile'] = prof
    # paired identities: the same inchikey14 + adduct on timsTOF and Orbitrap-like (one spectrum each, random)
    t1 = tr.filter(pl.col('fam') == 'timsTOF').group_by(['inchikey14', 'adduct']).agg(pl.all().sample(1, seed=1))
    o1 = tr.filter(pl.col('fam') == 'Orbitrap-like').group_by(['inchikey14', 'adduct']).agg(pl.all().sample(1, seed=1))
    pr = t1.join(o1, on=['inchikey14', 'adduct'], suffix='_o')
    if pr.height > 3000:
        pr = pr.sample(3000, seed=3)
    cs, extra = [], []
    for mt, it, mo, io in zip(pr['ms2_mzs'].to_list(), pr['ms2_normalized_intensities'].to_list(), pr['ms2_mzs_o'].to_list(), pr['ms2_normalized_intensities_o'].to_list()):
        mt, it, mo, io = mt[0], it[0], mo[0], io[0]
        if not mt or not mo:
            continue
        a, b = binvec(mt, it), binvec(mo, io); cs.append(cos(a, b))
        bt = set(a); bo = set(b) | {k+1 for k in b} | {k-1 for k in b}; extra.append(len([k for k in bt if k not in bo])/max(1, len(bt)))
    rep['paired_timsTOF_vs_Orbitrap'] = {'pairs': len(cs), 'cosine_0.01Da': {'median': float(np.median(cs)), 'p25': float(np.percentile(cs, 25)), 'p75': float(np.percentile(cs, 75))} if cs else None,
                                         'timsTOF_peaks_without_orbitrap_partner_share': {'median': float(np.median(extra)), 'p75': float(np.percentile(extra, 75))} if extra else None,
                                         'note': 'different CE/settings per library; the cosine mixes noise and acquisition differences'}
    rep['seconds'] = round(time.monotonic()-T0, 1)
    (OUT/'b1_noise_profile.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1)[:6000])


if __name__ == '__main__':
    main()
