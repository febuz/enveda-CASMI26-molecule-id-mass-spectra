"""Prepare the bounded, identity-separated competition-training pilot asset on node2."""
import hashlib
import json
from pathlib import Path

import numpy as np
import polars as pl
from rdkit import Chem, RDLogger
from rdkit.Chem import rdFingerprintGenerator, rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize

ROOT = Path('/mnt/pmem1/casmi26')
OUT = ROOT / 'runs/post_glacier/data'
TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
RDLogger.DisableLog('rdApp.*')
OUT.mkdir(parents=True, exist_ok=True)
manifest = pl.read_parquet(ROOT / 'runs/r3/r3_manifest.parquet')
cohorts = dict(manifest.select('key', 'cohort').iter_rows())
selected = {}
for cohort, limit in [('R3TRAIN', 128), ('R3DEV', 32), ('R3HOLD', 32)]:
    keys = sorted(
        manifest.filter(pl.col('cohort') == cohort)['key'].to_list(),
        key=lambda key: hashlib.sha256((key + 'post-glacier-pilot-v1').encode()).hexdigest(),
    )
    selected.update({key: cohort for key in keys[:limit]})
groups = {}
panels = []
columns = ['mid', 'key', 'cls', 'cond', 'cand_key', 'cand_smiles', 'label',
           'fp_mlp', 'dmax', 'cut_intensity_coverage', 'cut_peak_coverage',
           'loss_intensity_coverage', 'mass_error_ppm']
for directory in sorted((ROOT / 'runs/r3/panels').glob('p*')):
    for path in sorted(directory.glob('groups_*.parquet')):
        for row in pl.read_parquet(path).iter_rows(named=True):
            if row['key'] in selected:
                groups[row['mid']] = row['rows']
    for path in sorted((directory / 'panels').glob('*.parquet')):
        table = pl.read_parquet(path, columns=columns).filter(
            pl.col('key').is_in(list(selected)) & (pl.col('cond') == 'clean')
        )
        if table.height:
            panels.append(table)
raw = pl.concat(panels, how='vertical_relaxed')
rows_needed = sorted({row for indices in groups.values() for row in indices})
spectra = pl.scan_parquet(TRAIN).with_row_index('row').filter(
    pl.col('row').is_in(rows_needed)
).select('row', 'inchikey14', 'normalized_smiles', 'adduct', 'precursor_mz',
         'instrument_type', 'ms2_mzs', 'ms2_normalized_intensities').collect()
source_rows = {row['row']: row for row in spectra.iter_rows(named=True)}
fpgen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=256)
tautomer = rdMolStandardize.TautomerEnumerator()
cache = {}
def structure(smiles):
    if smiles not in cache:
        molecule = Chem.MolFromSmiles(smiles)
        if molecule is None:
            cache[smiles] = None
        else:
            Chem.RemoveStereochemistry(molecule)
            molecule = tautomer.Canonicalize(molecule)
            inchi_key = Chem.MolToInchiKey(molecule, options='-W5')
            if not inchi_key or len(inchi_key) != 27:
                cache[smiles] = None
                return None
            cache[smiles] = {
                'metric_key': inchi_key[:14],
                'smiles': Chem.MolToSmiles(molecule, isomericSmiles=False),
                'formula': rdMolDescriptors.CalcMolFormula(molecule),
                'mass': rdMolDescriptors.CalcExactMolWt(molecule),
                'fingerprint': fpgen.GetFingerprintAsNumPy(molecule).tolist(),
            }
    return cache[smiles]
# Canonicalize likely shortlist candidates in independent Linux worker processes.
# Parent owns Polars. Workers only run RDKit, avoiding threaded dataframe work after fork.
import multiprocessing

def canonical_item(smiles):
    return smiles, structure(smiles)

likely = raw.sort(['mid', 'cls', 'fp_mlp', 'cand_key'], descending=[False, False, True, False]).group_by(['mid', 'cls'], maintain_order=True).head(96)['cand_smiles'].unique().to_list()
print('canonical_precompute', len(likely), flush=True)
with multiprocessing.get_context('fork').Pool(16) as workers:
    for index, (smiles, item) in enumerate(workers.imap_unordered(canonical_item, likely, chunksize=8), 1):
        cache[smiles] = item
        if index % 1000 == 0:
            print('canonical_progress', index, '/', len(likely), flush=True)
records = []
skipped = []
for mid in sorted(groups):
    print('query', mid, flush=True)
    group = raw.filter(pl.col('mid') == mid)
    options = [source_rows[row] for row in groups[mid]
               if source_rows[row]['adduct'] == '[M+H]+'
               and source_rows[row]['ms2_mzs']]
    if group.is_empty() or not options:
        skipped.append({'mid': mid, 'reason': 'no supported protonated spectrum or candidate panel'})
        continue
    query = max(options, key=lambda row: (len(row['ms2_mzs']), -row['row']))
    truth = structure(query['normalized_smiles'])
    if truth is None:
        skipped.append({'mid': mid, 'reason': 'invalid labelled training structure'})
        continue
    mz = np.asarray(query['ms2_mzs'])
    intensity = np.asarray(query['ms2_normalized_intensities'])
    keep = (mz > 0) & (mz < query['precursor_mz'] - .5) & (intensity > 0)
    mz, intensity = mz[keep], intensity[keep]
    binned = np.zeros(2048, np.float32)
    if len(mz):
        intensity = np.sqrt(intensity / intensity.max())
        np.maximum.at(binned, np.minimum((mz / 1000 * 2048).astype(int), 2047), intensity)
    cls_rows = []
    for cls in sorted(group['cls'].unique().to_list()):
        candidates = []
        seen = set()
        # Raw FPNet scores supply a label-free shortlist for the training subset.
        ranked = group.filter(pl.col('cls') == cls).sort(
            ['fp_mlp', 'cand_key'], descending=[True, False]
        )
        for row in ranked.iter_rows(named=True):
            item = structure(row['cand_smiles'])
            if item is None or item['metric_key'] in seen:
                continue
            seen.add(item['metric_key'])
            features = [float(row[name] or 0.) for name in (
                'fp_mlp', 'dmax', 'cut_intensity_coverage', 'cut_peak_coverage',
                'loss_intensity_coverage', 'mass_error_ppm'
            )]
            candidates.append({**item, 'features': features,
                               'target': item['metric_key'] == truth['metric_key']})
            if len(candidates) == 64:
                break
        if candidates:
            cls_rows.append({'class': cls, 'candidates': candidates})
    records.append({
        'mid': mid, 'source_key': query['inchikey14'], 'metric_key': truth['metric_key'],
        'cohort': selected[query['inchikey14']], 'spectrum': binned.tolist(),
        'peaks': mz.tolist(), 'intensities': intensity.tolist(),
        'mass': float(query['precursor_mz']) - 1.007276466621,
        'adduct': '[M+H]+', 'instrument': str(query['instrument_type']),
        'truth_smiles': truth['smiles'], 'truth_fp': truth['fingerprint'],
        'formula': truth['formula'], 'panels': cls_rows,
    })
# Canonical aliases of held-out structures are excluded before any training.
eval_keys = {row['metric_key'] for row in records if row['cohort'] != 'R3TRAIN'}
records = [row for row in records if row['cohort'] != 'R3TRAIN'
           or row['metric_key'] not in eval_keys]
cohort_keys = {cohort: {r['metric_key'] for r in records if r['cohort'] == cohort}
               for cohort in ('R3TRAIN', 'R3DEV', 'R3HOLD')}
assert not cohort_keys['R3TRAIN'] & (cohort_keys['R3DEV'] | cohort_keys['R3HOLD'])
assert not cohort_keys['R3DEV'] & cohort_keys['R3HOLD']
with (OUT / 'queries.jsonl').open('w') as stream:
    for row in records:
        stream.write(json.dumps(row) + '\n')
report = {
    'source': 'competition train.parquet and own R3 panels',
    'protocol': 'bounded prototype pilot, label-free 64-candidate FPNet shortlist',
    'selection_seed': 'post-glacier-pilot-v1', 'supported_adduct': '[M+H]+',
    'identity_counts': {key: len(value) for key, value in cohort_keys.items()},
    'query_groups': len(records), 'skipped_groups': skipped,
    'unresolved_structures': sum(item is None for item in cache.values()),
    'inchi_timeout_seconds': 5,
    'canonical_alias_overlap': 0, 'test_labels_used_for_selection': False,
    'queries_sha256': hashlib.sha256((OUT / 'queries.jsonl').read_bytes()).hexdigest(),
}
(OUT / 'manifest.json').write_text(json.dumps(report, indent=2))
(OUT / 'dataset-metadata.json').write_text(json.dumps({
    'id': 'develuse/casmi26-post-glacier-pilots',
    'title': 'CASMI26 Post Glacier Pilots', 'licenses': [{'name': 'other'}],
}))
print(json.dumps({key: value for key, value in report.items() if key != 'skipped_groups'}))
