"""Fetch host rulings and pinned public model metadata, without credentials in output."""
from pathlib import Path
import json, requests, hashlib

ROOT=Path(__file__).parent;OUT=ROOT/'reports/research';OUT.mkdir(parents=True,exist_ok=True)

def get(url):
 r=requests.get(url,headers={'User-Agent':'CASMI26-research/1.0'},timeout=60)
 r.raise_for_status();return r.content

def main():
 from kaggle.api.kaggle_api_extended import KaggleApi
 a=KaggleApi();a.authenticate()
 for topic in [745604,744338,742991,750330,746430]:
  try:
   t,cs,_=a.forums_topic_show(topic)
   record={'url':f'https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/{topic}',
     'title':t.title,'author':t.author_name,'body':t.content,
     'comments':[{'author':getattr(c,'author_name',''),'body':getattr(c,'content','')} for c in cs]}
   (OUT/f'topic_{topic}.json').write_text(json.dumps(record,indent=2,default=str))
   print(json.dumps({'topic':topic,'title':t.title,'comments':len(cs)}),flush=True)
  except Exception as e:print(json.dumps({'topic':topic,'error':type(e).__name__}),flush=True)
 model='roman-bushuiev/DreaMS';meta=json.loads(get(f'https://huggingface.co/api/models/{model}?blobs=true'))
 (OUT/'dreams_hf_metadata.json').write_text(json.dumps(meta,indent=2))
 print(json.dumps({'hf_model':model,'revision':meta['sha'],'files':[{'name':f['rfilename'],'size':f.get('size'),'lfs':f.get('lfs')} for f in meta['siblings']]}),flush=True)

if __name__=='__main__':main()
