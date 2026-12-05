"""M8 feasibility: spectrum-directed analogue expansion (Claude, 28-11). Upper bound before building a generator.
Principle (molecular networking): structurally related molecules share fragments/neutral losses; the mass difference between
spectral neighbours is usually a biotransformation. M8 would (1) retrieve the query's spectral neighbours in the train library,
(2) apply data-mined transformation rules that bridge the exact formula difference, giving few, mass-exact candidates per query.
This script measures reachability: for held-out queries, does a top-k spectral neighbour exist whose formula difference to the
truth is a mined rule and whose structure is related (Morgan Tanimoto >= tau)?
Library: train identities minus the L350-F hold-out (FRESHDEV + NP-DEV), per polarity; vectors = sqrt-intensity fragment bins
(0.5 Da, < 1500) + neutral-loss bins (0.5 Da, < 500), L2-normalised, summed over an identity's spectra.
Rule mining: 30k random library identities as pseudo-queries -> top-5 neighbours (self excluded) -> formula differences of pairs
with Tanimoto >= 0.4 -> rule set = the 200 most frequent non-zero differences.
Pre-registered gate (AUDIT 28-11 17:05Z): go to the M8 generator if NP-DEV reachability (k=20, tau=0.5, top-200 rules, delta != 0)
>= 15%. Usage: python3 m8_feasibility.py"""
from __future__ import annotations
import json, re, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
import scipy.sparse as sp
assert 'pandas' not in sys.modules
T0 = time.monotonic(); OUT = Path('/mnt/pmem1/casmi26/runs/m8'); OUT.mkdir(parents=True, exist_ok=True)
SRC = Path('/mnt/pmem1/casmi26/src'); NFB, NNB = 3000, 1000


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}, default=float), flush=True)


def formula_counts(f):
    c = Counter()
    for el, n in re.findall(r'([A-Z][a-z]?)(\d*)', f or ''):
        c[el] += int(n) if n else 1
    return c


def delta(fa, fb):   # formula(a) - formula(b) as a canonical string
    ca, cb = formula_counts(fa), formula_counts(fb); d = {e: ca[e]-cb[e] for e in set(ca) | set(cb) if ca[e] != cb[e]}
    return ' '.join(f"{e}{v:+d}" for e, v in sorted(d.items())) or '0'


def fps(smis):
    from rdkit import Chem, RDLogger, DataStructs
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*'); g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048); out = []
    for s in smis:
        m = Chem.MolFromSmiles(s) if s else None; out.append(DataStructs.BitVectToText(g.GetFingerprint(m)) if m is not None else None)
    return out


def tani(a, b):
    if a is None or b is None:
        return 0.
    x = np.frombuffer(a.encode(), np.uint8) == 49; y = np.frombuffer(b.encode(), np.uint8) == 49
    u = (x | y).sum(); return float((x & y).sum()/u) if u else 0.


def main():
    hold = set(json.loads((SRC/'holdout_freshdev_npdev.json').read_text()))
    t = pl.scan_parquet('/home/knight2/casmi26/data/train.parquet').with_row_index('row').select(
        'row', 'inchikey14', 'molecular_formula', 'normalized_smiles', 'precursor_mz', 'ionization_mode', 'ms2_mzs', 'ms2_normalized_intensities').collect()
    t = t.with_columns((pl.col('ionization_mode').str.to_lowercase() == 'positive').alias('pos'))
    idt = t.group_by('inchikey14').agg(pl.col('molecular_formula').first(), pl.col('normalized_smiles').first()).with_row_index('iid')
    t = t.join(idt.select('inchikey14', 'iid'), on='inchikey14')
    e = t.select('row', 'iid', 'pos', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities').explode(['ms2_mzs', 'ms2_normalized_intensities']).drop_nulls('ms2_mzs')
    e = e.with_columns(pl.col('ms2_normalized_intensities').clip(0, None).sqrt().alias('w'), (pl.col('ms2_mzs')*2).floor().cast(pl.Int32).alias('fb'),
                       ((pl.col('precursor_mz')-pl.col('ms2_mzs'))*2).floor().cast(pl.Int32).alias('nl'))
    log(stage='peaks', peaks=e.height, identities=idt.height)
    n_id = idt.height; mats = {}
    for pol in (True, False):
        ep = e.filter(pl.col('pos') == pol)
        f = ep.filter((pl.col('fb') >= 0) & (pl.col('fb') < NFB)); nlx = ep.filter((pl.col('nl') > 1) & (pl.col('nl') < NNB))
        rows = np.r_[f['iid'].to_numpy(), nlx['iid'].to_numpy()]; cols = np.r_[f['fb'].to_numpy(), NFB+nlx['nl'].to_numpy()]
        vals = np.r_[f['w'].to_numpy(), nlx['w'].to_numpy()].astype(np.float32)
        M = sp.csr_matrix((vals, (rows, cols)), shape=(n_id, NFB+NNB)); nr = np.sqrt(M.multiply(M).sum(1)).A1; nr[nr == 0] = 1
        mats[pol] = sp.diags(1/nr) @ M; log(stage='matrix', pos=pol, nnz=M.nnz)
    keys = idt['inchikey14'].to_list(); form = idt['molecular_formula'].to_list(); smi = idt['normalized_smiles'].to_list()
    is_hold = np.array([k in hold for k in keys]); has = {p: np.asarray(mats[p].getnnz(1) > 0) for p in mats}
    lib_mask = {p: has[p] & ~is_hold for p in mats}
    def topk(pol, qvec_rows, k, exclude=None):
        L = mats[pol]; S = (L @ qvec_rows.T).toarray(); S[~lib_mask[pol]] = -1
        if exclude is not None:
            S[exclude, np.arange(len(exclude))] = -1
        idx = np.argpartition(-S, k, axis=0)[:k]; sc = np.take_along_axis(S, idx, 0); o = np.argsort(-sc, 0)
        return np.take_along_axis(idx, o, 0).T, np.take_along_axis(sc, o, 0).T
    # rule mining on random library identities
    rng = np.random.default_rng(20261128); pairs = []
    for pol in (True, False):
        cand = np.flatnonzero(lib_mask[pol]); samp = rng.choice(cand, min(15000, len(cand)), replace=False)
        for i in range(0, len(samp), 1500):
            s = samp[i:i+1500]; nb, sc = topk(pol, mats[pol][s], 5, exclude=s)
            for q, row, scr in zip(s, nb, sc):
                pairs += [(int(q), int(n), float(c)) for n, c in zip(row, scr) if c > 0.5]
    log(stage='mining_pairs', pairs=len(pairs))
    need = sorted({i for p in pairs for i in p[:2]})
    with Pool(64) as pool:
        fp_list = [x for part in pool.map(fps, [[smi[i] for i in need[j:j+2000]] for j in range(0, len(need), 2000)]) for x in part]
    FP = dict(zip(need, fp_list))
    rule_c = Counter(delta(form[a], form[b]) for a, b, _ in pairs if tani(FP[a], FP[b]) >= 0.4)
    rules200 = [r for r, _ in rule_c.most_common() if r != '0'][:200]; rules50 = set(rules200[:50]); rules200 = set(rules200)
    log(stage='rules', related_pairs=sum(rule_c.values()), top=rule_c.most_common(25))
    # queries: NP-DEV and FRESHDEV held-out identities, using their own (held-out) spectra
    res = {}
    for name, gfile in (('NP-DEV', 'groups_npdev.parquet'), ('FRESHDEV', None)):
        G = pl.read_parquet(SRC/gfile) if gfile else pl.concat([pl.read_parquet(SRC/f'groups_eval{i}.parquet') for i in (0, 1)])
        qk = [k for k in G['key'].to_list() if k in set(keys)]; kid = {k: i for i, k in enumerate(keys)}; qi = np.array([kid[k] for k in qk])
        stats = Counter(); n = 0; nb_all = {}
        for pol in (True, False):
            sel = qi[has[pol][qi]]
            if pol is False:
                sel = np.array([q for q in sel if not has[True][q]])   # one polarity per query, positive preferred
            if len(sel) == 0:
                continue
            nb, sc = topk(pol, mats[pol][sel], 20)
            for q, row in zip(sel, nb):
                nb_all[int(q)] = [int(x) for x in row]
        need2 = sorted(set(nb_all) | {x for v in nb_all.values() for x in v} - set(FP))
        with Pool(64) as pool:
            for j, part in enumerate(pool.map(fps, [[smi[i] for i in need2[j:j+2000]] for j in range(0, len(need2), 2000)])):
                FP.update(dict(zip(need2[j*2000:(j+1)*2000], part)))
        for q, row in nb_all.items():
            n += 1
            for k in (5, 20):
                for tau in (0.4, 0.5, 0.6):
                    for rn, rs in (('top50', rules50), ('top200', rules200)):
                        hit = any(tani(FP[q], FP[x]) >= tau and delta(form[q], form[x]) in rs for x in row[:k])
                        stats[f'k{k}_tau{tau}_{rn}'] += hit
                    stats[f'k{k}_tau{tau}_isomer_neighbour'] += any(tani(FP[q], FP[x]) >= tau and delta(form[q], form[x]) == '0' for x in row[:k])
            stats['best_neighbour_tanimoto_ge_0.7'] += max(tani(FP[q], FP[x]) for x in row) >= 0.7
        res[name] = {'queries': n, **{k: round(v/max(n, 1), 4) for k, v in sorted(stats.items())}}
        log(stage='reachability', set=name, queries=n)
    gate = res.get('NP-DEV', {}).get('k20_tau0.5_top200', 0) >= 0.15
    rep = {'reachability': res, 'top_rules': rule_c.most_common(60), 'gate': 'NP-DEV k20 tau0.5 top200 >= 0.15', 'gate_passed': gate, 'seconds': round(time.monotonic()-T0)}
    (OUT/'feasibility.json').write_text(json.dumps(rep, indent=1, default=float)); log(stage='done', gate_passed=gate, reach=res)


if __name__ == '__main__':
    main()
