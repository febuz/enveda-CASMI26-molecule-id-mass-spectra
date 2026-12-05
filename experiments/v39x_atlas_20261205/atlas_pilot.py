"""Atlas sizing pilot (Claude, 05-12). No scoring, no labels, no submission.

1. Adduct census of the CURRENT test parquet: which molecules have a view the atlas serves ([M+H]+ / [M-H]-).
2. Per molecule the atlas adduct (first view's adduct if served, else the first served adduct in file order) and the
   molecular formulas of the V39s top-25 candidates (RDKit 2026.03.3; charged formulas are skipped) -> distinct
   (formula, adduct) pairs = the full retrieval size.
3. Sizing sample: a deterministic hash-ordered sample of pairs over three heavy-atom terciles, fetched for ICEBERG and
   GLACIER, sequential with a fixed delay. Per file: bytes, spectra, structures, seconds, collision-energy values, and the
   share of that molecule's candidates of the formula whose InChIKey first block is in the file (plain and metric key).
Usage: python atlas_pilot.py --test T --detail molecule_detail.jsonl --out DIR [--per-tercile 4] [--delay 2]
"""
from __future__ import annotations
import argparse, hashlib, json, sys, time
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib


def candidate_identity(smiles, cache):
    if smiles not in cache:
        from rdkit import Chem, RDLogger
        RDLogger.DisableLog('rdApp.*')   # as the guard: TautomerEnumerator logs 'Can't kekulize mol' for rejected intermediate tautomers
        from rdkit.Chem import rdMolDescriptors
        from rdkit.Chem.MolStandardize import rdMolStandardize
        mol = Chem.MolFromSmiles(smiles); out = None
        if mol is not None:
            formula = rdMolDescriptors.CalcMolFormula(mol)
            m2 = Chem.Mol(mol); Chem.RemoveStereochemistry(m2)
            plain = (Chem.MolToInchiKey(m2) or '')[:14]
            metric = (Chem.MolToInchiKey(rdMolStandardize.TautomerEnumerator().Canonicalize(m2)) or '')[:14]
            out = {'formula': formula, 'plain': plain, 'metric': metric, 'heavy': mol.GetNumHeavyAtoms(),
                   'charged': any(c in formula for c in '+-')}
        cache[smiles] = out
    return cache[smiles]


def atlas_adducts(test_path):
    import pyarrow.parquet as pq
    t = pq.read_table(test_path, columns=['molecule_id', 'adduct']).to_pydict()
    per = defaultdict(list)
    for mid, ad in zip(t['molecule_id'], t['adduct']):
        per[mid].append(ad or '')
    chosen = {}
    for mid, ads in per.items():
        served = [a for a in ads if a in atlas_lib.ADDUCTS]
        chosen[mid] = (ads[0] if ads[0] in atlas_lib.ADDUCTS else served[0]) if served else None
    return per, chosen


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--test', required=True); ap.add_argument('--detail', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--per-tercile', type=int, default=4); ap.add_argument('--delay', type=float, default=2.0)
    ap.add_argument('--max-bytes', type=int, default=512*1024**2)
    a = ap.parse_args(argv); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    per, chosen = atlas_adducts(a.test)
    census = {'molecules': len(per), 'first_view_adduct': dict(Counter(v[0] for v in per.values()).most_common()),
              'any_view_adduct': dict(Counter(x for v in per.values() for x in set(v)).most_common()),
              'served_molecules': sum(c is not None for c in chosen.values()), 'chosen': dict(Counter(chosen.values()))}
    detail = [json.loads(l) for l in Path(a.detail).read_text().splitlines() if l.strip()]
    cache, pairs = {}, defaultdict(list)
    unparsed = charged = 0
    for d in detail:
        ad = chosen.get(d['molecule_id'])
        if ad is None:
            continue
        for rank, smi in enumerate(d['smiles']):
            ident = candidate_identity(smi, cache)
            if ident is None:
                unparsed += 1; continue
            if ident['charged']:
                charged += 1; continue
            pairs[(ident['formula'], ad)].append({'molecule_id': d['molecule_id'], 'rank': rank, **ident})
    heavy = {p: max(c['heavy'] for c in v) for p, v in pairs.items()}
    census.update(distinct_pairs=len(pairs), candidates_in_pairs=sum(len(v) for v in pairs.values()), unparsed=unparsed, charged=charged,
                  pairs_per_adduct=dict(Counter(p[1] for p in pairs)),
                  formulas_per_served_molecule=round(len(pairs)/max(1, census['served_molecules']), 2),
                  heavy_atoms_quantiles={q: sorted(heavy.values())[int(q*(len(heavy)-1))] for q in (0, .25, .5, .75, .9, 1)} if heavy else {})
    (out/'pairs.json').write_text(json.dumps([{'formula': f, 'adduct': ad, 'heavy': heavy[(f, ad)], 'candidates': len(v)}
                                              for (f, ad), v in sorted(pairs.items())], indent=0))
    print(json.dumps({'census': census}), flush=True)
    order = sorted(pairs, key=lambda p: hashlib.sha256(f'{p[0]}|{p[1]}'.encode()).hexdigest())
    cut = sorted(heavy.values()); t1, t2 = cut[len(cut)//3], cut[2*len(cut)//3]
    sample, seen = [], Counter()
    for p in order:
        k = 0 if heavy[p] <= t1 else 1 if heavy[p] <= t2 else 2
        if seen[k] < a.per_tercile:
            seen[k] += 1; sample.append((p, k))
    records = []
    for (formula, ad), k in sample:
        for model in atlas_lib.MODELS:
            rec = atlas_lib.retrieve(formula, ad, model, out/'raw', a.max_bytes)
            rec['tercile'] = k; rec['heavy'] = heavy[(formula, ad)]
            if rec.get('file'):
                keys = {m.get('INCHIKEY', '')[:14] for m, _ in atlas_lib.parse_mgf(out/'raw'/rec['file'])}
                cands = pairs[(formula, ad)]
                rec['candidates'] = len(cands)
                rec['covered_plain'] = sum(c['plain'] in keys for c in cands)
                rec['covered_metric'] = sum(c['metric'] in keys for c in cands)
                rec['covered_either'] = sum(c['plain'] in keys or c['metric'] in keys for c in cands)
                first = next(atlas_lib.parse_mgf(out/'raw'/rec['file']))
                rec['first_spectrum_meta'] = {k2: v[:80] for k2, v in first[0].items()}
                rec['first_spectrum_peaks'] = len(first[1]); rec['first_spectrum_max_intensity'] = max((x[1] for x in first[1]), default=None)
            records.append(rec); print(json.dumps({k2: v for k2, v in rec.items() if k2 not in ('first_spectrum_meta', 'metadata_keys')}), flush=True)
            time.sleep(a.delay)
    ok = [r for r in records if r.get('status') == 'ok']
    summary = {'census': census, 'tercile_cuts_heavy': [t1, t2], 'requests': len(records), 'status': dict(Counter(r.get('status') for r in records)),
               'per_model': {m: {'ok': sum(r['model'] == m for r in ok), 'bytes_mean': round(sum(r['bytes'] for r in ok if r['model'] == m)/max(1, sum(r['model'] == m for r in ok))),
                                 'seconds_mean': round(sum(r['seconds'] for r in ok if r['model'] == m)/max(1, sum(r['model'] == m for r in ok)), 1),
                                 'coverage_either': f"{sum(r['covered_either'] for r in ok if r['model'] == m)}/{sum(r['candidates'] for r in ok if r['model'] == m)}"}
                             for m in atlas_lib.MODELS},
               'source_sha256': {n: hashlib.sha256((Path(__file__).parent/n).read_bytes()).hexdigest() for n in ('atlas_lib.py', 'atlas_pilot.py')},
               'official_submission': False, 'labels_opened': False, 'records': records}
    (out/'pilot_report.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != 'records'}), flush=True)


if __name__ == '__main__':
    main()
