from pathlib import Path
import ast,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];PREVIOUS=ROOT/'experiments/campaign_20261117'
folder=BASE/'kaggle/casmi26-entropy-fidelity-comparison';folder.mkdir(parents=True,exist_ok=True)
source="from pathlib import Path\nimport os,sys,subprocess,json,hashlib,importlib.metadata,shutil\nPROJECT=Path('/tmp/casmi26_entropy_probe');PROJECT.mkdir(exist_ok=True)\n"
files={'entropy_fidelity_probe.py':BASE/'entropy_fidelity_probe.py','json_stream.py':BASE/'json_stream.py',
    'isolated_catalog_runtime.py':PREVIOUS/'isolated_catalog_runtime.py'}
for name,path in files.items():
    text=path.read_text();ast.parse(text);source+=f"(PROJECT/{name!r}).write_text({text!r})\n"
original=ROOT/'experiments/campaign_20261116/public_library_probe.py'
tree=ast.parse(original.read_text())
tree.body=[node for node in tree.body if not (
    isinstance(node,ast.Import) and any(alias.name=='ijson' for alias in node.names)
    or isinstance(node,ast.FunctionDef) and node.name=='main'
    or isinstance(node,ast.If))]
reference=ast.unparse(tree)
source+=f"(PROJECT/'public_library_probe.py').write_text({reference!r})\n"
source+='''PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
SOURCE=next(Path('/kaggle/input').rglob('MassBank_2026_11.msp')).parent
OUT=Path('/kaggle/working/entropy_probe');OUT.mkdir(exist_ok=True)
arguments=['--source',str(SOURCE),'--out',str(OUT)]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'entropy_fidelity_probe.py'),'--pinned',str(PINNED),
    '--timeout-seconds','1400','--args-json',json.dumps(arguments)],check=True,timeout=1450)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print((OUT/'entropy_probe_report.json').read_text())
'''
ast.parse(source)
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':[
    {'cell_type':'markdown','metadata':{},'source':['# Spectral entropy and amplitude fidelity\n',
        'Same128 previously observed public-library identities, original accession/exact-peak exclusion, fixed preprocessing and three noise conditions. No fitting, hidden test or fresh confirmation.\n',
        'Test whether entropy improves our known-library matching. Verify that squaring nonnegative amplitude overlap merely preserves its single-spectrum rank. No quantum hardware/advantage claim.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]}
(folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-entropy-fidelity-comparison','title':'CASMI26 entropy fidelity comparison',
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,
    'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-independent-spectra-source'],'competition_sources':[]},indent=2))
print(folder)
