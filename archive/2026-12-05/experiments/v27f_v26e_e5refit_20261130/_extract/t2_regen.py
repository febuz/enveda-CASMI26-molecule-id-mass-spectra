"""T2 regeneration test (pre-registered 23-11, AUDIT; chapter 88 T2): query-conditioned bidirectional derivatization.
For every NP DEV identity: find its top-k spectral analogs in a library that contains NO spectrum of any DEV identity (nor of
their stereo-free canonical twins), apply mass-gated NP tailoring transforms (forward and reverse, 1 or 2 steps) to the
analog structures, and check whether the truth's official key (identity() = scorer key) is regenerated. Also counts the
candidates this adds per molecule. Own SMARTS from NP tailoring chemistry (Walsh 2023; Thibodeaux et al. 2007).
Kaggle CPU, no pandas. Attribution: Claude (Opus 5.5), 23-11.
"""
from pathlib import Path
import argparse, collections, json, sys, time, importlib.util
from multiprocessing import Pool
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow.parquet as pq


M = {'H': 1.00782503207, 'C': 12.0, 'O': 15.99491461956, 'N': 14.0030740048, 'S': 31.97207100}
def dm(add='', rem=''):
    def mass(f):
        import re
        return sum(M[e]*(int(n) if n else 1) for e, n in re.findall(r'([A-Z][a-z]?)(\d*)', f))
    return mass(add)-mass(rem)

HEX = 'C1OC(CO)C(O)C(O)C1O'; DHX = 'C1OC(C)C(O)C(O)C1O'; PEN = 'C1OCC(O)C(O)C1O'; GLA = 'C1OC(C(=O)O)C(O)C(O)C1O'
ACYL = {'acetyl': ('C(=O)[CH3]', 'C2H2O'), 'malonyl': ('C(=O)CC(=O)O', 'C3H2O3'), 'coumaroyl': ('C(=O)C=Cc1ccc(O)cc1', 'C9H6O2'),
        'caffeoyl': ('C(=O)C=Cc1ccc(O)c(O)c1', 'C9H6O3'), 'feruloyl': ('C(=O)C=Cc1ccc(O)c(OC)c1', 'C10H8O3'), 'galloyl': ('C(=O)c1cc(O)c(O)c(O)c1', 'C7H4O4')}
SUG = {'hexose': (HEX, 'C6H10O5'), 'deoxyhexose': (DHX, 'C6H10O4'), 'pentose': (PEN, 'C5H8O4'), 'glucuronide': (GLA, 'C6H8O6')}
RX = {   # name: (reaction SMARTS, delta mass)
    'hydroxylation_ar': ('[cH:1]>>[c:1]O', dm('O')),
    'hydroxylation_aliph': ('[CX4;H1,H2;!$(C[O,N,S]):1]>>[C:1]O', dm('O')),
    'dehydroxylation_ar': ('[c:1][OX2H1]>>[c:1]', -dm('O')),
    'o_methylation': ('[OX2H:1][#6:2]>>[#6:2][O:1]C', dm('CH2')),
    'o_demethylation': ('[CH3][OX2:1][#6:2]>>[#6:2][OX2H:1]', -dm('CH2')),
    'n_methylation': ('[NX3;H1,H2;!$(NC=O):1]>>[N:1]C', dm('CH2')),
    'n_demethylation': ('[CH3][NX3:1]>>[N:1]', -dm('CH2')),
    'c_methylation_ar': ('[cH:1]>>[c:1]C', dm('CH2')),
    'c_demethylation_ar': ('[c:1][CH3]>>[c:1]', -dm('CH2')),
    'hydrogenation_cc': ('[C:1]=[C:2]>>[C:1][C:2]', dm('H2')),
    'dehydrogenation_cc': ('[CX4;!H0:1][CX4;!H0:2]>>[C:1]=[C:2]', -dm('H2')),
    'keto_reduction': ('[#6:3][CX3:1](=[OX1:2])[#6:4]>>[#6:3][C:1]([O:2])[#6:4]', dm('H2')),
    'alcohol_oxidation': ('[CX4;H1,H2:1][OX2H1:2]>>[C:1]=[O:2]', -dm('H2')),
    'hydration': ('[C:1]=[C:2]>>[C:1][C:2]O', dm('H2O')),
    'dehydration': ('[CX4:1]([OX2H1])[CX4;!H0:2]>>[C:1]=[C:2]', -dm('H2O')),
    'ch2_to_co': ('[CH2;!R:1]([#6:2])[#6:3]>>[C:1](=O)([#6:2])[#6:3]', dm('O')-dm('H2')),
    'ch3_to_cooh': ('[CH3:1][#6:2]>>[C:1](=O)(O)[#6:2]', dm('O2')-dm('H2')),
    'o_sulfation': ('[OX2H:1][c:2]>>[c:2][O:1]S(=O)(=O)O', dm('SO3')),
    'desulfation': ('[c:2][O:1]S(=O)(=O)[OX2H1]>>[c:2][O:1]', -dm('SO3')),
    'o_prenylation': ('[OX2H:1][#6:2]>>[#6:2][O:1]CC=C(C)C', dm('C5H8')),
    'c_prenylation_ar': ('[cH:1]>>[c:1]CC=C(C)C', dm('C5H8')),
    'o_deprenylation': ('[#6:2][O:1][CH2][CH]=C([CH3])[CH3]>>[#6:2][O:1]', -dm('C5H8')),
    'c_deprenylation_ar': ('[c:1][CH2][CH]=C([CH3])[CH3]>>[c:1]', -dm('C5H8')),
}
for n, (g, f) in SUG.items():
    RX['o_'+n] = (f'[OX2H:1][#6:2]>>[#6:2][O:1]{g}', dm(f))
    RX['de_'+n] = (f'[#6:2][OX2:1]{g}>>[#6:2][O:1]', -dm(f))
for n, (g, f) in ACYL.items():
    RX['o_'+n] = (f'[OX2H:1][#6:2]>>[#6:2][O:1]{g}', dm(f))
    RX['de_'+n] = (f'[#6:2][OX2:1]{g}>>[#6:2][O:1]', -dm(f))
NAMES = sorted(RX); DELTA = np.array([RX[n][1] for n in NAMES])
_R = None


def _init():
    global _R
    from rdkit import RDLogger
    from rdkit.Chem import AllChem
    RDLogger.DisableLog('rdApp.*'); _R = {n: AllChem.ReactionFromSmarts(RX[n][0]) for n in NAMES}


def canon(smi):   # stereo-free canonical SMILES (twin exclusion; fast, no tautomer step)
    from rdkit import Chem
    m = Chem.MolFromSmiles(smi or '')
    if m is None:
        return None
    Chem.RemoveStereochemistry(m); return Chem.MolToSmiles(m, isomericSmiles=False)


def apply(smi, names, max_sites=3):
    from rdkit import Chem
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return []
    Chem.RemoveStereochemistry(m); out = []
    from rdkit.Chem.Descriptors import ExactMolWt
    m0 = ExactMolWt(m)
    for n in names:
        seen = set()
        for prods in _R[n].RunReactants((m,), maxProducts=6*max_sites):
            p = prods[0]
            try:
                Chem.SanitizeMol(p); s = Chem.MolToSmiles(p, isomericSmiles=False)
            except Exception:
                continue
            if '.' in s or abs(ExactMolWt(p)-m0-RX[n][1]) > 1e-3:   # partial group match (fragment or dropped atoms): not a clean transform
                continue
            if s not in seen:
                seen.add(s); out.append((s, n))
            if len(seen) >= max_sites:
                break
    return out


def work(job):
    """job = (truth_key, truth_mass, [(src_smiles, src_mass, src_rank)]) -> per k: regenerated 1/2-step, products"""
    from numeric_contract import identity
    from rdkit.Chem.Descriptors import ExactMolWt
    from rdkit import Chem
    key, mt, srcs = job; tol = 10e-6*mt; res = {}; how = {}
    prod1, prod2 = {}, {}   # official key -> min source rank
    for smi, ms, rank in srcs:
        need = mt-ms
        one = [NAMES[i] for i in np.flatnonzero(np.abs(DELTA-need) <= tol)]
        for s, n in apply(smi, one):
            m1 = Chem.MolFromSmiles(s)
            if m1 is None or abs(ExactMolWt(m1)-mt) > tol:   # exact mass check (guards template H-count artefacts)
                continue
            k = identity(s)
            if k:
                prod1[k[0]] = min(prod1.get(k[0], 99), rank)
                if k[0] == key:
                    how[n] = min(how.get(n, 99), rank)
        # two steps: pairs whose deltas sum to the need (first step mass-feasible)
        pairs = [(NAMES[i], NAMES[j]) for i in range(len(NAMES)) for j in range(len(NAMES)) if abs(DELTA[i]+DELTA[j]-need) <= tol]
        firsts = sorted({p[0] for p in pairs})
        if firsts and rank < 20:   # two-step only for the top-20 sources (bounded cost)
            for s1, n1 in apply(smi, firsts, max_sites=2):
                seconds = [b for a_, b in pairs if a_ == n1]
                for s2, _ in apply(s1, seconds, max_sites=2):
                    m2 = Chem.MolFromSmiles(s2)
                    if m2 is not None and abs(ExactMolWt(m2)-mt) <= tol:
                        k = identity(s2)
                        if k:
                            prod2[k[0]] = min(prod2.get(k[0], 99), rank)
    for kk in (1, 5, 20, 80):
        p1 = {k for k, r in prod1.items() if r < kk}; p2 = {k for k, r in prod2.items() if r < kk} | p1
        res[kk] = {'hit1': key in p1, 'hit2': key in p2, 'n1': len(p1), 'n2': len(p2)}
    return key, res, how


def main():
    ap = argparse.ArgumentParser()
    for n in ('train', 'keys', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--k', type=int, default=80); ap.add_argument('--workers', type=int, default=4); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic(); log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    from numeric_contract import spectral_matrix
    from rdkit.Chem.Descriptors import ExactMolWt
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    dev = set(json.loads(a.keys.read_text()))
    meta = pl.read_parquet(a.train, columns=['inchikey14', 'normalized_smiles', 'ionization_mode', 'ingest_lib']).with_row_index('row_id')
    truth_smiles = dict(meta.filter(pl.col('inchikey14').is_in(list(dev))).group_by('inchikey14').agg(pl.col('normalized_smiles').first()).iter_rows())
    pri = pl.when(pl.col('ingest_lib') == 'enveda-np-examples').then(0).when(pl.col('ingest_lib') == 'enveda-180').then(1).otherwise(2)
    q = (meta.filter(pl.col('inchikey14').is_in(list(dev))).with_columns(pri.alias('_p')).sort(['_p', 'row_id'])   # any library (the DEV identities are absent from the search library)
             .group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(3).drop('_p'))
    lib = meta.filter(~pl.col('inchikey14').is_in(list(dev))).group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(1)
    twins = {canon(s) for s in truth_smiles.values()} - {None}
    uniq = lib['normalized_smiles'].unique().to_list()
    with Pool(a.workers) as pool:
        can = dict(zip(uniq, pool.map(canon, uniq, chunksize=4000)))
    lib = lib.filter(~pl.col('normalized_smiles').replace_strict(can, default=None).is_in(list(twins)))
    log(stage='sets', dev=len(dev), truths_with_smiles=len(truth_smiles), query_spectra=q.height, library=lib.height)
    need = np.sort(np.concatenate([q['row_id'].to_numpy(), lib['row_id'].to_numpy()])); spec = {}
    off = 0
    for b in pq.ParquetFile(a.train).iter_batches(batch_size=16384, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
        n = len(b); lo, hi = np.searchsorted(need, off), np.searchsorted(need, off+n)
        if hi > lo:
            t = b.take(need[lo:hi]-off)
            for rid, m_, v_, p_ in zip(need[lo:hi], t.column(0).to_pylist(), t.column(1).to_pylist(), t.column(2).to_pylist()):
                spec[int(rid)] = (m_ or [], v_ or [], p_)
        off += n
    lrows = lib['row_id'].to_list(); LT = spectral_matrix(spec[r] for r in lrows).T.tocsr()
    lmode = lib['ionization_mode'].to_numpy(); lsmi = lib['normalized_smiles'].to_list(); lkey = lib['inchikey14'].to_numpy()
    log(stage='library_matrix', shape=list(LT.shape), nnz=int(LT.nnz))
    jobs = []
    for key, g in q.group_by('inchikey14'):
        key = key[0]; ts = truth_smiles.get(key); tm = Chem.MolFromSmiles(ts) if ts else None
        if tm is None:
            continue
        best = {}
        Q = spectral_matrix(spec[r] for r in g['row_id'].to_list())
        for i, mode in enumerate(g['ionization_mode'].to_list()):
            sc = (Q[i]@LT).toarray().ravel(); sc[lmode != mode] = 0.
            for j in np.argsort(-sc)[:4*a.k]:
                if sc[j] > best.get(lkey[j], (0, None))[0]:
                    best[lkey[j]] = (float(sc[j]), int(j))
        top = sorted(best.values(), reverse=True)[:a.k]; srcs = []
        for rank, (_, j) in enumerate(top):
            sm = Chem.MolFromSmiles(lsmi[j])
            if sm is not None:
                srcs.append((lsmi[j], ExactMolWt(sm), rank))
        jobs.append((key, ExactMolWt(tm), srcs))
    log(stage='analogs', identities=len(jobs))
    rows = []; hows = []
    with Pool(a.workers, initializer=_init) as pool:
        for i, (key, res, how) in enumerate(pool.imap_unordered(work, jobs, chunksize=2)):
            rows.append({'key': key, **{f'{x}@{k}': v[x] for k, v in res.items() for x in ('hit1', 'hit2', 'n1', 'n2')}}); hows.append(how)
            if i % 50 == 0:
                log(stage='progress', done=i+1, of=len(jobs))
    R = pl.DataFrame(rows); rep = {'identities': R.height, 'transforms': len(NAMES), 'reference_broad_coconut_1step': 0.25}
    for k in (1, 5, 20, 80):
        rep[f'k{k}'] = {'regen_1step': float(R[f'hit1@{k}'].mean()), 'regen_le2step': float(R[f'hit2@{k}'].mean()),
                        'cands_1step_median': float(R[f'n1@{k}'].median()), 'cands_1step_p90': float(R[f'n1@{k}'].quantile(.9)),
                        'cands_le2_median': float(R[f'n2@{k}'].median()), 'cands_le2_p90': float(R[f'n2@{k}'].quantile(.9))}
    rep['truth_hits_by_transform_k80_1step'] = dict(collections.Counter(n for h in hows for n, r in h.items() if r < 80).most_common())
    k80 = rep['k80']; rep['rule_pass'] = bool((k80['regen_1step'] >= .30 or k80['regen_le2step'] >= .40) and k80['cands_1step_median'] <= 30)
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = 'pandas' in sys.modules
    R.write_parquet(a.out/'t2_per_identity.parquet'); (a.out/'t2_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **{k: v for k, v in rep.items() if k.startswith('k') or k == 'rule_pass'})


if __name__ == '__main__':
    sys.exit(main())
