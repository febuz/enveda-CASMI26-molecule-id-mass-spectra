from pathlib import Path
import ast,json,hashlib
B=Path(__file__).resolve().parent;ROOT=B.parents[1]
folder=B/'kaggle/casmi26-biology-module-contract';folder.mkdir(parents=True,exist_ok=True)
cells=[]
def add(kind,s):
 c={'cell_type':kind,'metadata':{},'source':s.splitlines(True),'id':hashlib.sha256(s.encode()).hexdigest()[:12]}
 if kind=='code':ast.parse(s);c.update(execution_count=None,outputs=[])
 cells.append(c)
add('markdown','# V18 BIO5 modular attribution contract\nThis is a synthetic functionality check for the32 module masks, baseline preservation and evidence lineage. No trained biological models, real identification accuracy, MRR gain or independent confirmation is claimed. No competition data or official submission. CPU-only; no GPU quota.\n')
add('code',"from pathlib import Path\nimport sys,json,subprocess\nP=Path('/tmp/biology_contract');P.mkdir(exist_ok=True)\n")
for name,path in [('rerank.py',B/'rerank.py'),('remote_fixture.py',B/'remote_fixture.py'),('isolated.py',ROOT/'experiments/campaign_20261117/isolated_catalog_runtime.py')]:
 text=path.read_text();ast.parse(text)
 add('markdown','## '+name+'\nThe ranker keeps the candidate pool fixed, accepts no answer columns, and groups shared biological relations before combining modules. The isolated worker excludes pandas.\n')
 add('code',f'(P/{name!r}).write_text({text!r})\n')
add('markdown','## Execute32 switches and negative controls\nEach module must work without the others, including M3/M5 without M2. New candidates, answer columns and conflicting lineage must be rejected. Shared evidence must not be counted twice.\n')
add('code',"subprocess.run([sys.executable,str(P/'isolated.py'),'--worker',str(P/'remote_fixture.py'),'--pinned',str(P/'unused'),'--args-json','[]','--timeout-seconds','180'],check=True,timeout=240)\nprint(Path('/kaggle/working/biology_contract_report.json').read_text())\n")
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'}},'cells':cells},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-biology-module-contract','title':'casmi26 biology module contract','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':[],'competition_sources':[],'kernel_sources':[]},indent=2)+'\n')
print(folder)
