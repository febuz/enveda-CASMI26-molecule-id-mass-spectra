from pathlib import Path
import json
from kaggle.api.kaggle_api_extended import KaggleApi
ROOT=Path(__file__).parent;out=ROOT/'reports/research';out.mkdir(parents=True,exist_ok=True)
a=KaggleApi();a.authenticate()
for i in [750330,745072,748524,753724,756504,756741,748068,743254]:
 try:
  t,comments,_=a.forums_topic_show(i)
  (out/f'topic_{i}.json').write_text(json.dumps({'url':f'https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/{i}',
   'title':t.title,'author':t.author_name,'body':t.content,'comments':[{'author':getattr(c,'author_name',''),'body':getattr(c,'content','')} for c in comments]},indent=2,default=str))
  print(json.dumps({'topic':i,'comments':len(comments)}),flush=True)
 except Exception as e:print(json.dumps({'topic':i,'error_type':type(e).__name__}),flush=True)
try:
 q=a.quota_view();q=q.to_dict() if hasattr(q,'to_dict') else q
 (ROOT/'reports/account_quota.json').write_text(json.dumps(q,indent=2,default=str))
except Exception as e:(ROOT/'reports/account_quota.json').write_text(json.dumps({'status':'unavailable','error_type':type(e).__name__}))
