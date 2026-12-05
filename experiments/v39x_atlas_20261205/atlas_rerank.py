"""V39x atlas step (Claude, 05-12; owner: "Gebruik de ICEBERG en GLACIER en ATLAS op kaggle"). Rules in PREREGISTRATION_V39X.md.

After the main driver wrote WORK/{submission.csv, molecule_detail.jsonl, submission_audit.json}:
  1. Atlas adduct per molecule from the CURRENT test parquet: the first view's adduct if the atlas serves it ([M+H]+/[M-H]-),
     else the first served adduct in file order; none -> abstain (engine list = main list).
  2. Query = the views with that adduct (file order, at most 4); peaks above precursor m/z + 0.5 dropped.
  3. Candidate prediction per model (ICEBERG, GLACIER): every atlas spectrum whose InChIKey first block equals the candidate's
     plain or metric key, each normalised to max 1, merged over collision energies by summing intensities at m/z rounded to
     4 decimals. Peaks above the candidate's [M+H]+/[M-H]- m/z + 0.5 dropped.
  4. Similarity = greedy cosine, sqrt intensities, |dm| <= 0.01 Da; per model the mean over the query views; candidate score =
     mean over the models that have a prediction.
  5. Scored candidates are reordered by (-score, main rank) WITHIN the positions they already hold; unscored candidates keep
     their main slot. Fewer than 2 scored -> abstain. Then fusion_cell.fuse_bundle (fixed RRF 7804457).
fp64, CPU, no pandas. Usage: python atlas_rerank.py --test T --work W --atlas DIR_WITH_atlas_receipt.json
"""
from __future__ import annotations
import argparse, csv, hashlib, json, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import atlas_lib

TOL = 0.01
MAX_VIEWS = 4
PROTON = 1.007276466812


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def greedy_cosine(q: np.ndarray, c: np.ndarray) -> float:
    """q, c: (n, 2) arrays [mz, sqrt-intensity]; greedy one-to-one matching by descending product within TOL."""
    if not len(q) or not len(c):
        return 0.0
    i = np.searchsorted(c[:, 0], q[:, 0] - TOL, 'left'); j = np.searchsorted(c[:, 0], q[:, 0] + TOL, 'right')
    pairs = [(q[a, 1]*c[b, 1], a, b) for a in range(len(q)) for b in range(i[a], j[a])]
    if not pairs:
        return 0.0
    pairs.sort(key=lambda x: (-x[0], x[1], x[2])); used_q, used_c, s = set(), set(), 0.0
    for p, a, b in pairs:
        if a not in used_q and b not in used_c:
            used_q.add(a); used_c.add(b); s += p
    return float(s/np.sqrt((q[:, 1]**2).sum()*(c[:, 1]**2).sum()))


def prep(mz, it, limit):
    mz = np.asarray(mz, np.float64); it = np.asarray(it, np.float64)
    keep = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz < limit)
    mz, it = mz[keep], it[keep]
    if not len(mz):
        return np.zeros((0, 2))
    o = np.argsort(mz, kind='stable'); return np.stack([mz[o], np.sqrt(it[o]/it.max())], axis=1)


def read_queries(test_path):
    import pyarrow.parquet as pq
    t = pq.read_table(test_path, columns=['molecule_id', 'precursor_mz', 'adduct', 'ms2_mzs', 'ms2_normalized_intensities']).to_pydict()
    per = defaultdict(list)
    for j, mid in enumerate(t['molecule_id']):
        per[mid].append(j)
    out = {}
    for mid, rows in per.items():
        ads = [t['adduct'][j] or '' for j in rows]
        served = [a for a in ads if a in atlas_lib.ADDUCTS]
        if not served:
            out[mid] = None; continue
        ad = ads[0] if ads[0] in atlas_lib.ADDUCTS else served[0]
        views = []
        for j in rows:
            if (t['adduct'][j] or '') != ad or len(views) == MAX_VIEWS:
                continue
            prec = t['precursor_mz'][j]
            v = prep(t['ms2_mzs'][j] or [], t['ms2_normalized_intensities'][j] or [], (float(prec) if prec else 1e9) + 0.5)
            if len(v):
                views.append(v)
        out[mid] = {'adduct': ad, 'views': views} if views else None
    return out


def identities(smiles, cache):
    if smiles not in cache:
        from rdkit import Chem, RDLogger
        RDLogger.DisableLog('rdApp.*')   # as the guard: TautomerEnumerator logs 'Can't kekulize mol' for rejected intermediate tautomers
        from rdkit.Chem import Descriptors, rdMolDescriptors
        from rdkit.Chem.MolStandardize import rdMolStandardize
        mol = Chem.MolFromSmiles(smiles); res = None
        if mol is not None:
            m2 = Chem.Mol(mol); Chem.RemoveStereochemistry(m2)
            res = {'formula': rdMolDescriptors.CalcMolFormula(mol), 'plain': (Chem.MolToInchiKey(m2) or '')[:14],
                   'metric': (Chem.MolToInchiKey(rdMolStandardize.TautomerEnumerator().Canonicalize(m2)) or '')[:14],
                   'mass': Descriptors.ExactMolWt(mol)}
        cache[smiles] = res
    return cache[smiles]


class Atlas:
    """Loads atlas files lazily; per (formula, adduct, model) a dict key14 -> merged prediction peaks (unprepared)."""
    def __init__(self, root: Path):
        self.root = root; rec = json.loads((root/'atlas_receipt.json').read_text())
        self.files = {(r['formula'], r['adduct'], r['model']): r for r in rec['files'] if r.get('status') == 'ok'}
        self.cache, self.loaded = {}, {}

    def predictions(self, formula, adduct, model):
        key = (formula, adduct, model)
        if key not in self.cache:
            r = self.files.get(key); merged = {}
            if r is not None:
                path = self.root/r['file']
                import gzip
                raw = gzip.decompress(path.read_bytes())
                if hashlib.sha256(raw).hexdigest() != r['sha256']:
                    raise ValueError(f'atlas bytes differ from the receipt: {r["file"]}')
                self.loaded[r['file']] = r['sha256']
                for meta, peaks in atlas_lib.parse_mgf(path):
                    k = meta.get('INCHIKEY', '')[:14]
                    if not k or not peaks:
                        continue
                    top = max(p[1] for p in peaks)
                    if top <= 0:
                        continue
                    acc = merged.setdefault(k, {})
                    for mz, it in peaks:
                        acc[round(mz, 4)] = acc.get(round(mz, 4), 0.0) + it/top
            self.cache[key] = merged
        return self.cache[key]


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ('test', 'work', 'atlas'):
        ap.add_argument('--'+k, required=True)
    a = ap.parse_args(argv); t0 = time.monotonic(); work = Path(a.work); atlas = Atlas(Path(a.atlas))
    detail = [json.loads(l) for l in (work/'molecule_detail.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    queries = read_queries(a.test); cache = {}
    st = {'molecules': len(detail), 'reranked': 0, 'abstain_no_served_adduct': 0, 'abstain_lt2_scored': 0, 'candidates': 0,
          'candidates_scored': 0, 'scored_by_model': {m: 0 for m in atlas_lib.MODELS}, 'unparsed': 0, 'formula_file_missing': 0,
          'atlas_top1_differs': 0, 'order_changed': 0}
    rows = []
    for d in detail:
        mid, main = d['molecule_id'], list(d['smiles']); q = queries.get(mid)
        if q is None:
            st['abstain_no_served_adduct'] += 1; rows.append((mid, main)); continue
        scores = {}
        for rank, smi in enumerate(main):
            st['candidates'] += 1; ident = identities(smi, cache)
            if ident is None:
                st['unparsed'] += 1; continue
            ion = ident['mass'] + (PROTON if q['adduct'] == '[M+H]+' else -PROTON)
            per_model = []
            for model in atlas_lib.MODELS:
                if (ident['formula'], q['adduct'], model) not in atlas.files:
                    st['formula_file_missing'] += model == atlas_lib.MODELS[0]; continue
                preds = atlas.predictions(ident['formula'], q['adduct'], model)
                pk = preds.get(ident['plain']) or preds.get(ident['metric'])
                if not pk:
                    continue
                c = prep(list(pk.keys()), list(pk.values()), ion + 0.5)
                per_model.append(float(np.mean([greedy_cosine(v, c) for v in q['views']]))); st['scored_by_model'][model] += 1
            if per_model:
                scores[rank] = float(np.mean(per_model))
        st['candidates_scored'] += len(scores)
        if len(scores) < 2:
            st['abstain_lt2_scored'] += 1; rows.append((mid, main)); continue
        slots = sorted(scores); ordered = sorted(slots, key=lambda r: (-scores[r], r))
        new = list(main)
        for slot, r in zip(slots, ordered):
            new[slot] = main[r]
        st['reranked'] += 1; st['order_changed'] += int(new != main)
        st['atlas_top1_differs'] += int(main[ordered[0]] != main[0])
        rows.append((mid, new))
    eng_csv = work/'atlas_engine.csv'
    with eng_csv.open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh); w.writerow(['molecule_id', 'smiles'])
        for mid, smiles in rows:
            w.writerow([mid, ';'.join(smiles)])
    audit = {**st, 'seconds': round(time.monotonic()-t0, 1), 'rule': 'PREREGISTRATION_V39X.md: greedy cosine 0.01 Da sqrt, CE-merged prediction, mean over views and models, reorder within scored slots',
             'atlas_files_loaded': len(atlas.loaded), 'atlas_loaded_sha256': hashlib.sha256(json.dumps(sorted(atlas.loaded.items())).encode()).hexdigest(),
             'hashes': {'atlas_receipt.json': sha(Path(a.atlas)/'atlas_receipt.json'), 'atlas_rerank.py': sha(Path(__file__)), 'atlas_lib.py': sha(HERE/'atlas_lib.py'),
                        'atlas_engine.csv': sha(eng_csv)}}
    print(json.dumps({'stage': 'atlas', **{k: v for k, v in audit.items() if k != 'hashes'}}), flush=True)
    sys.path.insert(0, str(HERE/'fusion'))
    import fusion_cell
    fusion = fusion_cell.fuse_bundle(work, eng_csv, audit)
    assert fusion['molecules'] == len(detail)
    return audit, fusion


if __name__ == '__main__':
    main()
