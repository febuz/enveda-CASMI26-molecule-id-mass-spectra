"""V26i lever bundle overlay (Claude, 29-11): NPX + APRIOR + MASS as an additive score on the frozen V26e lists.
Ranks 2-25 are re-ordered, rank 1 is locked and the 25-candidate pool is unchanged (score-type lever, the class FRESHDEV validates).
Own code; trained inside the run from the competition train set and our existing NP tables (no new data):
  NPX    : LightGBM P(natural product | Morgan r2/2048); positives = our NP tables (COCONUT catalogue + quantized NP library),
           negatives = enveda-180 identities absent from them. add = clip(logit p, -3, 3).
  APRIOR : per adduct (top 8 in enveda-180) LightGBM P(adduct observed | structure) on enveda-180 identities (timsTOF, the test
           instrument); ll = sum over the 8 adducts of log p (observed in the molecule's test spectra) or log(1-p); add = z(ll) per molecule.
  MASS   : timsTOF mass prior; err = ppm error of the candidate exact mass against the neutral mass from precursor and adduct;
           off/sd = median / 1.4826*MAD of precursor_error_ppm for timsTOF in train; add = -((err-off)/sd)^2/10, err clipped at +-20.
Score: z(-log rank) + 0.2*npx + 0.2*z(ll) + 0.1*mass (lever-lab weights). Lever lab on FRESHDEV (E5 base): bundle +0.0033, lo90 +0.0011.
Writes staged CSV + detail (keys follow the permutation), validates, replaces atomically; any exception raises and the caller restores V26e.
Usage: python3 bundle_overlay.py --test T --train TR --work W --np-tables P1 P2 --pinned PINNED"""
from __future__ import annotations
import argparse, csv, json, math, os, sys, time
from pathlib import Path
import numpy as np

ADDUCT_DM = {'[M+H]+': 1.007276, '[M-H]-': -1.007276, '[M+Na]+': 22.989218, '[M+NH4]+': 18.033823, '[M+K]+': 38.963158, '[M+CH2O2-H]-': 44.998201,
             '[M+Cl]-': 34.969402, '[M-H2O+H]+': -17.003289, '[M]+': -0.000549, '[2M+H]+': None, '[2M+Na]+': None, '[2M-H]-': None}


def z(x):
    x = np.asarray(x, float); return (x - x.mean()) / (x.std() + 1e-9) if len(x) > 1 else np.zeros(len(x))


def main():
    ap = argparse.ArgumentParser()
    for n in ('test', 'train', 'work', 'pinned'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--np-tables', type=Path, nargs='+', required=True); a = ap.parse_args()
    sys.path.insert(0, str(a.pinned)); t0 = time.monotonic()
    import polars as pl, lightgbm as lgb
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog('rdApp.*'); gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048, includeChirality=False)

    def fps(smiles):
        X = np.zeros((len(smiles), 2048), np.uint8); ok = np.zeros(len(smiles), bool); mass = np.full(len(smiles), np.nan)
        for i, s in enumerate(smiles):
            m = Chem.MolFromSmiles(s) if s else None
            if m is not None:
                X[i, list(gen.GetFingerprint(m).GetOnBits())] = 1; ok[i] = True; mass[i] = ExactMolWt(m)
        return X, ok, mass
    work = a.work; rows = list(csv.DictReader((work/'submission.csv').open())); details = [json.loads(l) for l in (work/'molecule_detail.jsonl').open() if l.strip()]
    assert [r['molecule_id'] for r in rows] == [d['molecule_id'] for d in details]
    lists = {r['molecule_id']: [s for s in r['smiles'].split(';') if s] for r in rows}
    # training data
    P = dict(objective='binary', learning_rate=0.08, num_leaves=63, min_data_in_leaf=50, feature_fraction=0.5, bagging_fraction=0.8, bagging_freq=1, seed=7,
             deterministic=True, num_threads=max(1, os.cpu_count() or 1), verbose=-1)
    tr = pl.read_parquet(a.train, columns=['inchikey14', 'normalized_smiles', 'ingest_lib', 'adduct', 'instrument_type', 'precursor_error_ppm'])
    e180 = tr.filter(pl.col('ingest_lib') == 'enveda-180')
    npk = set(); nps = []
    for f in a.np_tables:
        t = pl.read_parquet(f); kc = next(c for c in ('raw_key', 'ik14', 'inchikey14') if c in t.columns); sc = next(c for c in ('smiles', 'smiles_rd') if c in t.columns)
        npk |= set(t[kc].drop_nulls().to_list()); nps += t[sc].drop_nulls().to_list()
    neg = e180.unique('inchikey14').filter(~pl.col('inchikey14').is_in(list(npk)))['normalized_smiles'].to_list()
    rng = np.random.default_rng(11); pos = [nps[i] for i in rng.choice(len(nps), min(len(nps), 4*len(neg), 300000), replace=False)]
    Xp, okp, _ = fps(pos); Xn, okn, _ = fps(neg)
    m_np = lgb.train(P, lgb.Dataset(np.concatenate([Xp[okp], Xn[okn]]), np.r_[np.ones(okp.sum()), np.zeros(okn.sum())]), num_boost_round=200)
    adds = e180.group_by('adduct').len().sort('len', descending=True).head(8)['adduct'].to_list()
    obs = e180.group_by('inchikey14').agg(pl.col('normalized_smiles').first(), pl.col('adduct').unique())
    Xa, oka, _ = fps(obs['normalized_smiles'].to_list()); adl = obs['adduct'].to_list(); m_ad = []
    for ad in adds:
        y = np.array([ad in (x or []) for x in adl], float)[oka]; m_ad.append(lgb.train(P, lgb.Dataset(Xa[oka], y), num_boost_round=150))
    ts = e180.filter(pl.col('instrument_type') == 'timsTOF')['precursor_error_ppm'].drop_nulls().to_numpy()
    off = float(np.median(ts)) if len(ts) else 0.; sd = max(1.4826*float(np.median(np.abs(ts-off))), .5) if len(ts) else 3.
    # test-side information
    te = pl.read_parquet(a.test, columns=['molecule_id', 'precursor_mz', 'adduct'])
    q_add = {str(k): set(v) for k, v in te.group_by('molecule_id').agg(pl.col('adduct').unique()).iter_rows()}
    q_mass = {}
    for mid, prec, ad in te.iter_rows():
        dm = ADDUCT_DM.get(ad)
        if dm is not None and prec:
            q_mass.setdefault(str(mid), []).append(float(prec) - dm)
    q_mass = {k: float(np.median(v)) for k, v in q_mass.items()}
    cand = sorted({s for l in lists.values() for s in l}); Xc, okc, mc = fps(cand); ci = {s: i for i, s in enumerate(cand)}
    pnp = m_np.predict(Xc); npx = np.clip(np.log(pnp+1e-6)-np.log(1-pnp+1e-6), -3, 3); PA = np.clip(np.stack([m.predict(Xc) for m in m_ad], 1), 1e-4, 1-1e-4)
    out_rows, new_details, changed, used = [], [], 0, 0
    for r, d in zip(rows, details):
        mid = r['molecule_id']; L = lists[mid]; idx = [ci[s] for s in L]
        if len(L) < 3 or not all(okc[i] for i in idx):
            out_rows.append(r); new_details.append(d); continue
        A = q_add.get(mid, set()); ll = np.array([sum(np.log(PA[i, j]) if ad in A else np.log(1-PA[i, j]) for j, ad in enumerate(adds)) for i in idx])
        mass = np.zeros(len(L))
        if mid in q_mass:
            err = np.clip((mc[idx]-q_mass[mid])/q_mass[mid]*1e6, -20, 20); mass = -((err-off)/sd)**2/10.
        s = z(-np.log(np.arange(1, len(L)+1))) + 0.2*npx[idx] + 0.2*z(ll) + 0.1*mass
        tail = sorted(range(1, len(L)), key=lambda i: (-s[i], i)); nl = [L[0]] + [L[i] for i in tail]; used += 1; changed += nl != L
        key_by = dict(zip(d['smiles'], d['keys'])); nd = dict(d); nd['smiles'] = nl; nd['keys'] = [key_by[x] for x in nl]
        nr = dict(r); nr['smiles'] = ';'.join(nl); out_rows.append(nr); new_details.append(nd)
    st_csv, st_det = work/'submission.v26i.tmp', work/'molecule_detail.v26i.tmp'
    with st_csv.open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['molecule_id', 'smiles']); w.writeheader(); w.writerows(out_rows)
    st_det.write_text(''.join(json.dumps(x, ensure_ascii=False)+'\n' for x in new_details))
    chk = list(csv.DictReader(st_csv.open())); cd = [json.loads(l) for l in st_det.read_text().splitlines()]
    assert [x['molecule_id'] for x in chk] == [x['molecule_id'] for x in rows] == [x['molecule_id'] for x in cd]
    for x, y, b in zip(chk, cd, rows):
        sl = [s for s in x['smiles'].split(';') if s]; bl = [s for s in b['smiles'].split(';') if s]
        assert sl == y['smiles'] and set(sl) == set(bl) and sl[0] == bl[0] and len(set(y['keys'])) == len(y['keys'])
    os.replace(st_det, work/'molecule_detail.jsonl'); os.replace(st_csv, work/'submission.csv')
    audit = {'status': 'applied', 'molecules': len(rows), 'scored': used, 'lists_changed': changed, 'rank1_changed': 0, 'adducts': adds,
             'timsTOF_mass_offset_ppm': round(off, 3), 'timsTOF_mass_sd_ppm': round(sd, 3), 'weights': {'npx': 0.2, 'aprior': 0.2, 'mass': 0.1}, 'seconds': round(time.monotonic()-t0, 1)}
    (work/'v26i_bundle_audit.json').write_text(json.dumps(audit, indent=1)); print(json.dumps(audit))


if __name__ == '__main__':
    main()
