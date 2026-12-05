"""Validation-only panel contracts. Never imported by production inference."""
from pathlib import Path
import hashlib,json
import polars as pl


def audit_panel(panel_dir,fpnet_dir,out):
    panel_dir,fpnet_dir,out=map(Path,(panel_dir,fpnet_dir,out))
    panel=pl.read_parquet(panel_dir/'panel.parquet')
    split=pl.read_parquet(fpnet_dir/'split.parquet')
    keys=set(panel['molecule'].to_list())
    assert len(keys)==250 and panel.height==250,'Panel drift'
    assignments=split.filter(pl.col('inchikey14').is_in(list(keys))|pl.col('key').is_in(list(keys)))
    represented=set(assignments['inchikey14'])|set(assignments['key'])
    assert keys<=represented,'Some panel identities lack split evidence'
    assert set(assignments['fold'])=={'np'},'Panel identity in trained fold'
    audits=[]
    for k in range(5):
        path=fpnet_dir/f'check_inputs_fold{k}.json';r=json.loads(path.read_text())
        assert r['passed'] and r['panel_training_overlap']==0 and r['fold_training_overlap']==0
        audits.append({'fold':k,'publisher_audit_sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    out.mkdir(exist_ok=True,parents=True)
    report={'status':'panel_split_contract_passed','panel_identities':250,'folds':audits,'scope':'publisher split/input audits; no independent retraining or quality experiment','inference_dependency':False,'quality_status':'not_evaluated','allowed_library_validation':'Exclude all evaluation identity aliases from spectral libraries before scoring; do not report self-match as generalization','prior_exposure':'VT prior declares panel held out; exact upstream identity exposure needs separate lineage audit'}
    (out/'panel_contract.json').write_text(json.dumps(report,indent=2));return report
