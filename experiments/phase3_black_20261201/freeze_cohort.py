"""Kaggle CPU metadata-only canonical cohort freeze; no model fitting or scores."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

import polars as pl
from rdkit import Chem, RDLogger, rdBase
from rdkit.Chem import rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize
from cas9_splits import structure_family_key

SALT = 'phase3-black-20261201-v1'
PUBLIC = ('enveda-np-examples', 'riken', 'gnps', 'massbank', 'mona', 'msdial', 'spectraverse', 'masaryk')


def phase3_g0_sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def phase3_metric_record(smiles):
    RDLogger.DisableLog('rdApp.*')
    molecule = Chem.MolFromSmiles(smiles)
    if molecule is None:
        return None
    Chem.RemoveStereochemistry(molecule)
    molecule = rdMolStandardize.TautomerEnumerator().Canonicalize(molecule)
    key = Chem.MolToInchiKey(molecule)[:14]
    canonical = Chem.MolToSmiles(molecule, isomericSmiles=False)
    family, kind = structure_family_key(canonical, key)
    supported = (len(Chem.GetMolFrags(molecule)) == 1 and Chem.GetFormalCharge(molecule) == 0
                 and molecule.GetNumHeavyAtoms() <= 60
                 and all(a.GetSymbol() in ('C', 'H', 'N', 'O', 'P', 'S') for a in molecule.GetAtoms())
                 and all(a.GetNumRadicalElectrons() == 0 for a in molecule.GetAtoms()))
    return {'smiles': smiles, 'metric_key': key, 'canonical_smiles': canonical,
            'family_key': family, 'family_kind': kind, 'supported': supported,
            'formula': rdMolDescriptors.CalcMolFormula(molecule),
            'exact_mass': rdMolDescriptors.CalcExactMolWt(molecule)}


def phase3_freeze_cohort():
    parser = argparse.ArgumentParser()
    parser.add_argument('--train', type=Path, required=True)
    parser.add_argument('--catalogue', type=Path, required=True)
    parser.add_argument('--exposure-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    assert rdBase.rdkitVersion == '2026.03.3', rdBase.rdkitVersion
    assert importlib.util.find_spec('pandas') is None
    assert not args.out.exists(), 'Refuse to replace an existing cohort freeze'
    args.out.mkdir(parents=True)
    started = time.monotonic()
    known = set()
    inventories = []
    for path in sorted(args.exposure_dir.rglob('exposed_keys.json')):
        known.update(json.loads(path.read_text()))
        inventories.append({'file': str(path), 'sha256': phase3_g0_sha256(path)})
    assert inventories and known, 'Exposure inventory required'
    metadata = (pl.scan_parquet(args.train).with_row_index('source_row')
                .select('source_row', 'inchikey14', 'normalized_smiles', 'ingest_lib',
                        'adduct', 'precursor_mz', pl.col('ms2_mzs').list.len().alias('peak_count'))
                .collect())
    strings = sorted(metadata['normalized_smiles'].drop_nulls().unique().to_list())
    print(json.dumps({'stage': 'canonicalize_all_training_structures', 'structures': len(strings)}), flush=True)
    records = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, record in enumerate(pool.map(phase3_metric_record, strings, chunksize=64)):
            if record is not None:
                records.append(record)
            if i and i % 25000 == 0:
                print(json.dumps({'canonicalized': i}), flush=True)
    canonical = pl.DataFrame(records)
    canonical.write_parquet(args.out / 'all_structure_aliases.parquet')
    # Every raw identity/SMILES alias participates, not just the first row for a key.
    mapping = metadata.join(canonical.select('smiles', 'metric_key', 'family_key', 'supported', 'exact_mass'),
                            left_on='normalized_smiles', right_on='smiles', how='inner')
    natural_raw = set(pl.read_parquet(args.catalogue, columns=['raw_key'])['raw_key'].to_list())
    natural_metric = set(mapping.filter(pl.col('inchikey14').is_in(natural_raw))['metric_key'].to_list())
    bad_raw = set(mapping.group_by('inchikey14').agg(pl.col('metric_key').n_unique().alias('n'))
                  .filter(pl.col('n') != 1)['inchikey14'].to_list())
    exposed_metric = set(mapping.filter(pl.col('inchikey14').is_in(known) | pl.col('metric_key').is_in(known))
                         ['metric_key'].to_list())
    exposed_metric |= known & set(canonical['metric_key'].to_list())
    families = {key: set(group['metric_key'].to_list())
                for (key,), group in canonical.group_by('family_key')}
    # Only metadata checks; no spectrum intensities or model predictions are read.
    options = mapping.filter(
        pl.col('supported') & ~pl.col('inchikey14').is_in(bad_raw)
        & pl.col('metric_key').is_in(natural_metric)
        & ~pl.col('metric_key').is_in(exposed_metric)
        & pl.col('ingest_lib').is_in(PUBLIC)
        & (pl.col('adduct') == '[M+H]+') & (pl.col('peak_count') > 0)
        & ((pl.col('precursor_mz') - pl.col('exact_mass') - 1.007276466621).abs()
           <= pl.max_horizontal(pl.lit(.003), pl.col('exact_mass') * 10e-6)))
    candidates = {}
    for row in options.sort('source_row').iter_rows(named=True):
        candidates.setdefault(row['metric_key'], row)
    ordered = sorted(candidates, key=lambda key: hashlib.sha256((SALT + key).encode()).hexdigest())
    selected, selected_ids, held_families = [], set(), set()
    # Complete family removal for scaffold-disjoint DEV and CONFIRM; distinct families.
    for cohort, count in (('CONFIRM', 150), ('DEV', 250)):
        picked = 0
        for key in ordered:
            row = candidates[key]
            family = row['family_key']
            if family in held_families:
                continue
            selected.append({**row, 'cohort': cohort, 'stratum': 'scaffold_disjoint'})
            selected_ids.add(key)
            held_families.add(family)
            picked += 1
            if picked == count:
                break
        assert picked == count, ('insufficient unexposed families', cohort, picked)
    used_catalogue_families = set()
    for cohort, count in (('CONFIRM', 150), ('DEV', 250)):
        picked = 0
        for key in ordered:
            row = candidates[key]
            family = row['family_key']
            if (key in selected_ids or family in held_families or family in used_catalogue_families
                    or len(families[family]) < 2):
                continue
            selected.append({**row, 'cohort': cohort, 'stratum': 'catalogue_masked'})
            selected_ids.add(key)
            used_catalogue_families.add(family)
            picked += 1
            if picked == count:
                break
        assert picked == count, ('insufficient known families', cohort, picked)
    exclusion_ids = selected_ids | set().union(*(families[f] for f in held_families))
    allowed = mapping.filter(~pl.col('metric_key').is_in(exclusion_ids))
    allowed_ids = set(allowed['metric_key'].to_list())
    assert not allowed_ids & selected_ids
    assert not set(allowed['family_key'].to_list()) & held_families
    assert all(families[row['family_key']] & allowed_ids for row in selected if row['stratum'] == 'catalogue_masked')
    assert not selected_ids & exposed_metric
    # Query manifest contains no answers. Evaluator labels are stored separately.
    selected_table = pl.DataFrame(selected).sort(['cohort', 'stratum', 'metric_key'])
    for cohort in ('DEV', 'CONFIRM'):
        subset = selected_table.filter(pl.col('cohort') == cohort)
        subset.select('source_row', 'adduct', 'precursor_mz', 'ingest_lib', 'stratum').write_parquet(
            args.out / f'{cohort.lower()}_queries.parquet')
        subset.select('source_row', 'inchikey14', 'metric_key', 'family_key', 'stratum').write_parquet(
            args.out / f'{cohort.lower()}_labels.parquet')
    aliases = mapping.filter(pl.col('metric_key').is_in(exclusion_ids)).select(
        'inchikey14', 'normalized_smiles', 'metric_key', 'family_key').unique().sort(['metric_key', 'inchikey14', 'normalized_smiles'])
    aliases.write_parquet(args.out / 'training_exclusions.parquet')
    allowed.select('source_row', 'metric_key', 'family_key').sort('source_row').write_parquet(args.out / 'allowed_training_rows.parquet')
    # Decoder pretraining is restricted to this exact allowed competition corpus.
    canonical.filter(pl.col('metric_key').is_in(allowed_ids)).sort('metric_key').unique(
        'metric_key', maintain_order=True).write_parquet(args.out / 'allowed_structure_pretraining.parquet')
    report = {'status': 'cohort_and_exclusions_frozen_not_full_G0a', 'metadata_only': True,
              'model_training': False, 'quality_scores_computed': False, 'official_submission': False,
              'source_train_sha256': phase3_g0_sha256(args.train), 'code_sha256': phase3_g0_sha256(__file__),
              'query_selection_catalogue_sha256': phase3_g0_sha256(args.catalogue),
              'novelty_scope': 'COCONUT-member natural products masked from subsequent inference sources; not genuine absence from all public databases',
              'family_code_sha256': phase3_g0_sha256(Path(__file__).with_name('cas9_splits.py')),
              'rdkit': rdBase.rdkitVersion, 'selection_salt': SALT, 'exposure_inventories': inventories,
              'raw_rows': metadata.height, 'canonical_identities': canonical['metric_key'].n_unique(),
              'prior_exposed_canonical_keys': len(exposed_metric), 'ambiguous_raw_identities_excluded_from_queries': len(bad_raw),
              'eligible_queries': len(candidates), 'cohort_counts': dict(Counter(r['cohort'] for r in selected)),
              'stratum_counts': dict(Counter(r['cohort'] + ':' + r['stratum'] for r in selected)),
              'selected_prior_exposure_overlap': 0, 'training_identity_overlap': 0, 'training_held_family_overlap': 0,
              'excluded_training_identities': len(exclusion_ids), 'allowed_training_identities': len(allowed_ids),
              'confirmation_labels_evaluated': False, 'freshness_scope': 'no overlap with declared exposure inventories; completeness separately audited',
              'no_external_pretraining_corpus': True, 'new_baseline_retraining_required': True,
              'legacy_models_allowed_for_confirmatory_comparison': False,
              'aggregation_weights': {'catalogue_masked': .5, 'scaffold_disjoint': .5},
              'policy': {'adduct': '[M+H]+', 'elements': 'CHNOPS', 'max_heavy_atoms': 60,
                         'mass_consistency': 'max(0.003 Da, 10 ppm), metadata eligibility only; not query formula input'},
              'pandas_imported': 'pandas' in sys.modules, 'seconds': time.monotonic() - started,
              'artifacts': {p.name: phase3_g0_sha256(p) for p in sorted(args.out.glob('*.parquet'))}}
    (args.out / 'freeze_report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    phase3_freeze_cohort()
