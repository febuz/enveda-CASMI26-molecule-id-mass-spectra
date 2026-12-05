"""Explicitly requested cleanup: only reproducible CASMI competition downloads.

Never follows symlinks or deletes scripts, reports, credentials or user documents.
"""
from pathlib import Path
import json,datetime
ROOT=Path(__file__).parent;folder=Path('/Users/develuse/Downloads/CASMI2026')
audit=json.loads((folder/'data_audit.json').read_text());known={f['name']:f for f in audit['files']}
receipt={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'authorization':'User: Je hoeft nooit op deze computer te testen dus haal overbodige datasets weg',
 'restore':'kaggle competitions download -c enveda-CASMI26-molecule-id-mass-spectra -f <file> -p <remote-workdir>',
 'deleted':[]}
for name in ['train.parquet','test.parquet']:
 p=folder/name
 if p.is_symlink():raise RuntimeError('Refuse symlink')
 if not p.exists():continue
 if p.stat().st_size!=known[name]['bytes']:raise RuntimeError('Unexpected source size: '+name)
 receipt['deleted'].append({'path':str(p),**known[name],'checksum_source':'Original verified download audit, 2026-11-13'})
 p.unlink()
out=ROOT/'reports/local_data_cleanup.json';out.write_text(json.dumps(receipt,indent=2))
print(json.dumps({'removed_bytes':sum(x['bytes'] for x in receipt['deleted']),'files':len(receipt['deleted'])}))
