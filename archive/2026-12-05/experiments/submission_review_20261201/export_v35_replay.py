"""Node2 evidence export only; fixed V35 predictions, no model inference."""
import hashlib
import json
import shutil
from pathlib import Path

source = Path('/mnt/pmem1/casmi26/runs/ideas/v35')
destination = Path('/mnt/pmem1/casmi26/review_v35_replay_20261201')
destination.mkdir(exist_ok=True)
manifest = {'issue': 15, 'purpose': 'exploratory identity-grouped production-replay audit', 'files': {}}
for name in ('v35_base.parquet', 'scores_ice.jsonl', 'scores_gl.jsonl'):
    shutil.copyfile(source/name, destination/name)
    manifest['files'][name] = {'sha256': hashlib.file_digest((destination/name).open('rb'), 'sha256').hexdigest(),
                               'bytes': (destination/name).stat().st_size}
(destination/'replay_inputs_manifest.json').write_text(json.dumps(manifest, indent=2))
(destination/'dataset-metadata.json').write_text(json.dumps({
    'id': 'develuse/casmi26-v35-replay-review-20261201',
    'title': 'CASMI26 V35 replay review 20261201', 'licenses': [{'name': 'other'}]
}, indent=2))
print(json.dumps(manifest, indent=2))
