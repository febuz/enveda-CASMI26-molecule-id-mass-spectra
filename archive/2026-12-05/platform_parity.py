"""Run identical fixed fixture on Colab and Kaggle, then compare collected reports."""
from pathlib import Path
import sys,json,hashlib
import pandas as pd,numpy as np
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'src'))
from pipeline import predict,identity,environment_report,make_lstm

def run(assets,out):
 assets=Path(assets);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 fixture=pd.read_parquet(assets/'parity_fixture.parquet')
 selection=json.loads((assets/'selection.json').read_text()) if (assets/'selection.json').exists() else {'weights':[1.,0.]}
 weights=selection['weights'];ranker=None
 if weights[1]:
  import lightgbm as lgb
  ranker=lgb.Booster(model_file=str(assets/'lightgbm_ranker.txt'))
 result,_=predict(fixture,assets,out,ranker=ranker,weights=weights)
 keys={r.molecule_id:[identity(s)[0] for s in r.smiles.split(';')] for r in result.itertuples()}
 env=environment_report(out/'environment.json')
 report={'platform':env['platform'],'gpu_name':env.get('gpu'),'fixture_sha256':hashlib.sha256((assets/'parity_fixture.parquet').read_bytes()).hexdigest(),
         'references_sha256':hashlib.sha256((assets/'reference_spectra.npz').read_bytes()).hexdigest(),'ranked_metric_keys':keys,'weights':weights,'gpu_step':None}
 import torch
 if torch.cuda.is_available():
  torch.manual_seed(20261114);model=make_lstm();x=torch.zeros(2,128,3);x[:,0]=torch.tensor([.15,1.,.05]);model.eval()
  with torch.inference_mode():cpu=model(x).numpy();gpu=model.cuda()(x.cuda()).cpu().numpy()
  error=float(np.max(abs(cpu-gpu)));report['gpu_step']={'max_cpu_gpu_abs_error':error,'allclose':bool(np.allclose(cpu,gpu,atol=1e-4,rtol=1e-3))}
  if not report['gpu_step']['allclose']:raise RuntimeError('Neural CPU/GPU parity outside tolerance')
 (out/'platform_report.json').write_text(json.dumps(report,indent=2));return report

def compare(colab,kaggle):
 a=json.loads(Path(colab).read_text());b=json.loads(Path(kaggle).read_text())
 assert a['platform']=='colab' and b['platform']=='kaggle'
 assert a['fixture_sha256']==b['fixture_sha256'] and a['references_sha256']==b['references_sha256']
 assert a['ranked_metric_keys']==b['ranked_metric_keys']
 return {'retrieval_dual_platform_passed':True,'gpu_dual_platform_passed':bool(a.get('gpu_step',{})) and bool(b.get('gpu_step',{}))}

if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2])))
