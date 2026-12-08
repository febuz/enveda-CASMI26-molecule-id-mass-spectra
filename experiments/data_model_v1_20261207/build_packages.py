"""Generate versioned M1-M6 package allocation; publication is explicit."""
import hashlib
import json
from pathlib import Path
here=Path(__file__).parent;spec=json.loads((here/'schema.json').read_text())
packages={}
for domain,name in spec['packages'].items():
    tables=[n for n,t in spec['tables'].items() if t['domain']==domain or (domain=='M2' and t['domain']=='chemistry')]
    deps=['control']+(['M2'] if domain in ('M3','M4') else ['M1'] if domain in ('M5','M6') else [])
    packages[domain]={'dataset_slug':'develuse/casmi26-'+domain.lower()+'-'+name.replace('_','-')+'-v1',
                      'publication_status':'planned_not_published','tables':tables,'required_dependencies':deps,
                      'array_files':'arrays/part-*.npy' if domain in ('M5','M6') else 'coordinates/part-*.npy optional' if domain=='M2' else None}
packages['control']={'tables':[n for n,t in spec['tables'].items() if t['domain']=='control']+['model_registry'],
                     'required_dependencies':[],'publication_status':'planned_not_published'}
for domain,dependencies in [('training',['control','M1','M2']),('ranking',['control','M1','M2']),('model_outputs',['control','M1','M2','ranking'])]:
    selected=[n for n,t in spec['tables'].items() if t['domain']==domain] if domain!='model_outputs' else [n for n,t in spec['tables'].items() if t['domain'] in ('models','release') and n!='model_registry']
    packages[domain]={'tables':selected,'required_dependencies':dependencies,'publication_status':'planned_not_published'}
packages['model_files']={'tables':[],'files':['weights/*.safetensors or trusted *.pt','config/*.json','mappings/*.parquet'],
                         'required_dependencies':['control'],'publication_status':'planned_not_published'}
allocated=[n for p in packages.values() for n in p['tables']]
assert len(allocated)==len(set(allocated))==len(spec['tables'])
manifest={'schema_version':spec['schema_version'],'schema_sha256':hashlib.sha256((here/'schema.json').read_bytes()).hexdigest(),
          'packages':packages,'dependency_rule':'Every consumed release is pinned by dataset slug, version, manifest SHA and exact file SHA. Optional feature packages are declared per recipe; missing features remain masked.',
          'manifest_required_fields':['schema_version','schema_sha256','dataset_slug','dataset_version','code_commit','tables','files','dependencies','arrays'],
          'array_descriptor_required_fields':['artifact_id','path','sha256','shape','dtype','normalization','model_id','preprocess_id','row_map_path','row_map_sha256'],
          'producer_rules':['Arrow columns/order/nullability and table metadata must match schema.json.',
                            'No training-only tables are attached to an inference bundle.',
                            'No inference join on true query structure or InChIKey; spectrum/query IDs are handles only.',
                            'Different machines retain distinct lineage executions but share identity/preprocessing policies.',
                            'Raw, feature, labels, model weights and predictions are immutable separate artifacts.'],
          'actual_published_pilot':'develuse/casmi26-mass-factory-stereo-pilot/1; legacy pilot, not a complete M2 v1 release'}
(here/'packages.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'packages':len(packages),'allocated_tables':len(allocated)}))
