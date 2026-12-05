from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];FOLDER=BASE/'kaggle/casmi26-top3-solution-inventory';FOLDER.mkdir(parents=True,exist_ok=True)
s="from pathlib import Path\nimport sys,subprocess,json,hashlib,shutil\nPROJECT=Path('/tmp/casmi26_top3_inventory');PROJECT.mkdir(exist_ok=True)\n"
for name,path in {'metakaggle_inventory.py':BASE/'metakaggle_inventory.py','isolated_catalog_runtime.py':ROOT/'experiments/campaign_20261117/isolated_catalog_runtime.py'}.items():
 text=path.read_text();ast.parse(text);s+=f"(PROJECT/{name!r}).write_text({text!r})\n"
s+='''ROOT=next(Path('/kaggle/input').rglob('Competitions.csv')).parent
OUT=Path('/kaggle/working/top3_inventory');OUT.mkdir(exist_ok=True)
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'metakaggle_inventory.py'),'--pinned',str(PROJECT/'empty'),
    '--timeout-seconds','3300','--args-json',json.dumps(['--root',str(ROOT),'--out',str(OUT)])],check=True,timeout=3400)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print((OUT/'inventory_report.json').read_text())
''';ast.parse(s)
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':[
{'cell_type':'markdown','metadata':{},'source':['# Top3 solution discovery: rolling three-year inventory\n',
'Stream official MetaKaggle metadata on Kaggle CPU with Polars, no pandas. No local dataset downloads.\n',
'Top3 authors\' public notebooks and matching writeups are research candidates. Metadata attribution does not prove a notebook is the final winning solution; content must be verified separately.\n']},
{'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]}
for c in nb['cells']:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
(FOLDER/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
(FOLDER/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-top3-solution-inventory','title':'CASMI26 top3 solution inventory','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':['kaggle/meta-kaggle'],'kernel_sources':[],'competition_sources':[]},indent=2))
print(FOLDER)
