"""Meaningful remote contracts for the new attention and ranking architecture."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import torch
from model import CrossIsomerRanker
from features import xce_graph,xce_identity,xce_peak_record
from train import xce_collate_queries


def xce_run_fixtures(out):
    out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(2); torch.manual_seed(20261203)
    graphs=[xce_graph(s) for s in ('CCOC(=O)C','CCCC(=O)O','CC(C)C(=O)O')]
    row={'adduct':'[M+H]+','precursor_mz':103.0754,'instrument_type':'fixture',
         'collision_energy_ev':20.,'ms2_mzs':[43.0184,57.0335,75.0441,85.065],
         'ms2_normalized_intensities':[1.,.4,.2,.1]}
    p,m,valid=xce_peak_record(row); assert valid
    arrays={'atoms':np.stack([v[0] for v in graphs]),'distance':np.stack([v[1] for v in graphs]),
            'bonds':np.stack([v[2] for v in graphs]),'peaks':np.stack([p,p]),'metadata':np.stack([m,m])}
    checks={}; samples={}
    for kind in ('dual','cross'):
        torch.manual_seed(20261203)
        model=CrossIsomerRanker(kind).eval()
        inputs,_=xce_collate_queries(arrays,[0],[[0,1,2]],'cpu')
        with torch.no_grad(): baseline=model(*inputs)
        assert baseline.shape==(1,3) and torch.isfinite(baseline).all()
        perm=list(inputs); order=torch.arange(inputs[0].shape[1]-1,-1,-1)
        perm[0]=inputs[0][:,order]; perm[1]=inputs[1][:,order]
        with torch.no_grad(): peak_permutation=model(*perm)
        assert torch.allclose(baseline,peak_permutation,atol=2e-5,rtol=2e-5)
        perm=list(inputs); n=inputs[3].shape[2]; order=torch.arange(n-1,-1,-1)
        perm[3]=inputs[3][:,:,order]; perm[4]=inputs[4][:,:,order]
        perm[5]=inputs[5][:,:,order][:,:,:,order]; perm[6]=inputs[6][:,:,order][:,:,:,order]
        with torch.no_grad(): atom_permutation=model(*perm)
        assert torch.allclose(baseline,atom_permutation,atol=2e-5,rtol=2e-5)
        padded=list(inputs)
        padded[0]=torch.cat([inputs[0],torch.ones((1,2,2),dtype=inputs[0].dtype)*999],1)
        padded[1]=torch.cat([inputs[1],torch.zeros((1,2),dtype=torch.bool)],1)
        with torch.no_grad(): padded_score=model(*padded)
        assert torch.allclose(baseline,padded_score,atol=2e-5,rtol=2e-5)
        batch,_=xce_collate_queries(arrays,[0,1],[[0,1,2],[0,1,2]],'cpu')
        with torch.no_grad(): batched=model(*batch)
        assert torch.allclose(baseline,batched[:1],atol=2e-5,rtol=2e-5)
        changed=list(inputs); changed[0]=inputs[0].clone(); changed[0][...,0]+=.17
        with torch.no_grad(): altered=model(*changed)
        assert not torch.allclose(baseline,altered,atol=1e-6,rtol=1e-6),'Model ignores measured masses'
        model.train(); optimizer=torch.optim.AdamW(model.parameters(),lr=3e-4)
        before=model(*inputs).detach().clone()
        loss=torch.nn.functional.cross_entropy(model(*inputs),torch.zeros(1,dtype=torch.long))
        loss.backward()
        grads=[v.grad for v in model.parameters() if v.grad is not None]
        assert grads and all(torch.isfinite(v).all() for v in grads)
        optimizer.step(); after=model(*inputs).detach()
        assert not torch.allclose(before,after,atol=1e-7,rtol=1e-7)
        model.eval(); samples[kind]=model(*inputs).detach().tolist()
        torch.save(model.state_dict(),out/(kind+'_fixture.pt'))
        checks[kind]={'peak_permutation_max_abs':float((baseline-peak_permutation).abs().max()),
                      'atom_permutation_max_abs':float((baseline-atom_permutation).abs().max()),
                      'masked_padding_max_abs':float((baseline-padded_score).abs().max()),
                      'batch_max_abs':float((baseline-batched[:1]).abs().max()),
                      'mass_sensitivity':True,'finite_gradients_and_update':True}
        if torch.cuda.is_available():
            with torch.no_grad(): gpu=model.cuda()(*[x.cuda() for x in inputs]).cpu()
            err=float((gpu-torch.tensor(samples[kind])).abs().max())
            assert err<1e-4
            checks[kind]['cpu_gpu_max_abs']=err
    assert xce_identity('C[C@H](O)C(=O)O')==xce_identity('C[C@@H](O)C(=O)O')
    assert xce_identity('CC(=O)C')==xce_identity('C=C(O)C')
    assert xce_graph('[Fe]') is None
    _,_,empty=xce_peak_record({**row,'ms2_mzs':[],'ms2_normalized_intensities':[]}); assert not empty
    assert __import__('importlib.util').util.find_spec('pandas') is None
    report={'status':'passed','checks':checks,'stereo_tautomer_identity':True,
            'unsupported_chemistry':True,'empty_spectrum':True,'pandas_available':False,
            'torch_version':torch.__version__,'cuda_tested':torch.cuda.is_available(),'samples':samples}
    (out/'fixtures.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--out',type=Path,required=True)
    xce_run_fixtures(parser.parse_args().out)
