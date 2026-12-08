"""Aggregate metrology audit of the pinned labelled timsTOF training export."""

import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
import polars as pl
from rdkit import Chem, rdBase
from rdkit.Chem import rdMolDescriptors

from numeric_contract import ELECTRON, adduct, identity


TRAIN_SHA = '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'
ADDUCTS = ('[M+H]+', '[M-H]-', '[M+Na]+', '[2M+Na]+')
WINDOW_PPM = 3.8
KEY_LIMIT = 6000
MASS_BANDS = ((0, 200), (200, 400), (400, float('inf')))
MODELS = ('zero', 'fixed_0p80_ppm', 'positive_electron_mass', 'fit_ppm', 'fit_mda', 'fit_mda_and_scale')


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def keyed_hash(namespace, key):
    return hashlib.sha256(f'{namespace}|{key}'.encode()).hexdigest()


@lru_cache(maxsize=16000)
def structure_values(smiles, formula):
    mol = Chem.MolFromSmiles(smiles) if smiles else None
    if mol is None or len(Chem.GetMolFrags(mol)) != 1 or Chem.GetFormalCharge(mol) != 0:
        return None, 'nonneutral_or_invalid_structure'
    if any(atom.GetIsotope() or atom.GetNumRadicalElectrons() for atom in mol.GetAtoms()):
        return None, 'explicit_isotope_or_radical'
    if rdMolDescriptors.CalcMolFormula(mol) != formula:
        return None, 'formula_disagrees'
    key = identity(smiles)
    if not key:
        return None, 'invalid_metric_key'
    return (rdMolDescriptors.CalcExactMolWt(mol), key[0]), None


def robust_affine(mz, error_ppm):
    """Huber fit of offset_mDa * 1000 / m/z + scale_ppm."""
    design = np.column_stack((1000 / mz, np.ones_like(mz)))
    if len(mz) < 20 or np.ptp(mz) < 30:
        return None
    coefficients = np.array([0.0, np.median(error_ppm)])
    for _ in range(12):
        residual = error_ppm - design @ coefficients
        scale = max(.1, 1.4826 * np.median(abs(residual - np.median(residual))))
        weights = np.sqrt(np.minimum(1, 1.345 * scale / np.maximum(abs(residual), 1e-12)))
        coefficients = np.linalg.lstsq(design * weights[:, None], error_ppm * weights, rcond=None)[0]
    return coefficients.tolist()


def identity_bootstrap(deltas):
    if len(deltas) < 20:
        return None
    rng = np.random.default_rng(20261208)
    samples = [np.mean(rng.choice(deltas, size=len(deltas), replace=True)) for _ in range(1000)]
    return np.quantile(samples, [.025, .975]).tolist()


def measure_adduct(rows, ion_type):
    fit_groups = defaultdict(list)
    test_groups = defaultdict(list)
    for row in rows:
        group = fit_groups if row['fit'] else test_groups
        group[row['metric_key']].append((row['theory_mz'], row['error_ppm']))
    fit = np.array([np.median(obs, axis=0) for obs in fit_groups.values()])
    assert len(fit) >= 20 and test_groups
    mz = np.array([entry[0] for obs in test_groups.values() for entry in obs])
    errors = np.array([entry[1] for obs in test_groups.values() for entry in obs])
    per_group = np.repeat(np.arange(len(test_groups)), [len(group) for group in test_groups.values()])
    group_counts = np.bincount(per_group)
    fit_ppm = float(np.median(fit[:, 1]))
    fit_mda = float(np.median(fit[:, 0] * fit[:, 1] / 1000))
    fit_affine = robust_affine(fit[:, 0], fit[:, 1])
    shifts = (0., .80, 1e6 * ELECTRON / mz if ion_type.endswith('+') else 0.,
              fit_ppm, 1000 * fit_mda / mz,
              None if fit_affine is None else 1000 * fit_affine[0] / mz + fit_affine[1])
    outputs = {}
    base_hits = np.abs(errors) <= WINDOW_PPM
    for name, shift in zip(MODELS, shifts, strict=True):
        if shift is None:
            outputs[name] = None
            continue
        residual = errors - shift
        hits = np.abs(residual) <= WINDOW_PPM
        paired = np.bincount(per_group, weights=hits.astype(int) - base_hits.astype(int)) / group_counts
        outputs[name] = {
            'rows_in_window': int(hits.sum()),
            'row_coverage': float(hits.mean()),
            'median_signed_ppm': float(np.median(residual)),
            'median_abs_ppm': float(np.median(np.abs(residual))),
            'p95_abs_ppm': float(np.quantile(np.abs(residual), .95)),
            'identity_balanced_coverage_delta': float(paired.mean()),
            'identity_bootstrap_95ci': identity_bootstrap(paired),
        }
    bands = []
    for low, high in MASS_BANDS:
        keep = (mz >= low) & (mz < high)
        if not keep.any():
            continue
        bands.append({'low_mz': low, 'high_mz': high if np.isfinite(high) else None,
                      'rows': int(keep.sum()), 'identities': len(set(per_group[keep])),
                      'median_signed_ppm': float(np.median(errors[keep])),
                      'median_signed_mda': float(np.median(errors[keep] * mz[keep] / 1000))})
    return {'fit_identities': len(fit_groups), 'test_identities': len(test_groups), 'test_rows': len(mz),
            'fit_ppm': fit_ppm, 'fit_mda': fit_mda, 'fit_affine_mda_and_ppm': fit_affine,
            'absolute_error_gt_20ppm_rows': int((np.abs(errors) > 20).sum()),
            'bands': bands, 'models': outputs}


def align_peaks(left, right, shift=0.0):
    ref = right + shift
    diff = left[:, None] - ref[None, :]
    tolerance = np.maximum(.002, 20e-6 * ref)
    pairs = sorted((abs(diff[i, j]), int(i), int(j)) for i, j in np.argwhere(abs(diff) <= tolerance))
    used_left, used_right = set(), set()
    matches = []
    for _, i, j in pairs:
        if i not in used_left and j not in used_right:
            used_left.add(i)
            used_right.add(j)
            matches.append(diff[i, j] / ref[j] * 1e6)
    return matches


def fragment_summary(rows):
    counts = Counter()
    groups = defaultdict(list)
    for row in rows:
        mz = np.array(row['ms2_mzs'] or [], dtype=float)
        intensity = np.array(row['ms2_normalized_intensities'] or [], dtype=float)
        counts['diagnostic_records'] += 1
        if (len(mz) != len(intensity) or not len(mz)
                or not np.isfinite(mz).all() or not np.isfinite(intensity).all()
                or (mz <= 0).any() or (intensity < 0).any() or intensity.max() <= 0):
            counts['invalid_peak_lists'] += 1
            continue
        counts['records_with_peak_above_precursor_plus_2da'] += int((mz > row['precursor_mz'] + 2).any())
        energies = row['collision_energy_ev'] or []
        if not energies or any(value is None or not np.isfinite(value) for value in energies):
            counts['records_without_finite_energy_list'] += 1
            continue
        counts['records_with_multiple_energy_entries'] += int(len(energies) > 1)
        digest = hashlib.sha256(np.column_stack((mz, intensity)).astype('<f8').tobytes()).hexdigest()
        top = mz[np.lexsort((mz, -intensity))[:20]]
        groups[(row['metric_key'], row['normalized_smiles'], row['adduct'], tuple(energies))].append((digest, top))
    candidate_pairs = []
    for stratum, spectra in sorted(groups.items()):
        unique = dict(spectra)
        ids = sorted(unique)
        if len(ids) >= 2:
            candidate_pairs.append((stratum[0], ids[0] + ids[1], unique[ids[0]], unique[ids[1]]))
    counts['groups_with_two_distinct_peak_lists'] = len(candidate_pairs)
    seen = set()
    hits, shifted_hits, residuals = [], [], []
    for key, _, left, right in sorted(candidate_pairs, key=lambda pair: pair[:2]):
        if key in seen:
            continue
        seen.add(key)
        true_matches = align_peaks(left, right)
        hits.append(len(true_matches))
        shifted_hits.append(len(align_peaks(left, right, .05)))
        residuals.extend(true_matches)
    assert residuals, 'No matched fragment evidence in the diagnostic sample'
    return dict(counts, paired_identities=len(seen), matched_peaks=len(residuals),
                median_matched_peaks=float(np.median(hits)),
                median_shifted_control_matches=float(np.median(shifted_hits)),
                shifted_control_matched_peaks=sum(shifted_hits),
                median_abs_matched_ppm=float(np.median(np.abs(residuals))),
                p95_abs_matched_ppm=float(np.quantile(np.abs(residuals), .95)),
                unit='selected matches between distinct exports; not independent technical replicates')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--train', type=Path, required=True)
    ap.add_argument('--excluded', type=Path, action='append', required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    start = time.monotonic()
    if sha256(args.train) != TRAIN_SHA or rdBase.rdkitVersion != '2026.03.3':
        raise ValueError('Train snapshot or RDKit differs from the frozen audit protocol')
    excluded = set()
    for path in args.excluded:
        data = json.loads(path.read_text())
        excluded.update(data if isinstance(data, list) else data['keys'])
    eligible = pl.scan_parquet(args.train).filter(
        (pl.col('ingest_lib') == 'enveda-180') & (pl.col('instrument_type') == 'timsTOF')
        & pl.col('adduct').is_in(ADDUCTS) & pl.col('inchikey14').is_not_null()
        & ~pl.col('inchikey14').is_in(sorted(excluded))
    )
    keys = eligible.select('inchikey14').unique().collect()['inchikey14'].to_list()
    chosen = sorted(keys, key=lambda key: keyed_hash('tims-metrology-sample', key))[:KEY_LIMIT]
    columns = ['inchikey14', 'normalized_smiles', 'molecular_formula', 'adduct', 'ionization_mode',
               'precursor_mz', 'precursor_error_ppm', 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities']
    frame = eligible.filter(pl.col('inchikey14').is_in(chosen)).select(columns).collect()
    accepted = defaultdict(list)
    drops = Counter()
    for row in frame.iter_rows(named=True):
        structure, reason = structure_values(row['normalized_smiles'], row['molecular_formula'])
        if reason:
            drops[reason] += 1
            continue
        mass, key = structure
        if key in excluded:
            drops['excluded_metric_alias'] += 1
            continue
        multiplicity, offset, charge = adduct(row['adduct'])
        observed = row['precursor_mz']
        polarity = 'positive' if charge > 0 else 'negative'
        if (observed is None or not np.isfinite(observed) or observed <= 0
                or (row['ionization_mode'] or '').lower() != polarity):
            drops['invalid_precursor_or_polarity'] += 1
            continue
        theory = (multiplicity * mass + offset - charge * ELECTRON) / abs(charge)
        row.update(metric_key=key, theory_mz=theory, error_ppm=1e6 * (observed / theory - 1),
                   fit=int(keyed_hash('tims-metrology-split', key), 16) % 10 < 7)
        accepted[row['adduct']].append(row)
    fit_keys = {row['metric_key'] for rows in accepted.values() for row in rows if row['fit']}
    held_rows = [row for rows in accepted.values() for row in rows if not row['fit']]
    test_keys = {row['metric_key'] for row in held_rows}
    assert not (fit_keys & test_keys or excluded & (fit_keys | test_keys))
    assert len(held_rows) + sum(row['fit'] for rows in accepted.values() for row in rows) + sum(drops.values()) == frame.height
    recorded_error_differences = [row['error_ppm'] - row['precursor_error_ppm'] for row in held_rows
                                  if row['precursor_error_ppm'] is not None and np.isfinite(row['precursor_error_ppm'])]
    report = {
        'status': 'measured_train_export_diagnostic', 'train_sha256': TRAIN_SHA,
        'source_sha256': sha256(Path(__file__)), 'numeric_contract_sha256': sha256(Path(sys.modules['numeric_contract'].__file__)),
        'exclusion_files': {path.name: sha256(path) for path in args.excluded},
        'train_library': 'enveda-180', 'instrument_type': 'timsTOF', 'window_half_width_ppm': WINDOW_PPM,
        'rdkit': rdBase.rdkitVersion, 'polars': pl.__version__, 'pandas_imported': 'pandas' in sys.modules,
        'eligible_raw_keys_before_sampling': len(keys), 'sampled_raw_keys': len(chosen), 'sampled_rows': frame.height,
        'discarded_rows_by_reason': dict(drops), 'fit_unique_metric_identities': len(fit_keys),
        'diagnostic_unique_metric_identities': len(test_keys), 'diagnostic_rows': len(held_rows),
        'included_metric_overlap': len(fit_keys & test_keys), 'holdout_keys_sha256': keyed_hash('holdout', '|'.join(sorted(test_keys))),
        'reported_precursor_error_comparison': {
            'finite_pairs': len(recorded_error_differences),
            'median_abs_difference_ppm': float(np.median(np.abs(recorded_error_differences))) if recorded_error_differences else None,
        },
        'adducts': {ion: measure_adduct(accepted[ion], ion) for ion in ADDUCTS},
        'fragment_agreement': fragment_summary(held_rows),
        'candidate_recall': None, 'mrr25': None, 'seconds': round(time.monotonic() - start, 3),
    }
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
