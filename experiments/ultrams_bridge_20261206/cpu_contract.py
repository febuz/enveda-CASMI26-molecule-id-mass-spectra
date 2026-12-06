"""Real released UltraMS encoder, synthetic spectra only. No retrieval quality claim."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time
import numpy as np
import torch
from bridge import candidate_embedding_features,FEATURES,CHECKPOINT_SHA256,MODEL_REVISION


def run_cpu_contract():
    ap=argparse.ArgumentParser();ap.add_argument('--checkpoint',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    assert str(a.checkpoint).startswith('/media/'),'Existing remote asset only'
    torch.set_num_threads(2);torch.set_num_interop_threads(2)
    with a.checkpoint.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
    assert actual==CHECKPOINT_SHA256,actual
    # Verify that the published payload is readable with restricted tensor loading.
    payload=torch.load(a.checkpoint,map_location='cpu',weights_only=True)
    assert isinstance(payload,dict);del payload
    from ultrams import UltraMS
    start=time.monotonic();model=UltraMS.from_checkpoint(a.checkpoint,device='cpu').eval()
    assert next(model.parameters()).device.type=='cpu'
    assert model.embedding_dim==1024
    samples=[{'mz':[31.,45.,67.,89.,121.,151.],'intensity':[1.,3.,5.,8.,3.,1.],'precursor_mz':201.},
             {'mz':[17.,33.,72.,101.,139.,181.],'intensity':[3.,1.,8.,2.,4.,1.],'precursor_mz':201.}]
    emb=model.encode_batch(samples,batch_size=2)
    single=np.vstack([model.encode(**s).embedding for s in samples])
    swapped=model.encode_batch(samples[::-1],batch_size=2)[::-1]
    assert emb.shape==(2,1024) and np.isfinite(emb).all()
    difference=float(np.max(np.abs(emb-single)));permutation=float(np.max(np.abs(emb-swapped)))
    assert difference<5e-5 and permutation<5e-5,(difference,permutation)
    params={'query_sha':actual,'ice_sha':actual,'gl_sha':actual}
    ice=emb.copy();gl=emb.copy();gl[1]=0
    features=candidate_embedding_features(emb[0],['synthetic_A','synthetic_B'],ice,gl,**params)
    assert abs(features[0,0]-1)<1e-6 and abs(features[0,1]-1)<1e-6
    assert features[1,6]==0 and np.isnan(features[1,1]) and np.isnan(features[1,3]) and np.isnan(features[1,4])
    assert features[1,5]==1 and abs(features[1,2]-features[1,0])<1e-12
    assert np.array_equal(emb,ice)
    unavailable=candidate_embedding_features(np.zeros(1024),['a','b'],ice,gl,**params)
    assert np.isnan(unavailable[:,:5]).all() and (unavailable[:,5:]==0).all()
    rejected=False
    try:candidate_embedding_features(emb[0],['a','b'],ice,gl,query_sha=actual,ice_sha='different',gl_sha=actual)
    except ValueError:rejected=True
    assert rejected
    assert 'pandas' not in sys.modules
    report={'status':'functional_cpu_contract_passed','synthetic_only':True,'real_released_checkpoint':True,
        'quality_or_official_score_proven':False,'official_gain_measured':False,'gpu_used':False,'model_fit':False,
        'checkpoint_sha256':actual,'model_repo':'dsadd4/UltraMS-Unsupervised','model_revision':MODEL_REVISION,
        'ultrams_version':importlib.metadata.version('ultrams'),'torch_version':torch.__version__,
        'dependency_versions':{name:importlib.metadata.version(name) for name in ('transformers','huggingface-hub','tokenizers','numpy')},
        'embedding_shape':list(emb.shape),'single_batch_max_difference':difference,'permutation_max_difference':permutation,
        'feature_names':list(FEATURES),'feature_shape':list(features.shape),'pandas_imported':'pandas' in sys.modules,
        'seconds_model_load_and_contracts':time.monotonic()-start,
        'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(__file__).with_name('bridge.py'))},
        'provider_source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(sys.modules['ultrams'].__file__).parent.glob('*.py')},
        'limitations':['Synthetic peak arrays are not ICEBERG/GLACIER predictions','No competition spectrum or candidate scored','Embedding agreement is not calibrated identification confidence','No training-corpus overlap clearance or production integration']}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':run_cpu_contract()
