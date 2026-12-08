"""CPU-only, label-free context audit using existing Search vectors; no quality metric."""
import glob,hashlib,json,time,sys
from pathlib import Path
import numpy as np
import polars as pl
from context_guard import normalized_context,retrieve
START=time.monotonic();BASE=Path('/media/knight2/claude-data/knight1')
LIB=BASE/'arm_deploy_20261206/search_library';EMB=BASE/'casmi26_ultrams/emb_search'
TRAIN=Path('/home/knight2/casmi26/data/train.parquet')
manifest=Path('/mnt/pmem1/casmi26/submit_repo/reports/fresh_np_manifest/fresh_np_manifest.parquet')
assert not str(TRAIN).startswith('/Users/')
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
receipt=json.loads((LIB/'receipt.json').read_text())
for name in ['lib_rows.npy','lib_es.npy']:
    assert sha(LIB/name)==receipt['files_sha256'][name],name
rows=np.load(LIB/'lib_rows.npy');vectors=np.load(LIB/'lib_es.npy',mmap_mode='r')
assert len(rows)==len(vectors) and np.all(rows[1:]>rows[:-1])
m=pl.read_parquet(manifest).filter(pl.col('cohort')=='DEV');allowed=set(m['key'].to_list())
g=pl.concat([pl.read_parquet(f) for f in sorted(glob.glob('/mnt/pmem1/casmi26/runs/s1v7/panels/panels_FRESHDEV_p*/groups_eval*.parquet'))]).filter(pl.col('key').is_in(m['key'].implode()))
meta=pl.read_parquet(TRAIN,columns=['inchikey14','ionization_mode','adduct']).with_row_index('row_id')
full_p=meta['ionization_mode'].to_numpy();full_a=meta['adduct'].to_numpy()
ES=[np.load(EMB/f'ES_{a}_{b}.npy',mmap_mode='r') for a,b in [(0,1270000),(1270000,2539608)]]
OK=[np.load(EMB/f'OKS_{a}_{b}.npy') for a,b in [(0,1270000),(1270000,2539608)]]
selected=[]
for item in sorted(g.to_dicts(),key=lambda x:hashlib.sha256(('V39ad61207|'+x['key']).encode()).hexdigest()):
    good=[int(r) for r in item['rows'] if OK[int(r)>=1270000][int(r)%1270000]]
    if not good:continue
    row=good[0]
    try:context=normalized_context(full_p[row],full_a[row])
    except ValueError:continue
    selected.append((item['mid'],item['key'],row,context))
    if len(selected)==32:break
assert len(selected)==32,'sample incomplete'
# Stricter than deploy: exclude all cohort raw keys, identically in all arms.
# Canonical aliases are NOT fully audited here, so no quality claim is permitted.
keep=~np.isin(meta['inchikey14'].to_numpy()[rows],list(allowed));pos=np.flatnonzero(keep)
librows=rows[pos]; lp=[];la=[];contradictions=0
for row in librows:
    try:ctx=normalized_context(full_p[int(row)],full_a[int(row)])
    except ValueError:ctx=normalized_context(None,None);contradictions+=1
    lp.append(ctx.polarity or '');la.append(ctx.adduct or '')
lp=np.asarray(lp);la=np.asarray(la)
Q=np.array([ES[r>=1270000][r%1270000] for _,_,r,_ in selected],dtype=np.float32)

def chunks():
    for i in range(0,len(pos),20000):
        ix=pos[i:i+20000]
        yield librows[i:i+20000],np.asarray(vectors[ix],dtype=np.float32),lp[i:i+20000],la[i:i+20000]

retrieval_started=time.monotonic();out=retrieve(Q,chunks(),[x[3] for x in selected]);retrieval_seconds=time.monotonic()-retrieval_started
counts={}
for policy,neighbors in out['neighbors'].items():
    per=[]
    for (_,_,row,ctx),(scores,rr) in zip(selected,neighbors):
        ii=np.searchsorted(librows,rr);assert np.array_equal(librows[ii],rr)
        per.append({'query_row':row,'neighbors':len(rr),'different_polarity':int((lp[ii]!=(ctx.polarity or '')).sum()),
                    'different_adduct':int((la[ii]!=(ctx.adduct or '')).sum()),'query_polarity':ctx.polarity,'query_adduct':ctx.adduct})
    counts[policy]={'queries':len(per),'neighbors':sum(x['neighbors'] for x in per),
      'different_polarity':sum(x['different_polarity'] for x in per),'different_adduct':sum(x['different_adduct'] for x in per),
      'queries_with256neighbors':sum(x['neighbors']==256 for x in per),'per_query':per}
report={'status':'METADATA_AUDIT_COMPLETE_NOT_QUALITY','source_sha256':sha(__file__),'context_guard_sha256':sha(Path(__file__).with_name('context_guard.py')),
 'library_receipt_sha256':sha(LIB/'receipt.json'),'library_rows_sha256':sha(LIB/'lib_rows.npy'),'library_vectors_sha256':receipt['files_sha256']['lib_es.npy'],
 'checkpoint_sha256':receipt['checkpoint']['model_pt_sha256'],'manifest_sha256':sha(manifest),
 'sample_mid_sha256':hashlib.sha256(json.dumps([x[0] for x in selected]).encode()).hexdigest(),'library_rows':len(librows),'source_library_rows':len(rows),
 'contradictory_library_context_rows':contradictions,'exclusion':'all FRESHDEV DEV raw host keys, identical for all policies; stricter than deploy, aliases not certified',
 'policies':counts,'retrieval_seconds':retrieval_seconds,'seconds':time.monotonic()-START,'gpu_used':False,'quality_measured':False,
 'pandas_imported':'pandas' in sys.modules,'limitations':['Single view per32reusedDEVqueries','Context mismatch is not proof of harmful spectral evidence','No candidate/truth ranking evaluation','No production parity or canonical clean-exposure claim','No model/head training or new embeddings']}
Path('metadata_report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='policies'}),flush=True)
print(json.dumps({p:{k:v for k,v in d.items() if k!='per_query'} for p,d in counts.items()}),flush=True)
