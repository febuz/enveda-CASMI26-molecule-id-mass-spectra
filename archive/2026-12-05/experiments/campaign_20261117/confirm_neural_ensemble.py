"""One frozen-model evaluation on sealed fresh identities and fixed noise.

No fit calls, configuration search or weights changed after reading labels.
"""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from neural_fusion import fused_scores,metrics
from polars_catalogue_inference import official_key


def digest(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()


def predict_panels(panels,scores,model,selection):
    predictions=[];recall_keys={};counts=[]
    for path in sorted(panels.glob('*.parquet')):
        g=pl.read_parquet(path);s=pl.read_parquet(scores/path.name)
        assert g['candidate_key'].equals(s['candidate_key']) and g.height==s.height
        new=[c for c in s.columns if c not in g.columns]
        g=g.join(s.select('candidate_key',*new),on='candidate_key',how='left',maintain_order='left')
        g=g.with_columns(*[pl.col(c).cast(pl.Float32).fill_nan(0).fill_null(0).cast(pl.Float64) for c in selection['features']])
        meta=model.predict(g.select(selection['features']).to_numpy(),num_threads=2)
        fusion=fused_scores(g['frozen_fusion_score'].to_numpy(),g['mist_soft_tanimoto'].to_numpy(),
            g['mist_loglik_mean'].to_numpy(),g['mist_available'].to_numpy(),meta,selection['selected'])
        order=np.argsort(-fusion,kind='stable');guesses=[];seen=set()
        for i in order:
            smiles=g['raw_smiles'][int(i)];key=official_key(smiles)
            assert key==g['candidate_key'][int(i)]
            if key in seen:continue
            seen.add(key);guesses.append(smiles)
            if len(guesses)==25:break
        mid=path.stem;predictions.append({'molecule_id':mid,'smiles':';'.join(guesses)})
        recall_keys[mid]=set(g['candidate_key']);counts.append({'molecule_id':mid,'candidates':g.height,
            'mist_candidates':int(g['mist_available'].sum())})
        del g,s,meta,fusion;gc.collect()
    return predictions,recall_keys,counts


def evaluate(rows,truth):
    values=[]
    for row in rows:
        keys=[official_key(s) for s in row['smiles'].split(';')]
        assert len(keys)==len(set(keys)) and None not in keys and 1<=len(keys)<=25
        target=truth[row['molecule_id']]
        values.append(1/(keys.index(target)+1) if target in keys else 0.)
    return np.asarray(values)


def main():
    p=argparse.ArgumentParser()
    for name in ['selection','fresh','scores','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    selection=json.loads((a.selection/'frozen_selection.json').read_text());model_path=a.selection/'neural_ranker.txt'
    assert digest(model_path)==selection['model_sha256']
    assert not selection['confirmation_labels_read']
    assert digest(Path(__file__).parent/'neural_fusion.py')==selection['fusion_module_sha256']
    plan={'selection_sha256':digest(a.selection/'frozen_selection.json'),'model_sha256':digest(model_path),
        'selected':selection['selected'],'primary':'Selected ensemble vs legacy baseline on 128 sealed identities',
        'secondary':'Selected ensemble vs expanded frozen ranker; paired noise on32 identities',
        'promotion_rule':'Positive fresh MRR delta vs legacy, top1 loss at most1/128, worst noise loss <=0.03; full valid offline inference still required.',
        'statistical_claim':'Proven positive paired gain only if its95% interval excludes zero.',
        'configuration_search':False,'labels_opened':False}
    (a.out/'frozen_evaluation_plan.json').write_text(json.dumps(plan,indent=2))
    model=lgb.Booster(model_file=str(model_path));assert model.num_feature()==len(selection['features'])
    all_predictions={};keys={};counts=[]
    for kind,role in [('clean','confirmation'),('mz_5ppm','confirmation_mz_5ppm'),('intensity_sigma02','confirmation_intensity_sigma02'),('weak_peak_drop25','confirmation_weak_peak_drop25')]:
        pred,candidates,rows=predict_panels(a.fresh/kind/'candidate_panels',a.scores/role/'candidate_scores',model,selection)
        pl.DataFrame(pred).write_csv(a.out/(kind+'_submission.csv'));all_predictions[kind]=pred
        if kind=='clean':keys=candidates;counts=rows
    # The source of truth is opened exactly once, after all four prediction sets.
    labels=pl.read_parquet(a.fresh/'sealed_fresh_labels.parquet');truth=dict(labels.select('molecule_id','truth_key').iter_rows())
    assert set(truth)=={r['molecule_id'] for r in all_predictions['clean']}
    baseline=pl.read_csv(a.fresh/'clean/baseline_submission.csv').sort('molecule_id').to_dicts()
    expanded=pl.read_csv(a.fresh/'clean/expanded_submission.csv').sort('molecule_id').to_dicts()
    chosen=evaluate(all_predictions['clean'],truth);base=evaluate(baseline,truth);union=evaluate(expanded,truth)
    assert [r['molecule_id'] for r in baseline]==[r['molecule_id'] for r in all_predictions['clean']]
    rng=np.random.default_rng(20261118);idx=rng.integers(len(base),size=(4000,len(base)))
    comparisons={}
    for name,ref in [('legacy',base),('expanded',union)]:
        delta=chosen-ref
        comparisons[name]={'mrr_delta':float(delta.mean()),'relative_mrr_change':float(delta.mean()/ref.mean()) if ref.mean() else None,
            'paired_delta_ci95':np.quantile(delta[idx].mean(1),[.025,.975]).tolist(),
            'improved_identities':int((delta>0).sum()),'worsened_identities':int((delta<0).sum())}
    stress={};drops=[]
    for kind in ['mz_5ppm','intensity_sigma02','weak_peak_drop25']:
        pred=all_predictions[kind];ids={r['molecule_id'] for r in pred}
        clean=evaluate([r for r in all_predictions['clean'] if r['molecule_id'] in ids],truth)
        perturbed=evaluate(pred,truth);drop=float(clean.mean()-perturbed.mean());drops.append(drop)
        legacy_noise=pl.read_csv(a.fresh/kind/'baseline_submission.csv').sort('molecule_id').to_dicts()
        legacy_clean=evaluate([r for r in baseline if r['molecule_id'] in ids],truth);legacy_noisy=evaluate(legacy_noise,truth)
        stress[kind]={'clean':metrics(clean),'noisy':metrics(perturbed),'mrr_drop':drop,
            'legacy_clean':metrics(legacy_clean),'legacy_noisy':metrics(legacy_noisy),
            'legacy_mrr_drop':float(legacy_clean.mean()-legacy_noisy.mean())}
    rows=[{'molecule_id':r['molecule_id'],'legacy_rr':float(b),'expanded_rr':float(u),'selected_rr':float(c),
        'ingest_source':str(labels.filter(pl.col('molecule_id')==r['molecule_id'])['ingest_source'][0])}
        for r,b,u,c in zip(all_predictions['clean'],base,union,chosen)]
    per=pl.DataFrame(rows);per.write_csv(a.out/'per_identity.csv');subgroups={}
    for group in per.partition_by('ingest_source',maintain_order=True):
        subgroups[group['ingest_source'][0]]={'legacy':metrics(group['legacy_rr'].to_numpy()),
            'selected':metrics(group['selected_rr'].to_numpy())}
    report={'status':'completed_frozen_neural_confirmation','metrics':{'legacy':metrics(base),'expanded':metrics(union),'selected':metrics(chosen)},
        'paired_comparisons':comparisons,'stress':stress,'subgroups':subgroups,
        'candidate_recall':float(np.mean([truth[mid] in values for mid,values in keys.items()])),
        'eligible_for_full_inference':bool(chosen.mean()>base.mean() and (chosen==1).mean()>=(base==1).mean()-1/128 and max(drops)<=.03),
        'positive_gain_ci_excludes_zero':bool(comparisons['legacy']['paired_delta_ci95'][0]>0),
        'rmse':None,'rmse_note':'Ranking outputs are not calibrated probabilities; no arbitrary RMSE reduction is invented.',
        'selected_configuration_changed':False,'pandas_imported':'pandas' in sys.modules,
        'scope':'Own unseen tuning identities, reference excluded; target structures preexist in catalogue. Foundation-model pretraining exposure unknown.',
        'official_score':None,'production_promoted':False,'seconds':time.monotonic()-started,
        'frozen_evaluation_plan_sha256':digest(a.out/'frozen_evaluation_plan.json')}
    assert not report['pandas_imported'];(a.out/'confirmation_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
