"""Generic frozen inference on strict queries; no label file is opened."""
from pathlib import Path
import argparse,gc,importlib.util,json,time,sys
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from polars_catalogue_inference import FrozenEngine,query_groups,digest,load_structure_cache
from numeric_contract import FEATURES
from fragment_contract import NAMES

def main():
    p=argparse.ArgumentParser()
    for n in ['assets','model','split','cache','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);(a.out/'candidate_panels').mkdir(exist_ok=True);start=time.monotonic()
    manifest=json.loads((a.split/'strict_split_report.json').read_text())
    for n in ['strict_queries.parquet','reference_keep_mask.npy']:assert digest(a.split/n)==manifest['files'][n]
    assert digest(a.assets/'references.parquet')=='8521cb7fc8e9bfb4c99c80bfa4d255a551c78b32a7cc00d0319756a4025b8a41'
    assert digest(a.assets/'reference_spectra.npz')=='2125056d9b8275116b407cc712acd13faf2f2ec00cf844211ed8b0b3006abda5'
    load_structure_cache(a.cache)
    engine=FrozenEngine(a.assets,a.model);engine.keep=np.load(a.split/'reference_keep_mask.npy',allow_pickle=False)
    assert engine.keep.dtype==bool and len(engine.keep)==engine.references.height
    queries=pl.read_parquet(a.split/'strict_queries.parquet');predictions=[];timing=[]
    try:
        for number,(mid,mass,spectra) in enumerate(query_groups(queries),1):
            assert time.monotonic()-start<26000
            t=time.monotonic();summaries=engine.neighbours(spectra);records=engine.candidates(engine.catalogue,mass)
            guesses,x,fusion=engine.rank(records,mass,spectra,summaries)
            predictions.append({'molecule_id':mid,'smiles':';'.join(guesses)})
            panel=pl.DataFrame({'molecule_id':[mid]*len(records),'candidate_key':[r['key'] for r in records],'raw_smiles':[r['output_smiles'] for r in records],'frozen_fusion_score':fusion})
            panel=panel.with_columns([pl.Series(c,x[:,i]) for i,c in enumerate(FEATURES+NAMES)]);panel.write_parquet(a.out/'candidate_panels'/(mid+'.parquet'))
            timing.append({'molecule_id':mid,'candidates':len(records),'seconds':time.monotonic()-t})
            if number%8==0:print(json.dumps({'molecules':number,'seconds':time.monotonic()-start}),flush=True)
            del panel,x,records;gc.collect()
        pl.DataFrame(predictions).sort('molecule_id').write_csv(a.out/'baseline_submission.csv')
        report={'status':'completed_blind_strict_baseline','molecules':len(predictions),'ground_truth_labels_opened':False,'reference_mask_applied':True,
            'query_sha256':digest(a.split/'strict_queries.parquet'),'baseline_submission_sha256':digest(a.out/'baseline_submission.csv'),
            'rows':timing,'seconds':time.monotonic()-start,'pandas_imported':'pandas' in sys.modules,'accuracy_measured':False}
        (a.out/'blind_baseline_report.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2),flush=True)
    finally:engine.close()

if __name__=='__main__':main()
