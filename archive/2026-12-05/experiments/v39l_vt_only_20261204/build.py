"""Prospective VT-only configuration; embedded inference functions unchanged."""
from pathlib import Path
import json,ast,copy,hashlib
ROOT=Path(__file__).resolve().parents[2]
BASE=Path(__file__).resolve().parent
pm=json.loads((BASE/'parent/kernel-metadata.json').read_text())
nb=json.loads((BASE/'parent'/pm['code_file']).read_text())
# Version2: align raw FPNet targets while keeping canonical descriptors unchanged.
changed_modules={}
parent_cell=''.join(nb['cells'][1]['source'])
for filename in ['casmi_final.py','polars_catalogue_inference.py']:
 tree=ast.parse(parent_cell)
 original=next(n.args[0].value for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='write_text' and isinstance(n.func.value,ast.BinOp) and isinstance(n.func.value.right,ast.Constant) and n.func.value.right.value==filename)
 replacement=(BASE/'modules'/filename).read_text()
 assert parent_cell.count(repr(original))==1
 parent_cell=parent_cell.replace(repr(original),repr(replacement))
 changed_modules[filename]={'before':hashlib.sha256(original.encode()).hexdigest(),'after':hashlib.sha256(replacement.encode()).hexdigest()}
nb['cells'][1]['source']=parent_cell.splitlines(True)
for filename,hashes in changed_modules.items():
 text=''.join(nb['cells'][6]['source']);assert text.count(hashes['before'])==1
 nb['cells'][6]['source']=text.replace(hashes['before'],hashes['after']).splitlines(True)
meta=copy.deepcopy(pm);SLUG='casmi26-v39l-v33a-vt-only';LABEL='V39l-V33a-VT-RawFP'
DROP={'dmitriigluzdov/casmi26-fold-safe-fpnet','samartalwar/casmi-2026-spectral-library-massbankharmonized','taeyangg4/casmi26-extlib-gnps-full'}
meta.update(id='develuse/'+SLUG,title='CASMI26 V39l V33a VT Only',code_file='notebook.ipynb')
meta['dataset_sources']=[x for x in meta['dataset_sources'] if x not in DROP]
for k in ['id_no','docker_image','machine_shape']:meta.pop(k,None)
folder=BASE/'kaggle'/SLUG;folder.mkdir(parents=True,exist_ok=True)
# Remove only unused setup paths; all embedded Python modules stay byte-identical.
s=''.join(nb['cells'][4]['source']);s='\n'.join(line for line in s.splitlines() if not line.startswith(('EXTLIB_MB=','EXTLIB_GN=','FSFP_DIR=')))+'\n'
allowed=[x for x in meta['dataset_sources'] if not x.startswith('develuse/')]
s='\n'.join(('    APPROVED_EXT='+repr(allowed)) if line.lstrip().startswith('APPROVED_EXT=') else line for line in s.splitlines())+'\n'
s=s.replace("'candidate':'V39i-V33a-LowRisk-VT-FastV2'","'candidate':"+repr(LABEL)).replace('zero-trust own assets only','own assets plus owner-approved VT inputs')
s=s.replace("'bio5':'M1 taxonomy only'","'bio5':'M2/M3 from the own baseline; no new tuning'")
nb['cells'][4]['source']=s.splitlines(True)
# Filter immutable file locks to the five virtual-tier arrays; retain pinned wheel checks.
s=''.join(nb['cells'][3]['source']);tree=ast.parse(s);node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='APPROVED_LOCK' for t in n.targets));lock=ast.literal_eval(node.value)
lock={k:v for k,v in lock.items() if k.startswith(('ishankarnick/casmi26-vt0/','ishankarnick/casmi26-vtlp/','ishankarnick/casmi26-vtpid/'))};assert len(lock)==5
lines=s.splitlines(True);lines[node.lineno-1:node.end_lineno]=['APPROVED_LOCK='+repr(lock)+'\n'];nb['cells'][3]['source']=lines
# Runtime list is the actual attachment set, validated using the unchanged policy implementation.
s=''.join(nb['cells'][5]['source']);tree=ast.parse(s);reg=ast.literal_eval(tree.body[0].value)
policy=next(n.args[0].value for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='write_text' and n.args and isinstance(n.args[0],ast.Constant) and isinstance(n.args[0].value,str) and 'def validate_sources' in n.args[0].value)
refs=meta['dataset_sources']+meta['kernel_sources']+['competition:'+r for r in meta['competition_sources']]
s="source_registry="+repr(reg)+"\n(PROJECT/'source_policy.py').write_text("+repr(policy)+")\nimport importlib.util\nspec=importlib.util.spec_from_file_location('source_policy',PROJECT/'source_policy.py');sp=importlib.util.module_from_spec(spec);spec.loader.exec_module(sp)\nsource_policy_report=sp.validate_sources("+repr(refs)+",source_registry)\n(WORK/'source_policy_report.json').write_text(json.dumps(source_policy_report,indent=2));print(json.dumps(source_policy_report))\n"
nb['cells'][5]['source']=s.splitlines(True)
# Disable third-party FP and both external-library arms; keep original own FP models and VT.
s=''.join(nb['cells'][6]['source']);tree=ast.parse(s);node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='args' for t in n.targets));old=node.value.elts;new=[];i=0
removed={'--extlib-massbank','--extlib-gnps','--extlib-tau','--foldsafe-fpnet-dir','--foldsafe-fpnet-w','--foldsafe-fpnet-topk'}
while i<len(old):
 e=old[i]
 if isinstance(e,ast.Constant) and e.value in removed:i+=2;continue
 if isinstance(e,ast.Constant) and e.value=='--overlay-764460':i+=1;continue
 new.append(e);i+=1
node.value.elts=new;lines=s.splitlines(True);lines[node.lineno-1:node.end_lineno]=[ast.unparse(node)+'\n'];nb['cells'][6]['source']=lines
# Preserve commit/hidden recomputation and all-molecule mode; no known-example output assertion.
s=''.join(nb['cells'][2]['source']);s=s.replace("'candidate':'V39k-V33a-VT47M-FoldSafeRRF-Clean-FastV2'","'candidate':"+repr(LABEL));s=s.replace('Gemini V24 Mega-Stack on e0407ac2 (T2_x+A3) + FP4 (prod+v5 MLP/TF, #478 lo90>0, V23c #417 mechanism); PCP300 frozen','Codex VT-only configuration of unchanged verified inference; own FPNet-v7 and BIO5; raw FPNet target alignment; no public FPNet/extlib/formula overlay')
nb['cells'][2]['source']=s.splitlines(True)
nb['cells'][0]['source']=['# V39l: VT-only prospective diagnostic\n\nCodex configuration of the verified Fast-V2 V33a-based pipeline. Own FP models remain; their Morgan4096 candidate bits now use original output_smiles, aligned to the raw training targets. Canonical descriptors and fragment features stay unchanged; sparse parallel returns and ephemeral dense C are retained. third-party FPNet, external spectral overlays and formula overlay are disabled and their datasets removed. The only active added component is the approved VT0/VTLP bundle (VTPID is a provenance sidecar), with immutable file locks and official RDKit wheel. No P12 weights, no example-based tuning, no asserted score gain or global V33a byte-equivalence. Hidden inference recomputes from its actual inputs.\n']
for c in nb['cells']:
 if c['cell_type']=='code':ast.parse(''.join(c['source']));c['outputs']=[];c['execution_count']=None
assert len(changed_modules)==2
args_literals=[e.value for e in new if isinstance(e,ast.Constant) and isinstance(e.value,str)];assert not (removed&set(args_literals)) and '--overlay-764460' not in args_literals and '--vt0-dir' in args_literals and '--fpnet' in args_literals
assert all(x not in meta['dataset_sources'] for x in DROP)
(folder/'notebook.ipynb').write_text(json.dumps(nb));(folder/'kernel-metadata.json').write_text(json.dumps(meta,indent=2))
regbytes=(json.dumps(reg,indent=1)+'\n').encode();(folder/'source_registry.json').write_bytes(regbytes)
sha=hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest()
manifest={'candidate':LABEL,'builder':'codex','kernel_slug':SLUG,'kernel_version':2,'generated_notebook_sha256':sha,'registry_sha256':hashlib.sha256(regbytes).hexdigest(),'registry_path':str((folder/'source_registry.json').relative_to(ROOT)),'parent_kernel':'develuse/casmi26-v39k-v33a-vt47m-foldsafe-rrf-clean/2','parent_notebook_sha256':'35f897f1d757e89bf4045c15760967e7e2b8cfe2de4c1fa7faf83ce80b9b7038','embedded_inference_functions_unchanged':False,'changed_functions':['casmi_final.full','polars_catalogue_inference.candidate_fp_desc_chunk'],'changed_modules':changed_modules,'active_added_component':'VT0/VTLP virtual candidates; VTPID hash/provenance only','removed_components':sorted(DROP),'external_file_locks':lock,'preregistered_public_window':[.35,.43],'window_kind':'broad uncalibrated diagnostic, not improvement proof','prohibited_interpretations':['No isolated explanation of prior J/K score deltas','No example-output official LB bound','No global parity claim with original V33a implementation','No failed P12 gate waived']}
(folder/'build_manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps({'kernel':meta['id'],'sha256':sha,'locks':len(lock),'external_inputs':allowed,'removed_flags':sorted(removed)}))
