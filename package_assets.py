from pathlib import Path
import json,hashlib,zipfile,os
from datetime import datetime,timezone
ROOT=Path(__file__).parent;assets=ROOT/'assets'
for f in (assets/'wheels').glob('*.whl'):
 target=assets/f.name
 if not target.exists():os.link(f,target)
with zipfile.ZipFile(assets/'project_source.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
 for f in (ROOT/'src').glob('*.py'):z.write(f,'src/'+f.name)
 for name in ['make_validation.py','platform_parity.py','benchmark_and_test.py','prepare_full.py','select_local.py','make_notebooks.py']:
  z.write(ROOT/name,name)
 for name in ['LEESMIJ.txt','requirements.txt','benchmark_canonical_cache.py','test_parallel_chemistry.py']:
  if (ROOT/name).exists():z.write(ROOT/name,name)
if not (assets/'selection.json').exists():(assets/'selection.json').write_text(json.dumps({'weights':[1.,0.],'features':[],
 'status':'analogue baseline; learned ranker promotion pending current-reference validation'},indent=2))
manifest={'version':4,'created_utc':datetime.now(timezone.utc).isoformat(),'stage':'optimized four-CPU retrieval, reproducible ensemble candidate and offline runtime dependencies',
 'training_raw_keys':275810,'coconut_raw_keys':479689,'reference':json.loads((assets/'reference_manifest.json').read_text()),
 'metric':'RDKit 2026.03.3, remove stereo before tautomer canonicalization, then InChIKey14',
 'external_candidate_canonicalization':'lazy within actual query mass windows; raw structure counts are not metric-deduplicated total counts',
 'contains_test_data':False,'contains_credentials':False,'platform_policy':'Colab GPU development; Kaggle compatibility and offline inference',
 'platform_validation_at_packaging':{'local_cpu':'125 official identity checks; 156-identity retrieval validation; 400 predictions unchanged with 4.55x speedup',
 'colab_gpu':'pending accessible signed-in runtime','kaggle_cpu_training':'passed version 7; CPU folds reproduce local exactly',
 'kaggle_cpu_inference':'full optimized run in progress; final run has a 32400-second competition budget','kaggle_gpu':'pending Colab validation'},'files':{}}
for f in sorted(assets.iterdir()):
 if f.is_file() and f.name not in ['manifest.json','dataset-metadata.json']:
  manifest['files'][f.name]={'sha256':hashlib.file_digest(f.open('rb'),'sha256').hexdigest(),'bytes':f.stat().st_size}
  if f.suffix=='.zip':
   with zipfile.ZipFile(f) as z:manifest['files'][f.name]['expanded_files']={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if not n.endswith('/')}
(assets/'manifest.json').write_text(json.dumps(manifest,indent=2))
meta=json.loads((assets/'dataset-metadata.json').read_text());meta['description']='Private CASMI26 retrieval and ensemble assets. Contains a query-independent 120,000-spectrum sparse reference library, 275,810 training structure keys and 479,689 COCONUT November 2026 structure keys, source provenance, reproducible code, offline RDKit wheels and validation artifacts where available. Raw structure counts are not a metric-deduplicated union. GPU training belongs in Colab; Kaggle is for compatibility and offline inference. No test inputs, hidden answers or API credentials are included. See manifest.json for current validation status and LICENSES.txt for component rights.'
(assets/'dataset-metadata.json').write_text(json.dumps(meta,indent=2))
print(json.dumps({'files':len(manifest['files']),'total_bytes':sum(x['bytes'] for x in manifest['files'].values())}))
