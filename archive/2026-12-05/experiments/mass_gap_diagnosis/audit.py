"""Post-hoc mass/adduct diagnosis for the 300 NP DEV identities."""
from pathlib import Path
import argparse
import importlib.util
import json
import sys
import time

assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import rdkit
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
from numeric_contract import formula_mass, neutral_mass

assert rdkit.__version__ == '2026.03.3'


def finite(x):
    return x is not None and np.isfinite(x)


def best_mass(values, query):
    vals = [float(v) for v in values if finite(v)]
    return min((abs(v-query)/query*1e6 for v in vals), default=float('inf'))


def main():
    p = argparse.ArgumentParser()
    for name in ('coverage', 'train', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    cov = pl.read_parquet(a.coverage)
    assert cov.height == 300 and cov['key'].n_unique() == 300
    meta = (pl.scan_parquet(a.train)
            .filter(pl.col('inchikey14').is_in(cov['key'].to_list()))
            .select(['inchikey14', 'normalized_smiles', 'molecular_formula',
                     'ingest_lib', 'adduct', 'precursor_mz'])
            .collect())
    groups = {k[0]: g for k, g in meta.partition_by('inchikey14', as_dict=True).items()}
    assert len(groups) == 300
    structure_cache = {}
    formula_cache = {}
    rows = []
    for c in cov.iter_rows(named=True):
        key, query = c['key'], c['query_mass']
        group = groups[key]
        smiles = set(group['normalized_smiles'].drop_nulls().to_list())
        formulas = set(group['molecular_formula'].drop_nulls().to_list())
        for s in smiles:
            if s not in structure_cache:
                mol = Chem.MolFromSmiles(s)
                structure_cache[s] = float(rdMolDescriptors.CalcExactMolWt(mol)) if mol else None
        for f in formulas:
            if f not in formula_cache:
                formula_cache[f] = formula_mass(f)
        smi_error = best_mass([structure_cache[s] for s in smiles], query)
        form_error = best_mass([formula_cache[f] for f in formulas], query)
        observed = []
        for lib, add, mz, formula in group.select(
            ['ingest_lib', 'adduct', 'precursor_mz', 'molecular_formula']).iter_rows():
            if not finite(mz):
                continue
            try:
                nm = neutral_mass(mz, add)
            except (TypeError, ValueError):
                continue
            if finite(nm):
                observed.append((abs(nm-query)/query*1e6, lib, add, float(mz), formula, float(nm)))
        observed.sort(key=lambda x: x[0])
        closest = observed[0] if observed else (None, None, None, None, None, None)
        tol = max(.003, query*30e-6)
        ppm_tol = tol/query*1e6
        rows.append({
            'key': key, 'incumbent_missing': not c['incumbent_truth_in_candidates'],
            'query_mass': query, 'smiles_variants': len(smiles),
            'formula_variants': len(formulas),
            'smiles_min_mass_error_ppm': smi_error,
            'formula_min_mass_error_ppm': form_error,
            'any_smiles_mass_in_window': bool(smi_error <= ppm_tol),
            'any_formula_mass_in_window': bool(form_error <= ppm_tol),
            'closest_observed_neutral_error_ppm': closest[0],
            'closest_source_lib': closest[1],
            'closest_adduct': closest[2],
            'closest_precursor_mz': closest[3],
            'closest_formula': closest[4],
            'closest_observed_neutral_mass': closest[5],
            'all_adducts': sorted(set(group['adduct'].drop_nulls().to_list())),
            'all_libraries': sorted(set(group['ingest_lib'].drop_nulls().to_list()))
        })
    frame = pl.DataFrame(rows).sort('key')
    frame.write_parquet(a.out / 'mass_gap_per_identity.parquet')
    missed = frame.filter(pl.col('incumbent_missing'))
    report = {
        'scope': 'post-hoc 300 NP DEV identity diagnosis; no HOLDOUT; no candidate generation',
        'identities': frame.height, 'incumbent_missing': missed.height,
        'missing_any_smiles_mass_in_window': int(
            missed.filter(pl.col('any_smiles_mass_in_window')).height),
        'missing_any_formula_mass_in_window': int(
            missed.filter(pl.col('any_formula_mass_in_window')).height),
        'missing_neither_in_window': int(missed.filter(
            ~pl.col('any_smiles_mass_in_window') &
            ~pl.col('any_formula_mass_in_window')).height),
        'missing_smiles_mass_error_median_ppm': float(
            missed['smiles_min_mass_error_ppm'].median()),
        'missing_formula_mass_error_median_ppm': float(
            missed['formula_min_mass_error_ppm'].median()),
        'missing_closest_adduct_counts': {
            k: int(v) for k, v in missed.group_by('closest_adduct').len().iter_rows()},
        'missing_closest_source_counts': {
            k: int(v) for k, v in missed.group_by('closest_source_lib').len().iter_rows()},
        'source_structure_variants_over_one_on_missing': int(missed.filter(
            pl.col('smiles_variants') > 1).height),
        'rdkit_version': rdkit.__version__,
        'seconds': time.monotonic() - t0,
        'pandas_imported': 'pandas' in sys.modules,
        'warning': 'Truth structures and formulas are used only after the original mass-only retrieval, for error diagnosis. Never use them as inference inputs.'
    }
    (a.out / 'mass_gap_report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
