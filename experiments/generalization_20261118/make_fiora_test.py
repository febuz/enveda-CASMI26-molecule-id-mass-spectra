from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];folder=BASE/'kaggle/casmi26-fiora-native-t4';folder.mkdir(parents=True,exist_ok=True)
s="from pathlib import Path\nimport ast,os,sys,subprocess,json,hashlib,shutil,zipfile,importlib.metadata\nPROJECT=Path('/tmp/casmi26_fiora_native');PROJECT.mkdir(exist_ok=True)\n"
for name,path in {'fiora_native.py':BASE/'fiora_native.py','test_fiora_forward.py':BASE/'test_fiora_forward.py','isolated_catalog_runtime.py':ROOT/'experiments/campaign_20261117/isolated_catalog_runtime.py'}.items():
    t=path.read_text();ast.parse(t);s+=f"(PROJECT/{name!r}).write_text({t!r})\n"
s+='''INPUT=Path('/kaggle/input');ARTIFACTS=next(INPUT.rglob('fiora_artifact_manifest.json')).parent
manifest=json.loads((ARTIFACTS/'fiora_artifact_manifest.json').read_text())
assert manifest['training_library']=='MSnLib v7'
for item in manifest['files']:
    assert hashlib.file_digest((ARTIFACTS/item['file']).open('rb'),'sha256').hexdigest()==item['sha256']
SOURCE=PROJECT/'source';SOURCE.mkdir(exist_ok=True)
with zipfile.ZipFile(ARTIFACTS/'fiora_source.zip') as z:
    for n in z.namelist():assert (SOURCE/n).resolve().is_relative_to(SOURCE.resolve())
    z.extractall(SOURCE)
# Remove visualization-only eager imports, preserving every function/class AST.
# No weights, feature encoders or numerical method bodies are changed.
patches=[]
for rel in ['fiora/MOL/Metabolite.py','fiora/MOL/mol_graph.py']:
    p=SOURCE/rel;original=p.read_text();tree=ast.parse(original);body=[]
    semantic_before=[ast.dump(n) for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))]
    for node in tree.body:
        if isinstance(node,ast.Import) and any(a.name=='matplotlib.pyplot' for a in node.names):
            assert len(node.names)==1
            name=node.names[0].asname or 'matplotlib';body.append(ast.Assign(targets=[ast.Name(id=name,ctx=ast.Store())],value=ast.Constant(None)))
        elif isinstance(node,ast.ImportFrom) and node.module=='IPython.display':
            for alias in node.names:body.append(ast.Assign(targets=[ast.Name(id=alias.asname or alias.name,ctx=ast.Store())],value=ast.Constant(None)))
        else:body.append(node)
    tree.body=body;ast.fix_missing_locations(tree)
    assert semantic_before==[ast.dump(n) for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))]
    patched=ast.unparse(tree);p.write_text(patched)
    patches.append({'file':rel,'original_sha256':hashlib.sha256(original.encode()).hexdigest(),'patched_sha256':hashlib.sha256(patched.encode()).hexdigest(),'all_function_class_asts_identical':True})
PINNED=PROJECT/'pinned';wheels=ARTIFACTS/'wheels'
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps','--find-links',str(wheels),'--target',str(PINNED),'torch-geometric==2.6.1','treelib==1.8.0','dill==0.4.0'],check=True)
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
TRAINING=next(INPUT.rglob('train_spectra.parquet'));OUT=Path('/kaggle/working/fiora_forward');OUT.mkdir(exist_ok=True)
(OUT/'visualization_import_patch.json').write_text(json.dumps(patches,indent=2))
arguments=[x for n,v in [('source',SOURCE),('artifacts',ARTIFACTS),('training',TRAINING),('out',OUT)] for x in ['--'+n,str(v)]]
packages=['fiora','torch_geometric','torch','torchgen','functorch','nvidia','triton','sympy','mpmath','networkx','jinja2','markupsafe','filelock','fsspec','yaml','einops','scipy','dill','treelib','six','requests','urllib3','certifi','charset_normalizer','idna','aiohttp','aiohappyeyeballs','aiosignal','frozenlist','multidict','yarl','propcache','attrs','attr','psutil','pyparsing','tqdm']
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'test_fiora_forward.py'),'--pinned',str(PINNED),'--extra-packages-json',json.dumps(packages),'--gpu','--timeout-seconds','480','--args-json',json.dumps(arguments)],
    check=True,timeout=510,env={**os.environ,'PYTHONPATH':str(SOURCE)+os.pathsep+str(PINNED)})
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
''';ast.parse(s)
cells=[{'cell_type':'markdown','metadata':{},'source':['# Pinned open FIORA MSnLib forward simulation on T4\n',
    'Strict state loading; compare native graph/array predictions against all10 publisher example spectra. Preserve inference ASTs; strip two visualization-only eager imports. No pandas CLI.\n',
    'Only after publisher parity: generate72 predicted spectra for24 training-only molecules at three native HCD CE values. No new evaluation labels. No identification-accuracy claim.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]
for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},'accelerator':'GPU'},'cells':cells},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-fiora-native-t4','title':'CASMI26 FIORA native T4','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
    'enable_gpu':True,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-fiora-open-artifact-prep','develuse/casmi26-augmentation-pilot-data'],'competition_sources':[]},indent=2));print(folder)
