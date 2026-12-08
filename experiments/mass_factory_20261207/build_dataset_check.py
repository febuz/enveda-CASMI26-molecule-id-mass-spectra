"""Private CPU readback of all actual Kaggle pilot bytes and basic joins."""
import json
from pathlib import Path
out=Path(__file__).parent/'dataset_check';out.mkdir(exist_ok=True)
code='''import hashlib, json
from pathlib import Path
import polars as pl
roots=[p.parent for p in Path('/kaggle/input').rglob('files_manifest.json') if (p.parent/'pilot_summary.json').is_file()]
assert len(roots)==1, 'Expected one pilot dataset'
root=roots[0];manifest=json.loads((root/'files_manifest.json').read_text())
for name,spec in manifest.items():
    p=root/name
    assert p.stat().st_size==spec['bytes'], name
    with p.open('rb') as handle: assert hashlib.file_digest(handle,'sha256').hexdigest()==spec['sha256'],name
d=pl.read_parquet(str(root/'structures-*.parquet')).sort('source_row_id')
q=pl.read_parquet(root/'query_hypotheses.parquet');c=pl.read_parquet(root/'query_candidates.parquet')
checks={'rows_10000':d.height==10000,'no_source_row_duplicates':d['source_row_id'].n_unique()==10000,
        'no_failed_rows':d.filter(pl.col('status')!='ok').is_empty(),'full_representation_count':d['representation_key'].n_unique()==10000,
        'metric_deferred':d['metric_key'].null_count()==10000,
        'fp_lengths':all(len(x)==512 for x in d['morgan4096']) and all(len(x)==512 for x in d['morgan4096_chiral']),
        'candidate_structure_fk':c.join(d.select('representation_key'),on='representation_key',how='anti').is_empty(),
        'candidate_query_fk':c.join(q.select('query_id'),on='query_id',how='anti').is_empty()}
report={'passed':all(checks.values()),'checks':checks,'files_verified':len(manifest),
        'dataset':'develuse/casmi26-mass-factory-stereo-pilot','rows':d.height,'query_rows':q.height,'candidate_rows':c.height,
        'scope':'Kaggle CPU byte readback/PK/FK/structure checks; no ranking result'}
Path('/kaggle/working/dataset_readback.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));assert report['passed']
'''
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},
    'cells':[{'cell_type':'code','id':'pilot-dataset-readback','metadata':{},'execution_count':None,'outputs':[],'source':code.splitlines(True)}]}
(out/'notebook.ipynb').write_text(json.dumps(nb))
(out/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-mass-factory-dataset-check','title':'CASMI26 Mass Factory Dataset Check',
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_internet':False,
    'dataset_sources':['develuse/casmi26-mass-factory-stereo-pilot'],'competition_sources':[],'kernel_sources':[]},indent=2))
