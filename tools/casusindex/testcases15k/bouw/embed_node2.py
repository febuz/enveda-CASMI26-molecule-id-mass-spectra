#!/usr/bin/env python3
"""PCA and t-SNE in 3D of the molecules of one test set (H or U), for every combination of four feature blocks (12-12-2026, node2 CPU).

Blocks (each reduced by PCA to at most 50 dimensions and scaled to total variance 1, so a combination weighs them equally):
  structuur   Morgan fingerprint of the TRUE structure, radius 2, 2048 bits, length-normalised
  chemie      15 descriptors of the true structure (mass, logP, TPSA, ring counts, element counts, ...), standardised
  spectrum    MS2 peaks in 1 Da bins, square root of the intensity, maximum over the molecule's spectra, length-normalised
  meting      adduct, polarity, collision energy, number of spectra and peaks, base-peak intensity, precursor m/z
No model score and no rank is used, so the maps do not depend on a notebook run.
Usage: embed_node2.py OUTDIR SET. Output: embed_<SET>.js = window.H_EMBED(<base64 gzip json>); coordinates are int16 in base64 (PC1-PC6, then t-SNE 1-3 per molecule).
"""
import base64
import gzip
import itertools
import json
import os
import sys
import time
from multiprocessing import get_context
from pathlib import Path

for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'POLARS_MAX_THREADS'):
    os.environ[v] = '2'
import numpy as np                                                    # noqa: E402

N = Path('/media/knight2/claude-data/knight1/testcases15k_20261212')
BLOCKS = ('structuur', 'chemie', 'spectrum', 'meting')
SEED, PERP, NPC = 20261212, 30, 6
X = {}


def block(m):
    from sklearn.decomposition import PCA
    m = np.asarray(m, np.float64)
    m = m - m.mean(0)
    if m.shape[1] > 50:
        m = PCA(50, svd_solver='randomized', random_state=SEED).fit_transform(m)
    return m / np.sqrt((m ** 2).sum() / len(m))


def embed(mask):
    """PCA and t-SNE of one combination; trustworthiness (15 neighbours, 1 = neighbourhoods fully kept) for both 3D maps."""
    from sklearn.decomposition import PCA
    from sklearn.manifold import TSNE, trustworthiness
    t0 = time.time()
    m = np.hstack([X[b] for i, b in enumerate(BLOCKS) if mask >> i & 1])
    p = PCA(min(50, m.shape[1]), svd_solver='full').fit(m)
    z = p.transform(m)
    t = TSNE(3, perplexity=PERP, init='pca', learning_rate='auto', random_state=SEED, max_iter=1000, n_jobs=2).fit_transform(z)
    q = [round(float(trustworthiness(m, y, n_neighbors=15)), 3) for y in (z[:, :3], t)]
    c = np.hstack([z[:, :NPC], t])
    s = np.abs(c).max(0)
    print(mask, q, round(time.time() - t0), 's', flush=True)
    return mask, {'xyz': base64.b64encode(np.round(c / s * 32000).astype('<i2').tobytes()).decode(),
                  'var': [round(float(x), 4) for x in p.explained_variance_ratio_[:NPC]], 'trust': q, 'dims': int(m.shape[1])}


def main():
    import polars as pl
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Crippen, Descriptors, rdFingerprintGenerator, rdMolDescriptors as D
    RDLogger.DisableLog('rdApp.*')
    out, S = Path(sys.argv[1]), sys.argv[2]
    H = N / S
    lab = pl.read_parquet(H / f'{S}_labels.parquet').sort('molecule_id')
    ids = lab['molecule_id'].to_list()
    at = {m: i for i, m in enumerate(ids)}
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    fp, de = np.zeros((len(ids), 2048)), []
    for i, s in enumerate(lab['smiles_truth']):
        m = Chem.MolFromSmiles(s)
        fp[i] = gen.GetFingerprintAsNumPy(m)
        n = {e: sum(a.GetSymbol() == e for a in m.GetAtoms()) for e in ('N', 'O', 'S')}
        de.append([Descriptors.ExactMolWt(m), Crippen.MolLogP(m), D.CalcTPSA(m), D.CalcNumHBD(m), D.CalcNumHBA(m), D.CalcNumRotatableBonds(m),
                   D.CalcNumRings(m), D.CalcNumAromaticRings(m), D.CalcFractionCSP3(m), m.GetNumHeavyAtoms(), n['N'], n['O'], n['S'],
                   sum(a.GetSymbol() in ('F', 'Cl', 'Br', 'I') for a in m.GetAtoms()), D.CalcNumHeterocycles(m)])
    fp /= np.maximum(np.linalg.norm(fp, axis=1, keepdims=True), 1e-9)
    de = np.array(de, float)
    sp, rows = np.zeros((len(ids), 1200)), {}
    for r in pl.read_parquet(H / f'{S}_test.parquet').iter_rows(named=True):
        i = at[r['molecule_id']]
        b = np.clip(np.asarray(r['ms2_mzs']).astype(int), 0, 1199)
        np.maximum.at(sp[i], b, np.sqrt(np.asarray(r['ms2_normalized_intensities'], float)))
        rows.setdefault(i, []).append((r['adduct'], r['ionization_mode'] == 'positive', float(np.mean(r['collision_energy_ev'])), len(r['ms2_mzs']), r['base_peak_intensity'], r['precursor_mz']))
    sp /= np.maximum(np.linalg.norm(sp, axis=1, keepdims=True), 1e-9)
    adducts = sorted({x[0] for v in rows.values() for x in v})
    ce = np.array([np.mean([x[2] for x in rows[i]]) for i in range(len(ids))])
    npk = np.array([np.mean([x[3] for x in rows[i]]) for i in range(len(ids))])
    bp = np.array([np.log10(max(x[4] for x in rows[i])) for i in range(len(ids))])
    cont = np.column_stack([ce, [len(rows[i]) for i in range(len(ids))], np.log(npk), bp, [rows[i][0][5] for i in range(len(ids))]])
    hot = np.array([[float(any(x[0] == a for x in rows[i])) for a in adducts] + [float(rows[i][0][1])] for i in range(len(ids))])
    z = lambda m: (m - m.mean(0)) / np.maximum(m.std(0), 1e-9)       # noqa: E731
    X.update(structuur=block(fp), chemie=block(z(de)), spectrum=block(sp), meting=block(np.hstack([z(cont), hot])))
    with get_context('fork').Pool(8) as pool:
        maps = dict(pool.imap_unordered(embed, range(15, 0, -1), chunksize=1))
    num = {'Massa (Da)': de[:, 0].round(2), 'logP': de[:, 1].round(2), 'TPSA (Å²)': de[:, 2].round(1), 'Ringen': de[:, 6], 'Fractie sp3': de[:, 8].round(3),
           'Draaibare bindingen': de[:, 5], 'Gem. botsingsenergie (eV)': ce.round(1), 'Gem. aantal pieken': npk.round(0), 'Basispiek (log10)': bp.round(2)}
    d = {'ids0': ids[0], 'n': len(ids), 'blocks': BLOCKS, 'maps': {str(k): maps[k] for k in sorted(maps)}, 'num': {k: v.tolist() for k, v in num.items()},
         'npc': NPC, 'perplexity': PERP, 'seed': SEED, 'test_sha256': json.loads((H / 'receipt.json').read_text())['sha256'][f'{S}_test.parquet']}
    txt = base64.b64encode(gzip.compress(json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0)).decode()
    (out / f'embed_{S}.js').write_text(f'window.H_EMBED("{txt}");\n')
    print(json.dumps({'embed_mb': round(len(txt) / 1e6, 2), 'moleculen': len(ids), 'adducten': adducts}))


if __name__ == '__main__':
    main()
