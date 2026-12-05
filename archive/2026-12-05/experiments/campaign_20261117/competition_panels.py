"""General competition-input chemistry with an existing-submission fallback.

Reads the mounted test file on every execution. No query IDs or per-query
predictions are embedded. The broad catalogue is filtered from original shards.
"""
from pathlib import Path
import argparse,gc,importlib.util,json,sys,time,traceback
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from polars_catalogue_inference import FrozenEngine,build_expanded_cache,query_groups,official_key,digest,load_structure_cache
from numeric_contract import FEATURES
from fragment_contract import NAMES


def main():
    p=argparse.ArgumentParser()
    for name in ['assets','model','catalog','test','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--structure-cache',type=Path)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    queries=pl.read_parquet(a.test);groups=query_groups(queries)
    info={'molecules':len(groups),'spectra':queries.height,'test_sha256':digest(a.test),
        'polarity_spectra':dict(queries.group_by('ionization_mode').len().iter_rows()),
        'precursor_mz_min':float(queries['precursor_mz'].min()),'precursor_mz_max':float(queries['precursor_mz'].max()),
        'spectral_peaks':int(queries['ms2_mzs'].list.len().sum()),'input_predictions_loaded':False}
    (a.out/'input_summary.json').write_text(json.dumps(info,indent=2))
    engine=FrozenEngine(a.assets,a.model)
    try:
        cache_info=load_structure_cache(a.structure_cache) if a.structure_cache else None
        # Finish every legacy prediction before spending the broad-catalogue budget.
        baseline=engine.infer(queries,a.out/'legacy',budget=6000)['baseline']
        pl.DataFrame(baseline).write_csv(a.out/'baseline_submission.csv')
        expanded=build_expanded_cache(a.catalog,groups,a.out/'expanded_cache')
        union=pl.concat([engine.catalogue,expanded]).sort('mass',maintain_order=True)
        panel_root=a.out/'candidate_panels';panel_root.mkdir(exist_ok=True)
        failures=[];counts=[];finished=[]
        for number,(mid,mass,spectra) in enumerate(groups,1):
            if time.monotonic()-started>26000:
                failures.append({'molecule_id':mid,'error':'Broad catalogue time budget exhausted; legacy fallback retained.'});continue
            try:
                summaries=engine.neighbours(spectra);records=engine.candidates(union,mass)
                guesses,features,fusion=engine.rank(records,mass,spectra,summaries)
                frame=pl.DataFrame({'molecule_id':[mid]*len(records),'candidate_key':[r['key'] for r in records],
                    'raw_smiles':[r['output_smiles'] for r in records],'feature_smiles':[r['smiles'] for r in records],
                    'frozen_fusion_score':fusion})
                frame=frame.with_columns([pl.Series(name,features[:,i]) for i,name in enumerate(FEATURES+NAMES)])
                frame.write_parquet(panel_root/(mid+'.parquet'));finished.append(mid)
                counts.append({'molecule_id':mid,'candidates':len(records)})
                del frame,features,fusion,records;gc.collect()
            except Exception as error:
                failures.append({'molecule_id':mid,'error':str(error)[-1200:],'traceback':traceback.format_exc()[-2500:]})
            if number%8==0:print(json.dumps({'stage':'competition_panels','molecules':number,'total':len(groups),'seconds':time.monotonic()-started}),flush=True)
        assert finished,'No broad-catalogue panels completed'
        queries.filter(pl.col('molecule_id').is_in(finished)).write_parquet(a.out/'prepared_queries.parquet')
        report={**info,'status':'passed' if not failures else 'degraded','expanded_molecules':len(finished),
            'structure_only_cache':cache_info,
            'fallback_molecules':len(failures),'failures':failures,'seconds':time.monotonic()-started,
            'pandas_imported':'pandas' in sys.modules,'candidate_count_median':float(np.median([r['candidates'] for r in counts])),
            'candidate_count_max':max(r['candidates'] for r in counts),'query_labels_read':False,'hidden_test_tuning':False}
        (a.out/'panels_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
    finally:engine.close()


if __name__=='__main__':main()
