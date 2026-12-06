"""Bind the unchanged, independently tested ranker to exact completed own models."""
import ast,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'experiments/own_engine2_recovery_20261205/kaggle/casmi26-engine2-ranker-20261205'
nb=json.loads((P/'notebook.ipynb').read_text());cell=''.join(nb['cells'][1]['source'])
expected_models={'single.pt':'b584d4a55de58b33b0a24335b0d57ad1a2bdd15204a0844cf1fae68f7a64b266',
 'merged.pt':'3861cc0c8a9f01bc44b950bef787b3d37e569bb11262213293fadacd21471ffc',
 'bit_prior.npy':'6fc1d0c8754b0241c5850e9d3e2cc96fd52016234c1043506e7a38173d2736af'}
receipt='e9238d5b78b4b64ebc6db9fdb3dda63e28363512887612634b3daf770b72702c'
files=ast.literal_eval(ast.parse(cell).body[0].value)
sources={n:hashlib.sha256(v.encode()).hexdigest() for n,v in files.items()}
assert sources['ranker.py']=='ca84b58485913fd0506d985a7b9d1d1dc55741b9757e35768c1009f411b9de08'
anchor="subprocess.run([python,str(src/'ranker.py')"
assert cell.count(anchor)==1
preflight="""# Exact completed own-model/preparation binding before any ranker data or holdout evaluation.
_expected_models=EXPECTED_MODELS
for _name,_sha in _expected_models.items():
 with (models[0].parent/_name).open('rb') as _stream:assert hashlib.file_digest(_stream,'sha256').hexdigest()==_sha,_name
with prepared[0].open('rb') as _stream:assert hashlib.file_digest(_stream,'sha256').hexdigest()=='RECEIPT_SHA'
_expected_source=EXPECTED_SOURCE
for _name,_sha in _expected_source.items():assert hashlib.sha256((src/_name).read_bytes()).hexdigest()==_sha,_name
import os
os.environ.update(OMP_NUM_THREADS='4',MKL_NUM_THREADS='4',OPENBLAS_NUM_THREADS='4',CUDA_VISIBLE_DEVICES='')
subprocess.run([python,'-c',"import importlib.util,torch;assert importlib.util.find_spec('pandas') is None;assert not torch.cuda.is_available();print('RANKER_CPU_ENV_VERIFIED',torch.__version__,flush=True)"],check=True)
pathlib.Path('/kaggle/working/engine2_exact_inputs_verified.json').write_text(json.dumps({'models':_expected_models,'preparation_receipt':'RECEIPT_SHA','source_hashes':_expected_source,'review':'Codex independent review of Claude ranker; remote tests exact-source match; research CPU only'},indent=2))
""".replace('EXPECTED_MODELS',repr(expected_models)).replace('EXPECTED_SOURCE',repr(sources)).replace('RECEIPT_SHA',receipt)
cell=cell.replace(anchor,preflight+anchor)
assert "'packaging']:" in cell
cell=cell.replace("'packaging']:","'packaging','optree']:")
compile(cell,'ranker_notebook','exec');nb['cells'][1]['source']=cell
# The actual ranker, feature functions and config embedded in FILES remain byte-identical.
check=ast.literal_eval(ast.parse(cell).body[0].value);assert check==files
(P/'notebook.ipynb').write_text(json.dumps(nb,indent=1)+'\n')
manifest={'kernel':'develuse/casmi26-engine2-ranker-20261205','notebook_sha256':hashlib.sha256((P/'notebook.ipynb').read_bytes()).hexdigest(),
 'ranker_sha256':sources['ranker.py'],'expected_models':expected_models,'expected_preparation_receipt_sha256':receipt,
 'independent_source_review':'Codex reviewed Claude ranker and matched authenticated completed test notebook sources',
 'training_kernel':'develuse/casmi26-full-own-fp-training-20261205/2','gpu':False,'official_submission':False,
 'holdout_policy':'One evaluation after ranker freeze; no automatic retry after uncertain holdout access','changed_algorithm':False,
 'environment_delta':'Exact input/source preflight, CPU/pandas check, optree dependency link only'}
(Path(__file__).parent/'launch_binding.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))
