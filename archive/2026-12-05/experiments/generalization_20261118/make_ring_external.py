"""Pin two small public measured libraries; keep downloads and all data remote."""
from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117';slug='casmi26-ring-family-extra-data'
source=(ROOT/'reports/research/ring_family_20261118/msnlib_targetmol_source.json').read_text();meta=json.loads(source);assert len(meta['files'])==2
s="from pathlib import Path\nimport sys,subprocess,json,hashlib,urllib.request\nPROJECT=Path('/tmp/ring_external');PROJECT.mkdir(exist_ok=True)\n"
for n,p in {'ring_ontology.py':BASE/'ring_ontology.py','curate_ring_external.py':BASE/'curate_ring_external.py','numeric_contract.py':OLD/'numeric_contract.py','isolated_catalog_runtime.py':OLD/'isolated_catalog_runtime.py'}.items():
    text=p.read_text();ast.parse(text);s+=f"(PROJECT/{n!r}).write_text({text!r})\n"
s+=f"(PROJECT/'source.json').write_text({source!r})\n"
s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
OUT=Path('/kaggle/working/ring_external');OUT.mkdir(exist_ok=True);DOWNLOADS=OUT/'original_measured_sources';DOWNLOADS.mkdir(exist_ok=True)
source=json.loads((PROJECT/'source.json').read_text())
for item in source['files']:
    target=DOWNLOADS/item['key'];request=urllib.request.Request(item['links']['self'],headers={'User-Agent':'CASMI26-open-research/1.0'})
    with urllib.request.urlopen(request,timeout=90) as response,target.open('wb') as stream:
        while chunk:=response.read(1024*1024):stream.write(chunk)
    assert target.stat().st_size==item['size']
    assert 'md5:'+hashlib.file_digest(target.open('rb'),'md5').hexdigest()==item['checksum']
PILOT=next(INPUT.rglob('ring_data_report.json')).parent
arguments=[x for n,v in [('downloads',DOWNLOADS),('source',PROJECT/'source.json'),('pilot',PILOT),('out',OUT)] for x in ['--'+n,str(v)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'curate_ring_external.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy"]','--timeout-seconds','1200','--args-json',json.dumps(arguments)],check=True,timeout=1250)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
ast.parse(s);cells=[{'cell_type':'markdown','metadata':{},'source':['# Additional measured spectra by ring family\n',
    'Pinned MSnLib/TargetMol natural-product positive and negative MS2,CC BY4.0,original checksums. All data remain on Kaggle. Existing training identities can contribute acquisitions; held-out identities/scaffolds are excluded and outside-pilot identities await split review. No fitting or accuracy claim.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]
for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
folder=BASE/'kaggle'/slug;folder.mkdir(exist_ok=True)
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'}},'cells':cells},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook',
    'is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':True,'dataset_sources':['develuse/casmi26-ensemble-assets'],
    'competition_sources':[],'kernel_sources':['develuse/casmi26-ring-family-training-data']},indent=2));print(folder)
