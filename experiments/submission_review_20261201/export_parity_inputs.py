"""Export existing FRESHDEV numerical-test inputs on node2; no model inference.

Issue #15. No truth ranks, BLIND or HOLDOUT are exported. Existing FRESHDEV
group IDs are retained for numerical pairing only, never passed to the model.
Run on node2, passing a private staging directory as the sole argument.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

destination = Path(sys.argv[1])
destination.mkdir(parents=True, exist_ok=True)
run = Path('/mnt/pmem1/casmi26/runs/L350F')
source = Path('/mnt/pmem1/casmi26/src')
reference_path = run/'cas9_pool_feats_FRESHDEV.npz'
reference = np.load(reference_path, allow_pickle=True)
queries = list(reference['qs'])[:40]
groups = reference['g']
scores = reference['X3'][:, 3]
panels = (pl.read_parquet(run/'prefilter/topk.parquet')
          .filter(pl.col('src') == 1)
          .with_columns(pl.col('mid').cast(pl.String)).sort('mid', 'rank'))
rows = {}
for filename in ('groups_eval0.parquet', 'groups_eval1.parquet'):
    for row in pl.read_parquet(source/filename).to_dicts():
        rows[str(row['mid'])] = [int(i) for i in row['rows']]
needed = sorted({i for query in queries for i in rows[query]})
columns = ['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz',
           'ionization_mode', 'adduct', 'collision_energy_ev']
spectra_table = (pl.scan_parquet('/home/knight2/casmi26/data/train.parquet')
                 .with_row_index('_row').filter(pl.col('_row').is_in(needed))
                 .select(['_row', *columns]).collect())
spectra = {int(row.pop('_row')): row for row in spectra_table.to_dicts()}
records = []
for query in queries:
    smiles = panels.filter(pl.col('mid') == query)['smiles'].to_list()
    expected = scores[groups == query]
    assert len(smiles) == len(expected) and np.isfinite(expected).all()
    records.append({'qid': str(query), 'smiles': smiles,
                    'spectra': [spectra[i] for i in rows[query]],
                    'reference': expected.tolist()})
payload = destination/'parity_inputs.jsonl'
payload.write_text(''.join(json.dumps(record, allow_nan=False)+'\n' for record in records))
manifest = {'issue': 15, 'purpose': 'numerical parity only; no model selection',
            'reference_file': str(reference_path),
            'reference_sha256': hashlib.sha256(reference_path.read_bytes()).hexdigest(),
            'payload_sha256': hashlib.sha256(payload.read_bytes()).hexdigest(),
            'queries': len(records), 'candidate_rows': sum(len(r['smiles']) for r in records),
            'checkpoint_expected_prefix': '7687da0f',
            'original_gate': 'median within-query Spearman >= 0.99',
            'singleton_rule': 'exclude n<2 from undefined rank statistic; require finite scores; report separately'}
(destination/'parity_inputs_manifest.json').write_text(json.dumps(manifest, indent=2))
(destination/'dataset-metadata.json').write_text(json.dumps({
    'id': 'develuse/casmi26-v28b-parity-review-20261201',
    'title': 'CASMI26 V28b parity review 20261201',
    'licenses': [{'name': 'other'}]
}, indent=2))
print(json.dumps(manifest, indent=2))
