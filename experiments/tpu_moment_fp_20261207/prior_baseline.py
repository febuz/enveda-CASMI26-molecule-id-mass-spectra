"""Remote CPU diagnostic: do not confuse sparse-bit frequency learning with spectral value."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np


def evaluate_train_prior(data, receipt_path, report_path, out):
    assert not str(Path.cwd()).startswith('/Users/'), 'remote CPU only'
    digest=hashlib.sha256(data.read_bytes()).hexdigest()
    receipt=json.loads(receipt_path.read_text())
    assert digest==receipt['arrays_sha256'] and receipt['status']=='PASS'
    z=np.load(data,allow_pickle=False)
    y=z['y'].astype(np.float64);dev=z['dev']
    prior=np.clip(y[~dev].mean(axis=0),1e-5,1-1e-5)
    target=y[np.flatnonzero(dev)[:1024]]
    bce=float(-(target*np.log(prior)+(1-target)*np.log1p(-prior)).mean())
    intersection=target@prior
    tan=float(np.mean(intersection/(target.sum(axis=1)+prior.sum()-intersection+1e-6)))
    result={'status':'PASS','baseline':'constant TRAIN-row fingerprint frequency; no spectral input',
            'arrays_sha256':digest,'dev_rows':len(target),'bce':bce,'soft_tanimoto':tan,
            'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'selection_used':False,'mrr_measured':False}
    if report_path and report_path.exists():
        trained=json.loads(report_path.read_text())
        assert trained['arrays_sha256']==digest and trained['dev_rows']==len(target)
        result.update(training_report_sha256=hashlib.sha256(report_path.read_bytes()).hexdigest(),
                      trained_status=trained['status'],
                      neural_minus_prior_bce=trained['final_dev_bce']-bce,
                      neural_minus_prior_soft_tanimoto=trained['final_dev_soft_tanimoto']-tan)
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('data','receipt','out'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--training-report',type=Path)
    a=p.parse_args();evaluate_train_prior(a.data,a.receipt,a.training_report,a.out)
