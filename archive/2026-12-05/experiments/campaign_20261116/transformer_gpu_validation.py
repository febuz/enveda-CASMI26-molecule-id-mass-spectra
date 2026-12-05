"""Remote CPU/GPU and metamorphic checks; no identification accuracy is inferred."""
from pathlib import Path
import argparse,gc,json,sys,time
import numpy as np
import torch
from spectrum_transformer import SpectrumFingerprintTransformer
def encode(model,x,e,batch):
    result=[];device=next(model.parameters()).device;model.eval()
    with torch.inference_mode():
        for i in range(0,len(x),batch):
            result.append(model(torch.from_numpy(x[i:i+batch]).to(device),torch.from_numpy(e[i:i+batch]).to(device)).sigmoid().cpu().numpy())
    return np.concatenate(result)
def main():
    p=argparse.ArgumentParser();p.add_argument('--reference',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    p.add_argument('--checkpoint',type=Path);p.add_argument('--variant',choices=['raw','dreams','hybrid']);a=p.parse_args();a.out.mkdir(exist_ok=True)
    assert Path('/content').exists() or Path('/kaggle/working').exists(),'Remote only'
    assert torch.cuda.is_available(),'No assigned GPU';torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    started=time.monotonic();rows=[]
    with np.load(a.reference/'input_spectra.npz',allow_pickle=False) as f:x=f['spectra'][:16]
    e=np.load(a.reference/'cpu_embeddings.npy',allow_pickle=False)[:16]
    expected_parameters={'raw':1387136,'dreams':1577472,'hybrid':1913472}
    for variant in [a.variant] if a.variant else ['dreams','raw','hybrid']:
        torch.manual_seed(20261116);model=SpectrumFingerprintTransformer(variant)
        if a.checkpoint:model.load_state_dict(torch.load(a.checkpoint,weights_only=True,map_location='cpu'))
        parameters=sum(v.numel() for v in model.parameters());assert parameters==expected_parameters[variant]
        expected=encode(model,x,e,4);model.cuda();observed=encode(model,x,e,8)
        permutation=np.r_[0,np.random.default_rng(20261116).permutation(np.arange(1,x.shape[1]))]
        reordered=encode(model,x[:,permutation],e,4)
        padding=encode(model,np.pad(x,((0,0),(0,7),(0,0))),e,4)
        errors={'cpu_gpu':float(abs(expected-observed).max()),'fragment_permutation':float(abs(observed-reordered).max()),
            'padding':float(abs(observed-padding).max())}
        assert max(errors.values())<2e-4,errors
        gradient_check=None
        if not a.checkpoint:
            model.train();model.zero_grad(set_to_none=True)
            # Synthetic target bits test gradients only, not chemical prediction.
            synthetic=torch.zeros((len(x),2048),device='cuda');synthetic[:,::53]=1
            output=model(torch.from_numpy(x).cuda(),torch.from_numpy(e).cuda())
            loss=torch.nn.functional.binary_cross_entropy_with_logits(output,synthetic);loss.backward()
            gradient_check=all(torch.isfinite(v.grad).all().item() for v in model.parameters() if v.grad is not None)
            assert gradient_check
            with torch.no_grad():
                for parameter in model.parameters():
                    if parameter.grad is not None:parameter.add_(parameter.grad,alpha=-1e-4)
            del parameter,synthetic,output,loss
        rows.append({'variant':variant,'trainable_parameters':parameters,'max_abs_errors':errors,'finite_gradient_check_synthetic_labels':gradient_check})
        del model;gc.collect();torch.cuda.empty_cache()
    report={'status':'passed_numerical_only','gpu_used':True,'gpu_name':torch.cuda.get_device_name(0),
        'checkpoint_used':bool(a.checkpoint),'training_for_identification_performed':False,'identification_accuracy_measured':False,
        'cases':rows,'pandas_imported':'pandas' in sys.modules,'cuda_allocated_at_exit':int(torch.cuda.memory_allocated()),
        'seconds':time.monotonic()-started}
    assert not report['pandas_imported'];(a.out/'transformer_gpu_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
