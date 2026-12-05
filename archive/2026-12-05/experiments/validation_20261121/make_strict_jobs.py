from pathlib import Path
import json,hashlib,sys,ast
B=Path(__file__).parent

def notebook(slug,code,gpu=False,sources=()):
    ast.parse(code);folder=B/slug;folder.mkdir(exist_ok=True)
    nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'}},'cells':[
      {'cell_type':'markdown','metadata':{},'source':['# Strict scaffold validation\nReserved molecules and their scaffolds are excluded before training. Confirmation is not scored.']},
      {'cell_type':'code','metadata':{},'source':code.splitlines(True),'execution_count':None,'outputs':[]}]}
    (folder/'notebook.ipynb').write_text(json.dumps(nb))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':gpu,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'] if gpu else [],'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra'] if gpu else [],'kernel_sources':list(sources)}))
    print(folder)

guard=(B/'strict_split.py').read_text()
if sys.argv[-1]=='check':
    tests='''
from pathlib import Path
import json
meta=pl.DataFrame({'row_id':[0,1,2,3,4,5],'normalized_smiles':['alias1','alias2','old','train','bad','missing'],'inchikey14':['R1','R2','R3','R4','R5','R6']})
mapping=pl.DataFrame({'normalized_smiles':['alias1','alias2','old','train','bad'],'metric_key':['A','A','B','C','D']})
manifest=pl.DataFrame({'metric_key':['A','B','C','D'],'scaffold':['shared','shared','safe','bad'],'split':['CONFIRM_RESERVED','CONSUMED','TRAIN','QUARANTINE']})
r,v,e,report=strict_training_rows(meta,mapping,manifest)
checks={'alias_exclusion':not any(x in r['raw_inchikey14'] for x in ['R1','R2']),
'consumed_scaffold_exclusion':'R3' not in r['raw_inchikey14'],
'quarantine_exclusion':'R5' not in r['raw_inchikey14'],
'unmapped_exclusion':'R6' not in r['raw_inchikey14'],
'eligible_row_retained':r['row_id'].to_list()==[3],
'canonical_key_used':r['inchikey14'].to_list()==['C'],
'zero_reserved_overlap':report['reserved_identity_overlap']==report['reserved_scaffold_overlap']==0}
for name,mp,mf in [('duplicate_mapping',pl.concat([mapping,mapping.head(1)]),manifest),('duplicate_identity',mapping,pl.concat([manifest,manifest.head(1)])),('unknown_split',mapping,manifest.with_columns(pl.lit('UNKNOWN').alias('split'))),('missing_scaffold',mapping,manifest.with_columns(pl.lit(None,dtype=pl.String).alias('scaffold'))),('no_reservations',mapping,manifest.with_columns(pl.lit('TRAIN').alias('split')))]:
 try:strict_training_rows(meta,mp,mf)
 except ValueError:checks[name]=True
 else:raise AssertionError(name)
assert all(checks.values())
result={'checks':checks,'passed':len(checks),'synthetic_only':True,'model_accuracy_measured':False}
Path('/kaggle/working/strict_split_check.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
'''
    notebook('casmi26-strict-scaffold-check',guard+tests)
else:
    worker=(B/'fpnet_strict_train.py').read_text()
    code=f'''from pathlib import Path
import os,sys,subprocess,json,hashlib
P=Path('/tmp/np_strict');P.mkdir(exist_ok=True)
(P/'worker.py').write_text({worker!r});(P/'strict_split.py').write_text({guard!r})
I=Path('/kaggle/input');D=next(I.rglob('metric_identity_manifest.parquet')).parent
PIN=P/'pinned';dirs=sorted({{str(p.parent) for p in I.rglob('rdkit-2026.3.3-*.whl')}});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[a for d in dirs for a in ['--find-links',d]],'--target',str(PIN),'rdkit==2026.3.3'],check=True)
OUT=Path('/kaggle/working/strict_fpnet');OUT.mkdir(exist_ok=True)
args=[sys.executable,str(P/'worker.py'),'--train',str(next(I.rglob('train.parquet'))),'--out',str(OUT),'--validation-manifest',str(next(I.rglob('validation_manifest.parquet'))),'--audit-keys-json','[]','--identity-manifest-dir',str(D),'--models','mlp,tf','--epochs-mlp','12','--epochs-tf','6','--budget-min','170']
env=dict(os.environ,PYTHONPATH=str(PIN),PYTHONUNBUFFERED='1')
with (OUT/'worker.log').open('w') as log:
 result=subprocess.run(args,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=11500)
print((OUT/'worker.log').read_text()[-6000:]);assert result.returncode==0
(OUT/'source_manifest.json').write_text(json.dumps({{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in P.glob('*.py')}},indent=2))
'''
    notebook('casmi26-strict-scaffold-fpnet',code,gpu=True,sources=['develuse/casmi26-np-identity-manifest'])
