"""M1 (plan 23-11, H1): how much of class 3 can an own PubChem channel reach, and how well can it be pre-ranked?
For NP DEV identities (fold-safe for FPNet) and enveda-np-examples identities: coverage of the truth (standard InChIKey14) in
the own PubChem layer within +-10/20 ppm of its exact mass; window sizes; rank of the truth under (a) documentation prior,
(b) fold-safe FPNet probability-Tanimoto (mean over the identity's spectra), (c) z(fp) + w*pop; recall@K; the current X7
emulation (30k cap by pop, FPNet top-150); the oracle-formula subset (how far a formula filter shrinks the window).
Kaggle CPU, no pandas. Attribution: Claude (Opus 5.5), 23-11.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from rdkit import Chem, RDLogger
from rdkit.Chem import rdFingerprintGenerator
from rdkit.Chem.Descriptors import ExactMolWt
from rdkit.Chem.rdMolDescriptors import CalcMolFormula

RDLogger.DisableLog('rdApp.*'); KS = (1, 25, 150, 500, 1000, 3000)
GEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)


def ce_value(x):   # collision energy can be a scalar or a list (ramp): use the mean of the finite values
    try:
        if isinstance(x, (list, tuple)) or hasattr(x, '__len__') and not isinstance(x, (str, bytes)):
            v = [float(y) for y in x if y is not None]
            v = [y for y in v if np.isfinite(y)]
            return float(np.mean(v)) if v else np.nan
        return float(x) if x is not None and np.isfinite(float(x)) else np.nan
    except (TypeError, ValueError):
        return np.nan


def fpnet(fpdir):
    from fpnet_train import MLP, PeakTransformer, peaks_of, NPEAK
    cfg = json.loads((fpdir/'fpnet_config.json').read_text()); mods = []
    for name, klass in (('mlp', MLP), ('tf', PeakTransformer)):
        p = fpdir/f'fpnet_{name}.pt'
        if p.exists():
            m = klass(cfg['meta_dim'], **(cfg.get('arch') or {}).get(name, {})); m.load_state_dict(torch.load(p, map_location='cpu', weights_only=True)); m.eval(); mods.append(m)
    ad = {x: i for i, x in enumerate(cfg['adducts'])}

    def probs(rows):
        M = np.zeros((len(rows), NPEAK), np.float32); V = np.zeros_like(M); P = np.zeros(len(rows), np.float32); MT = np.zeros((len(rows), cfg['meta_dim']), np.float32)
        for i, r in enumerate(rows):
            pm, pv = peaks_of(r['ms2_mzs'] or [], r['ms2_normalized_intensities'] or [], r['precursor_mz']); M[i, :len(pm)] = pm; V[i, :len(pv)] = pv; P[i] = r['precursor_mz']
            ce = ce_value(r.get('collision_energy_ev'))
            MT[i, :4] = [P[i]/1000., 1. if str(r['ionization_mode']).lower() == 'positive' else -1., 0. if np.isnan(ce) else ce/100., float(np.isnan(ce))]
            MT[i, 4+ad.get(r['adduct'], len(cfg['adducts']))] = 1.
        keep = V.max(1) > 0
        if not keep.any() or not mods:
            return None
        with torch.no_grad():
            return np.mean([torch.sigmoid(m(*(torch.from_numpy(x[keep]) for x in (M, V, MT, P)))).mean(0).numpy() for m in mods], 0)
    return probs


def rank_of(score, t):   # 1-based rank of index t (ties counted against the truth)
    return int((score > score[t]).sum() + (score[[i for i in range(len(score)) if i != t]] == score[t]).sum() + 1) if len(score) else None


def main():
    ap = argparse.ArgumentParser()
    for n in ('layer', 'train', 'fpnet', 'keys', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    excl = set(json.loads((a.fpnet/'fpnet_excluded_identities.json').read_text())); dev = set(json.loads(a.keys.read_text()))
    cols = ['inchikey14', 'normalized_smiles', 'molecular_formula', 'ingest_lib', 'adduct', 'ionization_mode', 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']
    cols = [c for c in cols if c in pl.read_parquet_schema(a.train)]
    meta = pl.read_parquet(a.train, columns=['inchikey14', 'ingest_lib'])
    npx = set(meta.filter(pl.col('ingest_lib') == 'enveda-np-examples')['inchikey14'].unique().to_list()); del meta
    want = dev | npx
    df = pl.read_parquet(a.train, columns=cols).filter(pl.col('inchikey14').is_in(list(want)))
    if 'collision_energy_ev' not in df.columns:
        df = df.with_columns(pl.lit(None, pl.Float64).alias('collision_energy_ev'))
    probs = fpnet(a.fpnet); ids = []
    for (k,), g in df.group_by(['inchikey14']):
        smi = g['normalized_smiles'][0]; m = Chem.MolFromSmiles(smi or '')
        if m is None:
            continue
        ids.append({'key': k, 'smiles': smi, 'formula': g['molecular_formula'][0] if 'molecular_formula' in g.columns else CalcMolFormula(m), 'mass': ExactMolWt(m),
                    'pop_set': 'NP_DEV' if k in dev else 'NP_EXAMPLES', 'fp_safe': k in excl, 'rows': g.head(3).to_dicts()})
    log(stage='identities', n=len(ids), dev=sum(i['pop_set'] == 'NP_DEV' for i in ids), npx=sum(i['pop_set'] == 'NP_EXAMPLES' for i in ids))
    ids.sort(key=lambda x: x['mass']); shard = {}; res = []
    for it in ids:
        for ppm in (10, 20):
            tol = it['mass']*ppm*1e-6; frames = []
            for lo in sorted({int((it['mass']-tol)//50*50), int((it['mass']+tol)//50*50)}):
                if lo not in shard:
                    f = a.layer/f'pubchem_own_{lo:04d}.parquet'
                    if len(shard) > 2:
                        shard.pop(next(iter(shard)))
                    shard[lo] = pl.read_parquet(f, columns=['ik14', 'mono_mass', 'pop', 'smiles']) if f.exists() else None
                if shard[lo] is not None:
                    frames.append(shard[lo].filter((pl.col('mono_mass') - it['mass']).abs() <= tol))
            w = pl.concat(frames) if frames else pl.DataFrame({'ik14': [], 'mono_mass': [], 'pop': [], 'smiles': []})
            row = {'key': it['key'], 'set': it['pop_set'], 'fp_safe': it['fp_safe'], 'ppm': ppm, 'window': w.height, 'present': bool(it['key'] in set(w['ik14'].to_list()))}
            if row['present'] and ppm == 10:
                t = w['ik14'].to_list().index(it['key']); pop = w['pop'].to_numpy().astype(float); row['rank_pop'] = rank_of(pop, t)
                # X7 emulation: 30k cap by pop
                row['x7_capped_out'] = bool(w.height > 30000 and (pop > pop[t]).sum() >= 30000)
                pr = probs(it['rows']) if it['fp_safe'] else None
                if pr is not None:
                    psum = float(pr.sum()); sc = np.zeros(w.height); forms = []
                    for i, s in enumerate(w['smiles'].to_list()):
                        mm = Chem.MolFromSmiles(s or '')
                        if mm is None:
                            sc[i] = -1.; forms.append(None); continue
                        on = list(GEN.GetFingerprint(mm).GetOnBits()); inter = float(pr[on].sum()); sc[i] = inter/(psum+len(on)-inter+1e-6); forms.append(CalcMolFormula(mm))
                    row['rank_fp'] = rank_of(sc, t); z = (sc-sc.mean())/(sc.std()+1e-9)
                    for wv in (.1, .15, .3):
                        row[f'rank_fp_pop{wv}'] = rank_of(z+wv*pop, t)
                    same = np.asarray([f == it['formula'] for f in forms]); row['same_formula'] = int(same.sum())
                    if same[t]:
                        idx = np.flatnonzero(same); row['rank_fp_formula'] = rank_of(sc[idx], int(np.flatnonzero(idx == t)[0]))
                        row['rank_fp_pop_formula'] = rank_of((z+.15*pop)[idx], int(np.flatnonzero(idx == t)[0]))
            res.append(row)
        if len(res) % 100 == 0:
            log(stage='progress', done=len(res)//2, of=len(ids))
    R = pl.DataFrame(res); rep = {'seconds': None}
    for setname in ('NP_DEV', 'NP_EXAMPLES'):
        for ppm in (10, 20):
            d = R.filter((pl.col('set') == setname) & (pl.col('ppm') == ppm))
            if not d.height:
                continue
            e = {'identities': d.height, 'coverage': float(d['present'].mean()), 'window_median': float(d['window'].median()), 'window_p90': float(d['window'].quantile(.9))}
            if ppm == 10:
                pres = d.filter(pl.col('present'))
                for col in [c for c in ('rank_pop', 'rank_fp', 'rank_fp_pop0.1', 'rank_fp_pop0.15', 'rank_fp_pop0.3', 'rank_fp_formula', 'rank_fp_pop_formula') if c in pres.columns]:
                    v = pres[col].drop_nulls().to_numpy()
                    if len(v):
                        e[col] = {'n': int(len(v)), **{f'recall@{k}': float((v <= k).mean()) for k in KS}, 'mrr25_within_window': float(np.where(v <= 25, 1/v, 0).mean())}
                if 'x7_capped_out' in pres.columns:
                    e['x7_capped_out_share'] = float(pres['x7_capped_out'].mean())
                if 'same_formula' in pres.columns:
                    e['same_formula_median'] = float(pres['same_formula'].drop_nulls().median() or 0)
            rep[f'{setname}_ppm{ppm}'] = e
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = 'pandas' in sys.modules
    R.write_parquet(a.out/'m1_per_identity.parquet'); (a.out/'m1_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **rep)


if __name__ == '__main__':
    sys.exit(main())
