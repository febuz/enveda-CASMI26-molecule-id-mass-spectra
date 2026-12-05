"""Mass-only PubChem candidate recall on NP DEV; no target-dependent retrieval."""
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

assert rdkit.__version__ == '2026.03.3'


def query_mass(frame):
    """Recover the query mass from the two existing candidate feature columns.

    The panel's mass_error_ppm was computed from the observed precursor-derived
    query neutral mass. The sign is resolved by all candidates in a query.
    No answer formula or answer structure is used.
    """
    mass = frame['mass'].to_numpy().astype(np.float64)
    err = frame['mass_error_ppm'].to_numpy().astype(np.float64)
    assert len(mass) and np.isfinite(mass).all() and np.isfinite(err).all()
    two = (mass[0] / (1. + err[0] * 1e-6),
           mass[0] / (1. - err[0] * 1e-6))
    residuals = []
    for q in two:
        predicted = np.abs(mass - q) / q * 1e6
        residuals.append(float(np.median(np.abs(predicted - err))))
    chosen = int(np.argmin(residuals))
    return float(two[chosen]), residuals[chosen]


def match_key(keys, truth):
    # PubChem's stored InChIKey14 is a raw source identity. Metric tautomer
    # normalization is not applied here, so this is a lower bound on recall.
    return bool(np.any(keys == truth))


def main():
    p = argparse.ArgumentParser()
    for name in ('eval', 'pubchem', 'train', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    files = sorted(a.eval.rglob('panels/*.parquet'))
    panel = pl.concat([
        pl.scan_parquet(f)
        .filter((pl.col('split') == 'DEV') & (pl.col('subset') == 'NP') &
                (pl.col('cls') == 'class2') & (pl.col('cond') == 'clean'))
        .select(['key', 'cand_key', 'label', 'mass', 'mass_error_ppm'])
        for f in files], how='vertical').collect()
    assert panel['key'].n_unique() == 300
    # Post-retrieval identity diagnostic only: the source SMILES gives its raw
    # InChIKey. It never changes the mass window or the candidate list.
    truth_smiles = (pl.scan_parquet(a.train)
                    .filter(pl.col('inchikey14').is_in(panel['key'].unique().to_list()))
                    .select(['inchikey14', 'normalized_smiles'])
                    .collect().unique(subset=['inchikey14']))
    raw = {}
    truth_mass = {}
    for key, smiles in truth_smiles.iter_rows():
        mol = Chem.MolFromSmiles(smiles) if smiles else None
        raw[key] = Chem.MolToInchiKey(mol)[:14] if mol else None
        truth_mass[key] = float(rdMolDescriptors.CalcExactMolWt(mol)) if mol else None
    assert len(raw) == 300 and all(raw.values())
    sys.path.insert(0, str(a.pubchem))
    from fingerprint_index import CandidateView
    view = CandidateView(a.pubchem)
    rows = []
    for (truth,), group in panel.partition_by('key', as_dict=True).items():
        q, residual = query_mass(group)
        assert residual <= .5, f'{truth}: ambiguous query mass {residual} ppm'
        incumbent = bool(group['label'].any())
        out = {'key': truth, 'query_mass': q,
               'mass_recovery_residual_ppm': residual,
               'incumbent_truth_in_candidates': incumbent,
               'source_smiles_raw_key': raw[truth],
               'metric_key_differs_from_source_key': raw[truth] != truth,
               'truth_exact_mass': truth_mass[truth],
               'truth_mass_error_ppm': abs(truth_mass[truth]-q)/q*1e6,
               'truth_within_30ppm_floor3mDa':
                   abs(truth_mass[truth]-q) <= max(.003, q*30e-6)}
        for label, ppm in (('10ppm', 10.), ('30ppm_floor3mDa', max(30., .003/q*1e6))):
            window = view.window(q, ppm=ppm, fields=('ik14',), smiles=False)
            ids = np.asarray(window['ik14'].filled(''), dtype='U14')
            out[f'pubchem_raw_match_{label}'] = match_key(ids, truth)
            out[f'pubchem_source_key_match_{label}'] = match_key(ids, raw[truth])
            out[f'pubchem_candidate_count_{label}'] = len(ids)
            out[f'pubchem_unique_keys_{label}'] = len(set(ids))
        rows.append(out)
    frame = pl.DataFrame(rows).sort('key')
    frame.write_parquet(a.out / 'pubchem_coverage_per_identity.parquet')
    missed = frame.filter(~pl.col('incumbent_truth_in_candidates'))
    count = lambda name: int(frame.filter(pl.col(name)).height)
    miss_count = lambda name: int(missed.filter(pl.col(name)).height)
    rep = {
        'scope': '300 NP DEV identities; mass-only PubChem tier + supplements; no HOLDOUT',
        'metric': 'raw PubChem InChIKey14 match; lower bound because tautomer metric normalization not applied',
        'neutral_mass': 'recovered from candidate mass and mass_error_ppm, both query-derived panel features',
        'identities': frame.height,
        'incumbent_missing': missed.height,
        'mass_recovery_residual_ppm_max': float(frame['mass_recovery_residual_ppm'].max()),
        'raw_pubchem_recall_10ppm': count('pubchem_raw_match_10ppm'),
        'raw_pubchem_recall_30ppm': count('pubchem_raw_match_30ppm_floor3mDa'),
        'missing_recovered_raw_10ppm': miss_count('pubchem_raw_match_10ppm'),
        'missing_recovered_raw_30ppm': miss_count('pubchem_raw_match_30ppm_floor3mDa'),
        'metric_key_differs_from_source_key': count('metric_key_differs_from_source_key'),
        'missing_source_key_differs': miss_count('metric_key_differs_from_source_key'),
        'source_key_recall_30ppm': count('pubchem_source_key_match_30ppm_floor3mDa'),
        'missing_recovered_source_key_30ppm': miss_count('pubchem_source_key_match_30ppm_floor3mDa'),
        'truth_mass_within_window_all': count('truth_within_30ppm_floor3mDa'),
        'truth_mass_within_window_missing': miss_count('truth_within_30ppm_floor3mDa'),
        'truth_mass_error_ppm_missing_median': float(missed['truth_mass_error_ppm'].median()),
        'truth_mass_error_ppm_missing_max': float(missed['truth_mass_error_ppm'].max()),
        'candidate_count_30ppm': {
            'median': float(frame['pubchem_candidate_count_30ppm_floor3mDa'].median()),
            'p90': float(frame['pubchem_candidate_count_30ppm_floor3mDa'].quantile(.9)),
            'max': int(frame['pubchem_candidate_count_30ppm_floor3mDa'].max())},
        'missing_candidate_count_30ppm': {
            'median': float(missed['pubchem_candidate_count_30ppm_floor3mDa'].median()),
            'max': int(missed['pubchem_candidate_count_30ppm_floor3mDa'].max())},
        'seconds': time.monotonic() - t0,
        'pandas_imported': 'pandas' in sys.modules,
        'decision': 'coverage audit only; do not promote candidate expansion on presence alone'
    }
    (a.out / 'pubchem_coverage_report.json').write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep), flush=True)


if __name__ == '__main__':
    main()
