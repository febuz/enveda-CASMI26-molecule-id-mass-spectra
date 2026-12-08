"""Remove only CASMI cache files that match the read-back remote asset manifest."""
from pathlib import Path
import hashlib,json,datetime
ROOT=Path(__file__).parent
manifest=json.loads((ROOT/'reports/remote_asset_manifest/manifest.json').read_text())
receipt={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'remote_dataset':'develuse/casmi26-ensemble-assets',
 'remote_dataset_version':manifest['version'],'manifest_sha256':hashlib.sha256((ROOT/'reports/remote_asset_manifest/manifest.json').read_bytes()).hexdigest(),
 'authorization':'User requested removal of superfluous local datasets; large assets stay on Kaggle.',
 'deleted':[],'retained_mismatch':[]}
for folder in [Path('/Users/develuse/Kaggle/CASMI/CASMI2026/assets'),Path('/private/tmp/casmi_rebuild/assets')]:
 for name,entry in manifest['files'].items():
  if Path(name).suffix not in {'.parquet','.npz','.whl','.zip'}:continue
  for p in [folder/name,folder/'wheels'/name] if name.endswith('.whl') else [folder/name]:
   if not p.is_file() or p.is_symlink():continue
   actual=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
   if actual!=entry['sha256']:
    receipt['retained_mismatch'].append(str(p));continue
   receipt['deleted'].append({'path':str(p),'bytes':p.stat().st_size,'sha256':actual})
   p.unlink()
(ROOT/'reports/local_asset_cleanup.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps({'removed_directory_entry_bytes':sum(x['bytes'] for x in receipt['deleted']),
 'files':len(receipt['deleted']),'retained_mismatch':receipt['retained_mismatch'],
 'note':'Directory-entry sizes may count hard links twice; df is the physical free-space measure.'}))
