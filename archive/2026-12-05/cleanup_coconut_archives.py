"""Remove only the two cached COCONUT download archives after hash matching."""
from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).parent
provenance=json.loads(Path('/Users/develuse/Kaggle/CASMI/CASMI2026/assets/coconut_provenance.json').read_text())
receipt={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':provenance,
 'remote_derived_catalog':'develuse/casmi26-ensemble-assets version 4 / coconut_catalog.parquet',
 'authorization':'User requested removal of superfluous local datasets.','deleted':[]}
for p in [Path('/Users/develuse/Kaggle/CASMI/CASMI2026/coconut_download.zip'),Path('/private/tmp/casmi_rebuild/coconut_download.zip')]:
 if not p.exists():continue
 if p.is_symlink():raise RuntimeError('Refuse symlink')
 sha=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
 if sha!=provenance['sha256']:raise RuntimeError('Unexpected archive hash')
 receipt['deleted'].append({'path':str(p),'bytes':p.stat().st_size,'sha256':sha});p.unlink()
(ROOT/'reports/local_coconut_cleanup.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps({'removed_directory_entry_bytes':sum(x['bytes'] for x in receipt['deleted']),'files':len(receipt['deleted'])}))
