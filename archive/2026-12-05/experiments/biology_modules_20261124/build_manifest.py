from pathlib import Path
import json,hashlib
BASE=Path(__file__).resolve().parent
names={'M1':'Taxonomic Intelligence','M2':'Enzyme and Orthology Intelligence','M3':'AlphaFold Structural Intelligence','M4':'Metabolic Network Intelligence','M5':'Cross Scale Molecular Intelligence'}
modules=[{'id':k,'name':v,'runtime_module_dependencies':[],'worker_artifact':None,'quality_validated':False} for k,v in names.items()]
import itertools
def all_masks(): return [''.join(x) for x in itertools.product('01',repeat=5)]
arms=[]
for mask in all_masks():
 active=[k for k,b in zip(names,mask) if b=='1']
 stage='baseline' if not active else 'initial_single_or_full' if len(active) in (1,5) else 'factorial_combinations'
 arms.append({'experiment_id':'BIO5-'+mask,'mask':mask,'active':active,'stage':stage,'candidate_pool':'fixed_v17','status':'planned_not_quality_scored'})
manifest={'campaign':'V18-BIO5 research protocol; not an official submission version','baseline_production':{'kernel':'develuse/casmi26-v17-h2b-h1b-llr-nplike','version':1,'commit_output_sha256':'494d12a5789fea135fe158156a6c35d3c3f556666806381916448e67855aca4a','immutable':True},'validation_baseline':'V17-FS separately frozen; v5-MLP-only must be named V17-FS-MLP','module_order':list(names),'modules':modules,'frozen_weights':None,'arms':arms,'confirm_opened':False,'official_submission_requested':False,'source_sha256':hashlib.sha256((BASE/'rerank.py').read_bytes()).hexdigest(),'deduplication':'shared original evidence family averaged across active modules; not independent evidence count','weights_selection':'TRAIN OOF only, fixed across all32 arms'}
(BASE/'experiment_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('32 arms; all biological workers remain explicitly unvalidated')
