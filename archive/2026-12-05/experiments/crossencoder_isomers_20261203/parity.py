"""Kaggle GPU replay of the exact Colab checkpoints; no training or selection."""
import argparse
import hashlib
import json
import os
from pathlib import Path
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
import numpy as np
import torch
from train import xce_evaluate_model,xce_paired_interval

parser=argparse.ArgumentParser()
for name in ('data','models','out'): parser.add_argument('--'+name,type=Path,required=True)
args=parser.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
assert torch.cuda.is_available(),'GPU parity must actually run on CUDA'
assert __import__('importlib.util').util.find_spec('pandas') is None
torch.set_num_threads(2); torch.use_deterministic_algorithms(True)
torch.backends.cuda.matmul.allow_tf32=False; torch.backends.cudnn.allow_tf32=False
reference=json.loads((args.models/'result.json').read_text())
config=json.loads((args.models/'config.json').read_text())
for name,sha in reference['source_sha256'].items():
    assert hashlib.sha256((args.models/name).read_bytes()).hexdigest()==sha,name
audit=json.loads((args.data/'preparation_audit.json').read_text())
assert hashlib.sha256((args.data/'preparation_audit.json').read_bytes()).hexdigest()==reference['prepared_manifest_sha256']
for name,sha in audit['files_sha256'].items():
    assert hashlib.sha256((args.data/name).read_bytes()).hexdigest()==sha,name
arrays=dict(np.load(args.data/'arrays.npz',allow_pickle=False))
groups=json.loads((args.data/'eval_groups.json').read_text())
reports={}; max_metric_difference=0.; all_orders=True
for arm in config['arms']:
    training=next(r for r in reference['training'] if r['arm']==arm)
    for snapshot in ('fixed_updates','budget'):
        name=arm+'_'+snapshot; checkpoint=args.models/(name+'.pt')
        assert hashlib.sha256(checkpoint.read_bytes()).hexdigest()==training['snapshots'][snapshot]['sha256']
        records,info=xce_evaluate_model(arm,checkpoint,arrays,groups,config,'cuda')
        exact_order=info['full_ranked_lists_sha256']==reference['evaluation'][name]['full_ranked_lists_sha256']
        all_orders &= exact_order
        values={}
        for cls in ('class2','class3'):
            stat=xce_paired_interval(records,{r['gid']:r['base'] for r in records},cls,10000,config['seed'])
            other=reference['results'][name][cls]['base']
            difference=max(abs(stat[k]-other[k]) for k in ('mrr25','delta'))
            max_metric_difference=max(max_metric_difference,difference)
            values[cls]={'mrr25':stat['mrr25'],'delta':stat['delta'],'max_abs_difference':difference}
        reports[name]={'exact_all_candidate_order':exact_order,'metrics':values,'seconds':info['seconds']}
result={'issue':47,'status':'PASS' if all_orders and max_metric_difference<1e-8 else 'FAIL',
        'gpu':torch.cuda.get_device_name(0),'torch_version':torch.__version__,
        'exact_checkpoint_and_input_hashes':True,'all_ranked_lists_equal':all_orders,
        'max_metric_difference':max_metric_difference,'models':reports,
        'colab_quality_decision':reference['status'],'independent_quality_confirmation':False,
        'official_submission':False}
(args.out/'gpu_parity.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result),flush=True)
