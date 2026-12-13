"""Upper bound of the own 9.02M structure catalog for pool-absent truths on set U (zcode, 12 December 2026).

Bus #2662, issue #172, owner recall question relayed in #2148. The manuscript of 12-12 (set U, 1,229 released
molecules) lists 30 references that are absent from the logged E5 pool. This script answers one question, without
spectra and without scoring: is each of those 30 reference identities present in
develuse/casmi26-catalog-fp-20261207 (catalog_subset.parquet, smiles + exact_mass), by competition metric key.

Inputs are read only. The 30 cases are the ones already published in the manuscript's internal snapshot; no other
row of the viewer index is used and no label of split class 1-2 is opened.
"""
import argparse, hashlib, json, sys
from pathlib import Path

import polars as pl
from rdkit import Chem, RDLogger, __version__ as rdkit_version
from rdkit.Chem import Descriptors, rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog('rdApp.*')
INDEX_SHA = '6b66563d5614bc74a59b7137d54afb98b98b74f518c9eb129c50b4416d861603'   # viewer index, as in the manuscript
CATALOG_ROWS = 9_021_886
TAUTOMER = rdMolStandardize.TautomerEnumerator()
WINDOW_DA = 0.01   # isomers of one formula differ by far less; wide enough that the mass definition cannot hide a hit


def metric_key(smi, cache):
    """The competition identity as submit_own.audit_kernel_output computes it (stereo removed, canonical tautomer, IK14)."""
    if smi not in cache:
        mol = Chem.MolFromSmiles(smi)
        if mol is None:
            cache[smi] = None
        else:
            Chem.RemoveStereochemistry(mol)
            key = Chem.MolToInchiKey(TAUTOMER.Canonicalize(mol))
            cache[smi] = key[:14] if key else None
    return cache[smi]


_FORMULAS = {}


def _formula_cache():
    return _FORMULAS


def formula_exact_mass(formula):
    """Neutral monoisotopic mass from a plain molecular formula (atoms only; no bonds are needed for a mass sum)."""
    import re
    mol = Chem.RWMol()
    for el, n in re.findall(r'([A-Z][a-z]?)(\d*)', formula):
        num = Chem.GetPeriodicTable().GetAtomicNumber(el)
        for _ in range(int(n or 1)):
            atom = Chem.Atom(num); atom.SetNoImplicit(True); atom.SetNumExplicitHs(0)   # hydrogen comes from the formula's own H term
            mol.AddAtom(atom)
    return Descriptors.ExactMolWt(mol.GetMol())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--viewer-index', type=Path, required=True, help='.../testcases15k/data/index.js of the manuscript snapshot')
    ap.add_argument('--catalog', type=Path, required=True, help='catalog_subset.parquet')
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    assert rdkit_version == '2026.03.3', rdkit_version

    import base64, gzip, re
    raw = a.viewer_index.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == INDEX_SHA, 'viewer index differs from the manuscript snapshot'
    rows = json.loads(gzip.decompress(base64.b64decode(re.findall(rb'"([^"]+)"', raw)[-1])))['rows']
    absent = [r for r in rows if r[8][0] is False and 'V39cp' in r[7]]   # released in the manuscript; rank is None by definition
    assert len(absent) == 30, len(absent)

    lf = pl.scan_parquet(a.catalog)
    schema = lf.collect_schema()
    assert schema.names() == ['smiles', 'exact_mass', 'n_par', 'pc_flag'], schema
    cache, results = {}, []
    for r in absent:
        mid, formula, mass, key = r[0], r[4], r[5], r[6]
        assert len(key) == 14, key
        # the viewer mass must be the neutral monoisotopic mass of the formula, or the window would be meaningless
        formula_mass = formula_exact_mass(formula)
        assert abs(formula_mass - mass) < 0.001, (mid, formula, mass, formula_mass)
        win = lf.filter(pl.col('exact_mass').is_between(mass - WINDOW_DA, mass + WINDOW_DA)).collect()
        keys = [metric_key(s, cache) for s in win['smiles']]
        hit_rows = [i for i, k in enumerate(keys) if k == key]
        formula_of = _formula_cache()
        same_formula = 0
        for s in win['smiles']:   # the window also holds near-isobaric structures of other formulas; count true isomers
            if s not in formula_of:
                m = Chem.MolFromSmiles(s)
                formula_of[s] = rdMolDescriptors.CalcMolFormula(m) if m is not None else None
            same_formula += formula_of[s] == formula
        results.append({
            'molecule_id': mid, 'formula': formula, 'exact_mass': mass, 'metric_key': key,
            'catalog_rows_in_window': len(win), 'catalog_rows_with_truth_formula': same_formula,
            'distinct_keys_in_window': len(set(k for k in keys if k)),
            'catalog_rows_with_truth_key': len(hit_rows),
            'truth_in_catalog': bool(hit_rows),
            'truth_row_pubchem_flag_share': (sum(int(win['pc_flag'][i]) for i in hit_rows) / len(hit_rows)) if hit_rows else None,
            'n_par_of_truth_rows': sorted({int(win['n_par'][i]) for i in hit_rows}),
        })
        print(mid, formula, mass, key, 'window', len(win), 'same formula', same_formula, 'hit', len(hit_rows), flush=True)

    n_hit = sum(x['truth_in_catalog'] for x in results)
    out = {
        'question': 'Is each pool-absent reference of the released U cases present in the own catalog, by metric key?',
        'viewer_index_sha256': INDEX_SHA, 'catalog_parquet_sha256': hashlib.sha256(a.catalog.read_bytes()).hexdigest()[:16] + '...',
        'catalog_rows_expected': CATALOG_ROWS, 'rdkit': rdkit_version,
        'pool_absent_cases': len(results), 'truth_in_catalog': n_hit, 'truth_not_in_catalog': len(results) - n_hit,
        'metric_key_rule': 'stereo removed, RDKit canonical tautomer, standard InChIKey first block (as submit_own audit)',
        'window_da': WINDOW_DA, 'viewer_mass_checked_against_formula': True,
        'bound': {'released_u_molecules': 1229, 'absent_share_of_cases': len(results) / 1229,
                  'deficit_contribution_of_absent_cases': 0.02441,
                  'max_mrr_if_every_catalog_hit_landed_at_rank_1': n_hit / 1229,
                  'note': 'an upper bound only: presence in the catalog says nothing about the rank a catalog tier would give'},
        'cases': results,
    }
    a.out.write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: out[k] for k in ('pool_absent_cases', 'truth_in_catalog', 'truth_not_in_catalog')}))


if __name__ == '__main__':
    main()
