"""One-batch full-architecture GPU proof, separate from the full Kaggle campaign."""
from pathlib import Path
import argparse, json, importlib.util, hashlib, time
import numpy as np
import torch
import torch.nn.functional as F
from recovered_prepare.common import own_sha
from runtime_contract import engine2_load_prepared, engine2_sample_rows, engine2_row_batch, engine2_fp_rows
from vendor.fpmodel import FPNet

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--step',choices=['data','forward','backward'],required=True)
parser.add_argument('--prepared',type=Path,required=True)
parser.add_argument('--work',type=Path,required=True)
args=parser.parse_args();args.work.mkdir(parents=True,exist_ok=True)
assert importlib.util.find_spec('pandas') is None
cfg=json.loads((Path(__file__).parent/'recovered_prepare/config.json').read_text())
started=time.monotonic()
if args.step=='data':
    data=engine2_load_prepared(args.prepared,verify=True)
    rows=engine2_sample_rows(data,'train',cfg['batch_size'],np.random.default_rng(202))
    ids=data['meta']['iid'][rows]
    assert np.all(data['structure_roles'][ids]==0)
    inputs=engine2_row_batch(data,rows,'cpu',merge_probability=0.,rng=np.random.default_rng(202))
    targets=engine2_fp_rows(data,ids)
    np.savez(args.work/'proof_batch.npz',**{f'input{i}':t.numpy() for i,t in enumerate(inputs)},target=targets)
    np.save(args.work/'bit_prior.npy',data['bit_prior'],allow_pickle=False)
    result={'step':'data','status':'passed','kind':'actual own training-role batch; not holdout validation',
            'rows':len(rows),'identities_in_preparation':len(data['structure_roles']),'selected_bits':data['n_bits'],
            'training_roles_only':True,'raw_train_sha256':data['receipt']['raw_train_sha256'],
            'fp_bits_sha256':own_sha(args.prepared/'fp_bits.npy'),'batch_sha256':own_sha(args.work/'proof_batch.npz')}
else:
    if not torch.cuda.is_available():raise RuntimeError('Actual GPU required; CPU substitution is not allowed')
    torch.manual_seed(202);torch.cuda.manual_seed_all(202)
    manifest=json.loads((args.work/'data.json').read_text())
    assert own_sha(args.work/'proof_batch.npz')==manifest['batch_sha256']
    with np.load(args.work/'proof_batch.npz',allow_pickle=False) as archive:
        inputs=tuple(torch.as_tensor(archive[f'input{i}'],device='cuda') for i in range(8))
        target=torch.as_tensor(archive['target'],device='cuda')
    model=FPNet(manifest['selected_bits'],d=cfg['width'],layers=cfg['layers'],heads=cfg['heads']).cuda()
    with torch.no_grad():
        model.head[-1].bias.copy_(torch.logit(torch.as_tensor(np.load(args.work/'bit_prior.npy'),device='cuda')))
    model.train();torch.cuda.reset_peak_memory_stats()
    if args.step=='forward':
        torch.save({k:v.detach().cpu() for k,v in model.state_dict().items()},args.work/'proof_initial.pt')
        with torch.no_grad(),torch.autocast(device_type='cuda',dtype=torch.float16):
            logits=model(*inputs);loss=F.binary_cross_entropy_with_logits(logits,target)
        assert logits.shape==target.shape and torch.isfinite(logits).all() and torch.isfinite(loss)
        result={'step':'forward','status':'passed','architecture':{'width':cfg['width'],'layers':cfg['layers'],
                'heads':cfg['heads'],'bits':manifest['selected_bits']},'batch_shape':list(target.shape),
                'initial_loss':float(loss),'kind':'random initial full model; not a trained quality result'}
    else:
        model.load_state_dict(torch.load(args.work/'proof_initial.pt',map_location='cpu',weights_only=True))
        optimizer=torch.optim.AdamW(model.parameters(),lr=cfg['learning_rate']/cfg['warmup_steps'],weight_decay=.01)
        scaler=torch.amp.GradScaler('cuda');before=model.head[-1].weight.detach().clone()
        optimizer.zero_grad(set_to_none=True)
        with torch.autocast(device_type='cuda',dtype=torch.float16):
            logits=model(*inputs);loss=F.binary_cross_entropy_with_logits(logits,target)
        assert torch.isfinite(loss)
        scaler.scale(loss).backward();scaler.unscale_(optimizer)
        norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        assert torch.isfinite(norm)
        scaler.step(optimizer);scaler.update()
        assert not torch.equal(before,model.head[-1].weight.detach())
        result={'step':'backward','status':'passed','optimizer_steps':1,'finite_gradient_norm':float(norm),
                'parameters_changed':True,'training_loss':float(loss.detach()),
                'production_checkpoint_written':False,'full_Kaggle_campaign_replayed':False,
                'kind':'one training-role software/compatibility update; no holdout or ranking result'}
    result.update(gpu=torch.cuda.get_device_name(),device_count=torch.cuda.device_count(),
                  torch=str(torch.__version__),cuda=torch.version.cuda,
                  peak_allocated_gib=round(torch.cuda.max_memory_allocated()/1024**3,3))
result.update(seconds=round(time.monotonic()-started,3),pandas_imported='pandas' in __import__('sys').modules,
              source_hashes={p.name:own_sha(p) for p in [Path(__file__),Path(__file__).parent/'runtime_contract.py',
                            Path(__file__).parent/'vendor/fpmodel.py']})
(args.work/(args.step+'.json')).write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2),flush=True)
