"""Frozen generic inference and exact competition-file checks; no fitting."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import polars as pl
import lightgbm as lgb
from confirm_neural_ensemble import predict_panels
from polars_catalogue_inference import official_key,digest


def main():
    p=argparse.ArgumentParser()
    for name in ['panels','scores','selection','test','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    selection=json.loads((a.selection/'frozen_selection.json').read_text())
    assert digest(a.selection/'neural_ranker.txt')==selection['model_sha256']
    assert digest(Path(__file__).parent/'neural_fusion.py')==selection['fusion_module_sha256']
    model=lgb.Booster(model_file=str(a.selection/'neural_ranker.txt'))
    assert model.num_feature()==len(selection['features'])
    new,_,counts=predict_panels(a.panels/'candidate_panels',a.scores/'competition/candidate_scores',model,selection)
    baseline=pl.read_csv(a.panels/'baseline_submission.csv');lookup=dict(baseline.iter_rows())
    lookup.update({r['molecule_id']:r['smiles'] for r in new})
    ids=sorted(pl.read_parquet(a.test,columns=['molecule_id'])['molecule_id'].unique().to_list())
    assert set(lookup)==set(ids)
    rows=[]
    for mid in ids:
        smiles=lookup[mid].split(';');keys=[official_key(s) for s in smiles]
        assert 1<=len(smiles)<=25 and None not in keys and len(keys)==len(set(keys))
        rows.append({'molecule_id':mid,'smiles':';'.join(smiles)})
    output=a.out/'submission.csv';pl.DataFrame(rows).write_csv(output)
    readback=pl.read_csv(output);assert readback.columns==['molecule_id','smiles'] and readback['molecule_id'].n_unique()==len(ids)
    panels_report=json.loads((a.panels/'panels_report.json').read_text())
    model_report=json.loads((a.scores/'competition_model_report.json').read_text())
    audit={'status':'passed','molecules':len(ids),'all_ids_once':True,'all_smiles_valid':True,'metric_unique_candidates':True,
        'selected_model_molecules':len(new),'fallback_molecules':len(ids)-len(new),'degraded':panels_report['status']!='passed',
        'internet_required':False,'test_sha256':digest(a.test),'submission_sha256':digest(output),
        'model_sha256':selection['model_sha256'],'selection_sha256':digest(a.selection/'frozen_selection.json'),
        'pandas_imported':'pandas' in sys.modules,'query_labels_read':False,'fit_calls':0,
        'per_query_prediction_lookup_loaded':False,'seconds_final_fusion':time.monotonic()-started,
        'model_device':model_report['device'],
        'colab_tested':False,'official_score':None}
    assert not audit['pandas_imported'];(a.out/'submission_audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2),flush=True)


if __name__=='__main__':main()
