"""Strict publisher checkpoint inference on actual mounted queries, T4 only."""
from pathlib import Path
import argparse,gc,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import torch
from mist.models.scaled_mist import ScaledMIST
from score_mist_candidate_panels import features_batch,score_role


def main():
    p=argparse.ArgumentParser()
    for name in ['inputs','checkpoint','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--device',choices=['cpu','cuda'],default='cuda')
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    if a.device=='cuda':assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0)
    torch.set_num_threads(2);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    checkpoint=torch.load(a.checkpoint,map_location='cpu',weights_only=False)
    model=ScaledMIST(**checkpoint['config']['model']);model.load_state_dict(checkpoint['ema_model'],strict=True);model.eval()
    fixture=np.load(a.inputs/'features.npz',allow_pickle=False);n=min(8,len(fixture['form_vec']))
    with torch.inference_mode():cpu,_=model(features_batch(fixture,0,n,'cpu'))
    error=None
    if a.device=='cuda':
        model=model.cuda()
        with torch.inference_mode():gpu,_=model(features_batch(fixture,0,n,'cuda:0'))
        error=float(torch.max(torch.abs(cpu-gpu.cpu())));assert error<1e-4
        del gpu;torch.cuda.reset_peak_memory_stats()
    del cpu,fixture
    result=score_role('competition',a.inputs,model,a.out/'competition',device='cuda:0' if a.device=='cuda' else 'cpu')
    report={'status':'passed','device':a.device,'gpu':torch.cuda.get_device_name(0) if a.device=='cuda' else None,'max_cpu_gpu_probability_error':error,
        'torch_peak_allocated_bytes':torch.cuda.max_memory_allocated() if a.device=='cuda' else None,'seconds':time.monotonic()-started,
        'pandas_imported':'pandas' in sys.modules,'query_labels_read':False,**result}
    del model,checkpoint;gc.collect()
    if a.device=='cuda':torch.cuda.empty_cache();report['allocated_after_cleanup']=torch.cuda.memory_allocated()
    assert not report['pandas_imported'];(a.out/'competition_model_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)


if __name__=='__main__':main()
