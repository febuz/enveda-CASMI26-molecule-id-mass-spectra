"""Read public forum/notebook sources only; never execute third-party code."""
from pathlib import Path
import ast,datetime,hashlib,json,re
from kaggle.api.kaggle_api_extended import KaggleApi
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'reports/research/forum_techniques_20261118';OUT.mkdir(exist_ok=True)
api=KaggleApi();api.authenticate()
refs=['sachchidanandadaki/casmi26','ozertuu/0-492-casmi26-dual-neural-physical-isomer',
'akihirokkkkk/casmi26-public-alex-v14-reproduction-20261117','aryanawasthiteykik/casmi26-gpu-fingerprint-fragmentation-ranker',
'ccuuuuy/casmi26-0-492-test-set-network-rerank','toasthink/casmi26-gs-egnn-analysis']
reviews=[]
for ref in refs:
 folder=OUT/'notebooks'/ref.split('/')[0];folder.mkdir(parents=True,exist_ok=True)
 try:
  api.kernels_pull(ref,path=str(folder),metadata=True,quiet=True)
  paths=list(folder.glob('*.ipynb'))+list(folder.glob('*.py'))
  summaries=[]
  for path in paths:
   if path.suffix=='.ipynb':
    n=json.loads(path.read_text());code='\n'.join(''.join(c.get('source',[])) for c in n['cells'] if c['cell_type']=='code')
   else:code=path.read_text()
   imports=sorted(set(re.findall(r'^(?:from|import) ([A-Za-z0-9_.]+)',code,re.M)))
   defs=re.findall(r'^\s*(?:async )?(?:def|class) ([A-Za-z0-9_]+)',code,re.M)
   summaries.append({'path':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'code_sha256':hashlib.sha256(code.encode()).hexdigest(),'code_lines':len(code.splitlines()),'imports':imports,'functions':defs[:180]})
  row={'ref':ref,'url':'https://www.kaggle.com/code/'+ref,'sources':summaries,'executed_third_party_code':False}
  reviews.append(row);print(json.dumps(row),flush=True)
 except Exception as exc:reviews.append({'ref':ref,'error_type':type(exc).__name__});print(ref,type(exc).__name__,flush=True)
(OUT/'notebook_sources.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviews':reviews},indent=2))
for topic in [748524,756504,756741,743395,750241,744417,745148,750330]:
 try:
  t,cs,_=api.forums_topic_show(topic)
  row={'url':f'https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/{topic}',
       'title':t.title,'author':t.author_name,'body':t.content,'comments':[{'author':getattr(c,'author_name',''),'body':getattr(c,'content','')} for c in cs],
       'utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
  (OUT/f'topic_{topic}.json').write_text(json.dumps(row,indent=2,default=str));print(json.dumps({'topic':topic,'title':t.title,'comments':len(cs)}),flush=True)
 except Exception as exc:print(topic,type(exc).__name__,flush=True)
