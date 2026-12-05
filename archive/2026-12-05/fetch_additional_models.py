"""Small public metadata only. Never download weights to the laptop."""
from pathlib import Path
import json,subprocess,base64,hashlib,requests
ROOT=Path(__file__).parent;out=ROOT/'reports/research';manifest=[]
for repo in ['coleygroup/MIST','coleygroup/FRIGID']:
 info=json.loads(subprocess.check_output(['gh','api','repos/'+repo],text=True))
 sha=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/commits/{info["default_branch"]}'],text=True))['sha']
 files=[]
 tree=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/git/trees/{sha}?recursive=1'],text=True))['tree']
 available={t['path'] for t in tree if t['type']=='blob'}
 for name in ['README.md','LICENSE','LICENSE.txt','LICENSE.md']:
  if name not in available:continue
  r=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/contents/{name}?ref={sha}'],text=True))
  data=base64.b64decode(r['content']);p=out/'source_snapshots'/repo.replace('/','__')/name
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  files.append({'path':name,'sha256':hashlib.sha256(data).hexdigest()})
 manifest.append({'repo':repo,'revision':sha,'license':(info.get('license') or {}).get('spdx_id'),'files':files})
for record in ['23303289','19685145']:
 r=requests.get('https://zenodo.org/api/records/'+record,timeout=60)
 if r.status_code!=200:
  manifest.append({'zenodo_record':record,'status':r.status_code});continue
 d=r.json();summary={'record':record,'doi':d.get('doi'),'title':d['metadata'].get('title'),
  'license':d['metadata'].get('license'),'files':[{'key':f['key'],'size':f['size'],'checksum':f.get('checksum'),'url':f['links'].get('self')} for f in d.get('files',[])]}
 (out/f'zenodo_{record}_metadata.json').write_text(json.dumps(summary,indent=2))
 manifest.append(summary)
(out/'additional_model_sources.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps([{'source':m.get('repo',m.get('record',m.get('zenodo_record'))),'files':len(m.get('files',[]))} for m in manifest]))
