"""Post-mortem paired diagnostics; no training, GPU, hidden test or new submit."""
import glob,hashlib,importlib.util,json,sys,time
from pathlib import Path
import numpy as np
import polars as pl
from incumbent import load_m23,full_baseline,incumbent_order

BASE=Path('/media/knight2/claude-data/knight1')
ARM=BASE/'arm_deploy_20261206';J=BASE/'joint_matrix_20261206'
M23=Path('/mnt/pmem1/casmi26/runs/ideas/v33/m234')
ROOT=Path('/mnt/pmem1/casmi26/runs/s1v7/panels')
CROSS=BASE/'codex_v39ad_context_20261207/canonical_crosswalk'
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()


def quality(order,keys,truth):
    unique=[];seen=set()
    for i in order:
        k=keys[int(i)]
        if k not in seen:seen.add(k);unique.append(k)
    rank=unique.index(truth)+1 if truth in seen else None
    return {'rank':rank,'rr25':1./rank if rank is not None and rank<=25 else 0.,
            'top1':rank==1,'top25':rank is not None and rank<=25,'in_pool':rank is not None}


def main():
    assert not str(Path.cwd()).startswith('/Users/')
    sys.modules.setdefault('pandas',None)
    import lightgbm as lgb
    started=time.monotonic();out=Path('output');out.mkdir(exist_ok=True)
    assert not (out/'report.json').exists()
    m2,m3=load_m23(M23)
    source_prod=pl.read_parquet(ARM/'v39aa_v2_out/e5_dump.parquet')
    error=0.;changed_prod_top1=0
    for g in source_prod.partition_by('molecule_id',maintain_order=True):
        g=g.sort('ci');pred=full_baseline(g['_e5'],g['baseline'],g['cand_key'].to_list(),m2,m3)
        error=max(error,float(np.max(np.abs(pred-g['prod'].to_numpy()))))
        changed_prod_top1+=int(np.argmax(pred)!=np.argmax(g['baseline'].to_numpy()))
    assert error<1e-12,('cannot reconstruct actual production correction',error)
    print(json.dumps({'stage':'production_formula_parity','max_abs':error,'placeholder_only':True}),flush=True)
    receipt=json.loads((CROSS/'receipt.json').read_text());assert receipt['status']=='COMPLETE'
    mapping=pl.concat([pl.read_parquet(CROSS/p,columns=['smiles','metric_key']) for p in sorted(receipt['parts'])])
    lookup=dict(mapping.iter_rows())
    train=pl.read_parquet('/home/knight2/casmi26/data/train.parquet',columns=['normalized_smiles'])['normalized_smiles'].to_list()
    groups=pl.concat([pl.read_parquet(p) for p in sorted(ROOT.glob('panels_FRESHDEV_p*/groups_eval*.parquet'))])
    truth={g['mid']:lookup[train[int(g['rows'][0])]] for g in groups.to_dicts()}
    for g in groups.to_dicts():assert {lookup[train[int(r)]] for r in g['rows']}=={truth[g['mid']]}
    raw=pl.concat([pl.read_parquet(p,columns=['mid','cand_key','cand_smiles']) for p in sorted(ROOT.glob('panels_FRESHDEV_p*/panels/*.parquet'))]).unique()
    assert raw.select(pl.struct('mid','cand_key').n_unique()).item()==raw.height
    parts=sorted(p for p in (J/'e5full').glob('FRESHDEV_*.parquet') if not p.name.endswith('_universe.parquet'))
    d=pl.concat([pl.read_parquet(p) for p in parts]).join(raw,on=['mid','cand_key'],how='left',validate='m:1')
    assert d['cand_smiles'].null_count()==0
    d=d.with_columns(pl.col('_group').cast(pl.String).alias('molecule_id'),pl.lit('class2_3').alias('view_lib'))
    d=d.sort(['molecule_id','baseline','cand_key'],descending=[False,True,False],maintain_order=True).unique(['molecule_id','cand_key'],keep='first',maintain_order=True)
    spec=importlib.util.spec_from_file_location('arm_step',ARM/'arm_step.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
    report=json.loads((J/'e_arms/e_arms_report_E1S.json').read_text())
    paths={'u':J/'u_r3/scores_long_u_FRESHDEV.parquet','s':J/'s_r3/scores_long_s_FRESHDEV.parquet'}
    for b,path in paths.items():
        assert sha(path)==report['inputs'][b][path.name]
        on=['mid','cand_key']+(['view_lib'] if b=='s' else [])
        d=a.add_block(d,b,pl.read_parquet(path,columns=on+['score']).rename({'score':b}),on=on)
    adir=ARM/'arm_e1s';man=json.loads((adir/'arm_manifest.json').read_text())
    model=lgb.Booster(params={'num_threads':4},model_file=str(adir/'model_E1S.txt'));gate=lgb.Booster(params={'num_threads':4},model_file=str(adir/'gate_E1S.txt'))
    feats=json.loads((adir/'model_E1S.txt.features.json').read_text());gf=json.loads((adir/'gate_E1S.features.json').read_text())
    x,views,p=a.rerank(d,model,gate,feats,gf,float(man['theta']),'u')
    keep=dict(zip(views['molecule_id'],views['keep']))
    # Pinning order requires exactly the deployment's stable cand_key order.
    records=[];proxy_vs_full=0;metric_label_disagreements=0;metric_alias_rows=0
    for g in x.sort('molecule_id','cand_key',maintain_order=True).partition_by('molecule_id',maintain_order=True):
        mid=g['mid'][0];view=g['molecule_id'][0];cls=g['cls'][0]
        sourcekeys=g['cand_key'].to_list();keys=[lookup[s] for s in g['cand_smiles']]
        metric_alias_rows+=len(keys)-len(set(keys))
        metric_label_disagreements+=sum(bool(v)!=(k==truth[mid]) for v,k in zip(g['label'],keys))
        b=g['baseline'].to_numpy();prod=full_baseline(g['_e5'],b,sourcekeys,m2,m3)
        scores=g['s'].to_numpy();pinned=bool(keep[view])
        proxy_vs_full+=int(np.argmax(b)!=np.argmax(prod))
        orders={'E0_proxy':np.argsort(-b,kind='stable'),'full_BIO5_reconstruction':np.argsort(-prod,kind='stable'),
                'E1S_original_gate':incumbent_order(sourcekeys,b,scores,pinned),
                'E1S_full_incumbent_counterfactual':incumbent_order(sourcekeys,prod,scores,pinned)}
        for name,order in orders.items():records.append({'mid':mid,'cls':cls,'view':view,'truth':truth[mid],'method':name,'kept':pinned,**quality(order,keys,truth[mid])})
    frame=pl.DataFrame(records);frame.write_parquet(out/'per_view.parquet')
    summary=frame.group_by('method','cls').agg(pl.len().alias('views'),pl.col('rr25').mean(),pl.col('top1').mean(),pl.col('top25').mean(),pl.col('in_pool').mean()).sort('method','cls').to_dicts()
    identities=sorted(set(frame['truth']));deltas={}
    for method in ['E1S_original_gate','E1S_full_incumbent_counterfactual']:
        by=frame.filter(pl.col('method')==method).join(frame.filter(pl.col('method')=='full_BIO5_reconstruction').select('view',pl.col('rr25').alias('rr_base')),on='view').with_columns((pl.col('rr25')-pl.col('rr_base')).alias('delta'))
        per=[];counts=[]
        for key in identities:
            q=by.filter(pl.col('truth')==key)
            per.append([q.filter(pl.col('cls')==c)['delta'].mean() for c in ['class2','class3']]);counts.append(q.filter(pl.col('cls')=='class2').height)
        a0=np.asarray(per);counts=np.asarray(counts);rng=np.random.default_rng(390712)
        boots=np.asarray([(lambda ix:(a0[ix]*counts[ix,None]).sum(0)/counts[ix].sum())(rng.integers(0,len(a0),len(a0))) for _ in range(10000)])
        deltas[method]={'class_delta':by.group_by('cls').agg(pl.col('delta').mean()).to_dicts(),'macro_ci95':np.quantile(boots.mean(1),[.025,.975]).tolist(),'clusters':len(identities)}
    result={'status':'COMPLETE_POSTHOC_REUSED_DEV_NOT_RELEASE','official_v39aa':{'ref':'59461242','score':.369,'parent_score':.385,'delta':-.016},
        'production_M23_formula_parity_max_abs':error,'placeholder_E0_prod_top1_differences':changed_prod_top1,
        'FD_E0_prod_top1_differences':proxy_vs_full,'canonical_label_disagreements':metric_label_disagreements,
        'metric_alias_rows_collapsed':metric_alias_rows,'summary':summary,'paired_vs_reconstructed_incumbent':deltas,
        'sources_sha256':{str(p):sha(p) for p in [Path(__file__),Path(__file__).with_name('incumbent.py'),ARM/'arm_step.py',CROSS/'receipt.json',ARM/'v39aa_v2_out/e5_dump.parquet',*parts,*paths.values(),M23/'m2_enzyme_orthology.parquet',M23/'m3_molecule_alphafold.parquet']},
        'seconds':time.monotonic()-started,'gpu_used':False,'pandas_imported':sys.modules.get('pandas') is not None,
        'limitations':['reused DEV, exploratory','same reconstructed E5 panel, full driver-panel parity still unproven','counterfactual gate not retrained on full incumbent target','hidden-test causal loss attribution unavailable','no model promoted or submitted']}
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()
