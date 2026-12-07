"""One distinct Colab TPU pilot, with an owned phase-one warm start for finetuning."""
import argparse
import hashlib
import json
import os
import time
from pathlib import Path
import numpy as np
import jax
import jax.numpy as jnp


def pilot_forward(params, x):
    h=x
    for layer in params[:-1]:
        h=jax.nn.gelu(h.astype(jnp.bfloat16) @ layer['w'].astype(jnp.bfloat16)+layer['b'])
    last=params[-1]
    return (h.astype(jnp.bfloat16) @ last['w'].astype(jnp.bfloat16)+last['b']).astype(jnp.float32)


def pilot_loss(params, x, y):
    z=pilot_forward(params,x)
    bce=jnp.mean(jax.nn.softplus(z)-y*z)
    p=jax.nn.sigmoid(z)
    intersection=jnp.sum(p*y,axis=1)
    tan=jnp.mean(intersection/(jnp.sum(p+y,axis=1)-intersection+1e-6))
    return bce+0.1*(1-tan), (bce,tan)


@jax.jit
def pilot_step(params, first, second, n, x, y, lr):
    (loss,aux),grad=jax.value_and_grad(pilot_loss,has_aux=True)(params,x,y)
    norm=jnp.sqrt(sum(jnp.sum(g*g) for g in jax.tree.leaves(grad)))
    grad=jax.tree.map(lambda g:g*jnp.minimum(1.,1./(norm+1e-8)),grad)
    first=jax.tree.map(lambda m,g:.9*m+.1*g,first,grad)
    second=jax.tree.map(lambda v,g:.999*v+.001*g*g,second,grad)
    n=n+1
    params=jax.tree.map(lambda w,m,v:w-lr*((m/(1-.9**n))/(jnp.sqrt(v/(1-.999**n))+1e-8)+.0001*w),params,first,second)
    return params,first,second,n,loss,aux,norm


def save_pilot_checkpoint(out, label, params, first, second, step, rng, binding):
    arrays={}
    for family,tree in [('params',params),('adam_m',first),('adam_v',second)]:
        for i,layer in enumerate(tree):
            for name,value in layer.items():
                arrays[f'{family}_{i}_{name}']=np.asarray(value)
    arrays['step']=np.asarray(step,np.int32)
    tmp=out/(label+'.tmp.npz')
    np.savez(tmp,**arrays)
    target=out/(label+'.npz');tmp.replace(target)
    metadata={**binding,'step':int(step),'rng_state':rng.bit_generator.state,
              'checkpoint_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    tmp=out/(label+'.tmp.json');tmp.write_text(json.dumps(metadata,indent=2)+'\n')
    tmp.replace(out/(label+'.json'))


def train_tpu_pilot(data, receipt_path, out, resume=None):
    assert jax.default_backend()=='tpu', 'TPU execution required; no silent CPU fallback'
    receipt=json.loads(receipt_path.read_text())
    assert receipt['status']=='PASS'
    digest=hashlib.sha256(data.read_bytes()).hexdigest()
    assert digest==receipt['arrays_sha256']
    arrays=np.load(data,allow_pickle=False)
    x=np.asarray(arrays['x'],np.float32);y=np.asarray(arrays['y'],np.float32);dev=arrays['dev']
    assert len(x)==len(y)==len(dev) and np.isfinite(x).all() and set(np.unique(y)) <= {0.,1.}
    train=np.flatnonzero(~dev);valid=np.flatnonzero(dev)
    assert len(train)>=256 and len(valid)>=16
    # Fixed chronological subset within DEV is diagnostic only, never a selector.
    valid=valid[:1024]
    rng=np.random.default_rng(61207)
    dims=[x.shape[1],512,256,4096]
    params=[{'w':jnp.asarray(rng.normal(0,np.sqrt(2/a),(a,b)).astype(np.float32)),
             'b':jnp.zeros(b,jnp.float32)} for a,b in zip(dims[:-1],dims[1:])]
    first=jax.tree.map(jnp.zeros_like,params);second=jax.tree.map(jnp.zeros_like,params);n=jnp.array(0)
    source_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    binding={'source_sha256':source_sha,'arrays_sha256':digest,
             'receipt_sha256':hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
             'architecture':dims,'backend':jax.default_backend(),'hardware':str(jax.devices()),
             'jax_version':jax.__version__,'seed':61207,'no_external_checkpoint':True}
    if resume:
        meta=json.loads(resume.with_suffix('.json').read_text())
        assert all(meta.get(k)==binding[k] for k in ('source_sha256','arrays_sha256','architecture'))
        assert hashlib.sha256(resume.read_bytes()).hexdigest()==meta['checkpoint_sha256']
        z=np.load(resume,allow_pickle=False)
        for name,tree in [('params',params),('adam_m',first),('adam_v',second)]:
            for i,layer in enumerate(tree):
                for key in layer:
                    layer[key]=jnp.asarray(z[f'{name}_{i}_{key}'])
        n=jnp.asarray(z['step']);rng.bit_generator.state=meta['rng_state']
    out.mkdir(parents=True,exist_ok=True)
    evaluate=jax.jit(pilot_loss)
    started=time.monotonic();history=[]
    for label,finish,lr in [('training',1000,.001),('finetuning',1500,.0001)]:
        if int(n)>=finish:
            continue
        v,aux=evaluate(params,jnp.asarray(x[valid]),jnp.asarray(y[valid]))
        event={'phase':label,'step':int(n),'dev_bce':float(aux[0]),'dev_soft_tanimoto':float(aux[1])}
        history.append(event);print(json.dumps(event),flush=True)
        while int(n)<finish and time.monotonic()-started<600:
            rows=rng.choice(train,256,replace=len(train)<256)
            params,first,second,n,loss,aux,norm=pilot_step(params,first,second,n,
                jnp.asarray(x[rows]),jnp.asarray(y[rows]),jnp.asarray(lr))
            step=int(n)
            assert np.isfinite(float(loss)) and np.isfinite(float(norm)), 'nonfinite training'
            if step%250==0:
                event={'phase':label,'step':step,'train_loss':float(loss),'train_bce':float(aux[0]),
                       'train_soft_tanimoto':float(aux[1]),'gradient_norm':float(norm),'seconds':time.monotonic()-started}
                print(json.dumps(event),flush=True);history.append(event)
                save_pilot_checkpoint(out,'latest',params,first,second,step,rng,binding)
        if int(n)<finish:
            break
        save_pilot_checkpoint(out,label,params,first,second,int(n),rng,binding)
    v,aux=evaluate(params,jnp.asarray(x[valid]),jnp.asarray(y[valid]))
    save_pilot_checkpoint(out,'latest',params,first,second,int(n),rng,binding)
    result={**binding,'status':'COMPLETE' if int(n)==1500 else 'PARTIAL_RESUMABLE',
            'training_steps':min(int(n),1000),'finetuning_steps':max(int(n)-1000,0),
            'train_rows':len(train),'dev_rows':len(valid),
            'final_dev_bce':float(aux[0]),'final_dev_soft_tanimoto':float(aux[1]),
            'seconds':time.monotonic()-started,'history':history,
            'official_submission':False,'mrr_measured':False,'quality_promotion':False}
    (out/'training_report.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('data','receipt','out'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--resume',type=Path)
    a=p.parse_args();train_tpu_pilot(a.data,a.receipt,a.out,a.resume)
