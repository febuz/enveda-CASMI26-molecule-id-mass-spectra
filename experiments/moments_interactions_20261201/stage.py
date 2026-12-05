"""Remote-only, label-blind bounded screening pack from the existing R3 experiment."""
import hashlib,json
from pathlib import Path
import numpy as np
import polars as pl


def stage():
    assert str(Path.cwd()).startswith('/mnt/'), 'Remote only'
    root=Path('/mnt/pmem1/casmi26/runs/c1_residual_20261201/prepared')
    out=Path('/mnt/pmem1/casmi26/research_ext/moments_20261201');out.mkdir(parents=True,exist_ok=True)
    frame=pl.concat([pl.read_parquet(p) for p in sorted(root.glob('p[0-9][0-9].parquet'))])
    assert set(frame['cohort']) <= {'R3TRAIN','R3DEV'}
    identities={}
    for cohort,limit in [('R3TRAIN',180),('R3DEV',60)]:
        keys=frame.filter(pl.col('cohort')==cohort)['key'].unique().to_list()
        identities[cohort]=sorted(keys,key=lambda x:hashlib.sha256(('moments:'+x).encode()).hexdigest())[:limit]
    assert not set(identities['R3TRAIN']) & set(identities['R3DEV'])
    frame=frame.filter(pl.col('key').is_in(sum(identities.values(),[]))).sort(['_group','baseline','cand_key'],descending=[False,True,False])
    # Selection is independent of labels. Missing answers stay missing; no truth injection.
    frame=frame.with_columns(pl.int_range(0,pl.len()).over('_group').alias('_position')).filter(pl.col('_position')<128)
    groups=frame.partition_by('_group',maintain_order=True)
    mids={r['mid']:r['rows'] for p in Path('/mnt/pmem1/casmi26/runs/r3/panels').glob('p*/groups_*.parquet') for r in pl.read_parquet(p).to_dicts()}
    rows=sorted({int(mids[g['mid'][0]][0]) for g in groups})
    spectra=pl.scan_parquet('/home/knight2/casmi26/data/train.parquet').with_row_index('_row').filter(pl.col('_row').is_in(rows)).select('_row','precursor_mz','ms2_mzs','ms2_normalized_intensities').collect()
    byrow={r['_row']:r for r in spectra.to_dicts()}
    Q=len(groups); C=128; P=128
    scores=np.full((Q,C,3),np.nan,np.float32);base=np.full((Q,C),-1e6,np.float32)
    label=np.zeros((Q,C),bool);mask=np.zeros((Q,C),bool);mz=np.full((Q,P),np.nan,np.float64);it=np.zeros((Q,P),np.float64)
    prec=np.zeros(Q,np.float64);fold=np.zeros(Q,np.int64);is_train=np.zeros(Q,bool);keys=[];cand=[];gid=[]
    for j,g in enumerate(groups):
        n=len(g);scores[j,:n]=g.select('cas9_bi','cas9_jepa','dmax').to_numpy();base[j,:n]=g['baseline'].to_numpy();label[j,:n]=g['label'].to_numpy();mask[j,:n]=True
        key=g['key'][0];keys.append(key);gid.append(g['_group'][0]);cand.append(g['cand_key'].to_list()+['~PAD']*(C-n))
        fold[j]=int(hashlib.sha256(('momentsfold:'+key).encode()).hexdigest()[:8],16)%3
        is_train[j]=g['cohort'][0]=='R3TRAIN'
        s=byrow[int(mids[g['mid'][0]][0])];prec[j]=s['precursor_mz']
        a=np.array(s['ms2_mzs'],float);b=np.array(s['ms2_normalized_intensities'],float)
        valid=np.isfinite(a)&np.isfinite(b)&(b>0)&(a>0)&(a<=prec[j]+1.5)
        a,b=a[valid],b[valid];order=np.argsort(-b,kind='stable')[:P];a,b=a[order],b[order];n=len(a);mz[j,:n]=a;it[j,:n]=b
    np.savez_compressed(out/'screen.npz',scores=scores,baseline=base,label=label,mask=mask,mz=mz,intensity=it,precursor=prec,fold=fold,is_train=is_train,keys=np.array(keys),candidates=np.array(cand),groups=np.array(gid))
    p=out/'screen.npz'; manifest={'source':'existing C1 reconstructed E5 panels, not production V26e numeric parity','sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'queries':Q,'train_identities':len(identities['R3TRAIN']),'reused_dev_identities':len(identities['R3DEV']),'candidate_cap':128,'peaks_cap':128,'candidate_selection':'baseline top128; no labels consulted','spectrum_selection':'first source row per existing mid, intensity top128','holdout_opened':False,'production_ready':False,'source_preparation_sha256':hashlib.sha256((root/'preparation.json').read_bytes()).hexdigest()}
    (out/'stage.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))


if __name__=='__main__':stage()
