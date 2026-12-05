"""Prepare primary-source spectra on Kaggle and inspect their JSON schema."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).parent
def main():
 source='''from pathlib import Path
import hashlib,json,requests,time
OUT=Path('/kaggle/working');t=time.monotonic()
url='https://github.com/MassBank/MassBank-data/releases/download/2026.11/MassBank.json'
expected='293e4738173558c3c344b7eb9ecb05187ada8e99922c65d216060f7b981e472d'
path=OUT/'MassBank_2026_11.json';sha=hashlib.sha256()
with requests.get(url,stream=True,timeout=120) as r:
 r.raise_for_status()
 with path.open('wb') as f:
  for block in r.iter_content(8*1024*1024):
   if block:f.write(block);sha.update(block)
assert sha.hexdigest()==expected
data=json.loads(path.read_bytes())
if isinstance(data,list):first=data[0];count=len(data);root_keys=None
elif isinstance(data,dict):
 root_keys=list(data)[:20]
 value=next((v for v in data.values() if isinstance(v,list) and v),None)
 first=value[0] if value is not None else next(iter(data.values()));count=len(value) if value is not None else len(data)
report={'status':'prepared','source_url':url,'release':'2026.11','source_sha256':sha.hexdigest(),
 'bytes':path.stat().st_size,'root_type':type(data).__name__,'root_keys':root_keys,'record_count':count,
 'first_record':first,'seconds':time.monotonic()-t,
 'paper':'https://doi.org/10.1093/nar/gkaf1193',
 'eligibility':'Per-record licences, structure/formula checks and competition overlap must be checked before benchmark inclusion.',
 'dataset_tested_locally':False}
examples={}
for obj in data:
 kind=str(obj.get('@type','unknown'))
 if kind not in examples:examples[kind]=obj
report['node_examples']=examples
del data
msp_url='https://github.com/MassBank/MassBank-data/releases/download/2026.11/MassBank_NISTformat.msp'
msp=OUT/'MassBank_2026_11.msp';msp_sha=hashlib.sha256()
with requests.get(msp_url,stream=True,timeout=120) as r:
 r.raise_for_status()
 with msp.open('wb') as f:
  for block in r.iter_content(8*1024*1024):
   if block:f.write(block);msp_sha.update(block)
assert msp_sha.hexdigest()=='436efa9197ba7e255f6da0822fe2172f47422c3529d63df5afc607cdb012d236'
with msp.open() as f:report['msp_first_lines']=[next(f).rstrip() for _ in range(45)]
report['msp_sha256']=msp_sha.hexdigest()
report['msp_format_note']='NIST-format MSP is an export syntax here; source measurements are MassBank, not the proprietary NIST library.'
(OUT/'massbank_schema.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2)[:18000])
'''
 cells=[{'cell_type':'markdown','metadata':{},'source':['# Independent spectra source preparation\n','Primary measured MassBank data, pinned November 2026 release. Remote storage only. This preparation is not an independent benchmark until overlap and metadata checks are complete.']},
 {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]
 for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
 folder=ROOT/'kaggle/casmi26-independent-spectra-source';folder.mkdir(parents=True,exist_ok=True)
 (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':cells},indent=1))
 (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-independent-spectra-source','title':'CASMI26 independent spectra source',
 'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':True,
 'dataset_sources':[],'kernel_sources':[],'competition_sources':[]},indent=2))
 print('Remote primary-source preparation notebook generated.')

if __name__=='__main__':main()
