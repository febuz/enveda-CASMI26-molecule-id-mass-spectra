"""Remote-only input inspection; never opens BLIND/R3EVAL/confirmation labels."""
import json
import subprocess
import sys
from pathlib import Path

subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'kaggle==2.2.5',
                'kagglesdk==0.1.38', 'six', 'requests', 'polars', 'pyarrow',
                'rdkit==2026.03.3'], check=True)
from kaggle.api.kaggle_api_extended import KaggleApi
import polars as pl
import torch
api = KaggleApi()
api.authenticate()
root = Path('/content/fragment_proof_inputs')
root.mkdir(exist_ok=True)
for dataset, names in {
    'casmi26-v35-replay-review-20261201': ['v35_base.parquet', 'replay_inputs_manifest.json'],
    'casmi26-v30-isomer-panels': ['queries.parquet', 'groups.json', 'FRESHDEV.parquet'],
}.items():
    directory = root / dataset
    directory.mkdir(exist_ok=True)
    for name in names:
        if not (directory / name).exists():
            api.dataset_download_file('develuse/' + dataset, name, path=str(directory), quiet=True)
        print(json.dumps({'download': name, 'exists': (directory / name).exists()}), flush=True)
for p in root.rglob('*.parquet'):
    frame = pl.read_parquet(p)
    print(json.dumps({'file': p.name, 'shape': frame.shape,
                      'schema': {k: str(v) for k, v in frame.schema.items()}}), flush=True)
base = pl.read_parquet(root / 'casmi26-v35-replay-review-20261201/v35_base.parquet')
query = pl.read_parquet(root / 'casmi26-v30-isomer-panels/queries.parquet')
groups = json.loads((root / 'casmi26-v30-isomer-panels/groups.json').read_text())
print(json.dumps({'cuda': torch.cuda.is_available(), 'gpu': torch.cuda.get_device_name(0),
                  'base_groups': base['gid'].n_unique(), 'group_lookup_entries': len(groups),
                  'gid_lookup_matches': len(set(base['gid']) & set(groups)),
                  'query_key_coverage': len(set(base['key']) & set(query['inchikey14'])),
                  'pandas_imported': 'pandas' in sys.modules}), flush=True)
