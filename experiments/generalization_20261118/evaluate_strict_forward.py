"""One frozen-primary evaluation after predictions; no fit or configuration search."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import argparse,collections,hashlib,importlib.util,json,multiprocessing,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from rdkit import Chem
from rdkit.Chem.MolStandardize import rdMolStandardize
from polars_catalogue_inference import reference_exclusion_chunk
TAUT=rdMolStandardize.TautomerEnumerator()
@lru_cache(maxsize=20000)
def key(s):
    m=Chem.MolFromSmiles(s);assert m is not None;Chem.RemoveStereochemistry(m);return Chem.MolToInchiKey(TAUT.Canonicalize(m))[:14]
def digest(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def metric(x):
    x=np.array(x);return {'mrr25':float(x.mean()),'top1':float((x==1).mean()),'top5':float((x>=.2).mean()),'top25':float((x>0).mean()),'molecules':len(x)}
def main():
    p=argparse.ArgumentParser()
    for n in ['split','baseline','selected','assets','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic()
    inference=json.loads((a.selected/'strict_forward_report.json').read_text());selection=json.loads((a.selected/'frozen_forward_selection.json').read_text())
    assert not inference['labels_opened'] and selection['new_locked_labels_read']==False
    assert digest(a.selected/'frozen_forward_selection.json')==inference['selection_sha256']
    assert digest(a.baseline/'baseline_submission.csv')==inference['baseline_sha256'] and digest(a.selected/'selected_submission.csv')==inference['prediction_sha256']
    base=pl.read_csv(a.baseline/'baseline_submission.csv').sort('molecule_id');pred=pl.read_csv(a.selected/'selected_submission.csv').sort('molecule_id')
    assert base['molecule_id'].equals(pred['molecule_id']) and len(pred)==256
    # Target labels are opened only after all predictions and configuration hashes exist.
    labels=pl.read_parquet(a.split/'sealed_strict_labels.parquet');truth=dict(labels.select('molecule_id','truth_key').iter_rows())
    refs=pl.read_parquet(a.assets/'references.parquet',columns=['normalized_smiles']);strings=refs['normalized_smiles'].to_list()
    signatures={tuple(sorted(collections.Counter(atom.GetSymbol() for atom in Chem.MolFromSmiles(s).GetAtoms() if atom.GetAtomicNum()!=1).items())) for s in labels['smiles']}
    parts=[(strings[i:i+512],signatures,set(truth.values())) for i in range(0,len(strings),512)]
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn')) as pool:expected=np.concatenate(list(pool.map(reference_exclusion_chunk,parts)))
    assert np.array_equal(expected,np.load(a.split/'reference_keep_mask.npy',allow_pickle=False)),'Reference exclusion mask does not match held identities'
    rows=[];source=dict(labels.select('molecule_id','ingest_source').iter_rows())
    for (mid,b),(_,s) in zip(base.iter_rows(),pred.iter_rows()):
        kb=[key(v) for v in b.split(';')];ks=[key(v) for v in s.split(';')];assert len(kb)==len(set(kb)) and len(ks)==len(set(ks)) and set(kb)==set(ks)
        t=truth[mid];rb=1/(kb.index(t)+1) if t in kb else 0.;rs=1/(ks.index(t)+1) if t in ks else 0.
        rows.append({'molecule_id':mid,'ingest_source':source[mid],'baseline_rr':rb,'selected_rr':rs})
    frame=pl.DataFrame(rows);frame.write_csv(a.out/'strict_per_identity.csv');b=frame['baseline_rr'].to_numpy();v=frame['selected_rr'].to_numpy();delta=v-b
    rng=np.random.default_rng(20261118);boot=delta[rng.integers(0,len(delta),(8000,len(delta)))].mean(1);ci=np.quantile(boot,[.025,.975]).tolist()
    subgroups={}
    for g in frame.partition_by('ingest_source',maintain_order=True):subgroups[g['ingest_source'][0]]={'baseline':metric(g['baseline_rr'].to_numpy()),'selected':metric(g['selected_rr'].to_numpy()),'delta':float((g['selected_rr']-g['baseline_rr']).mean())}
    failure_rate=len(inference['candidate_failures'])/max(1,inference['supported_queries']*selection['candidate_cap'])
    eligible=delta.mean()>0 and ci[0]>0 and (v==1).sum()>=(b==1).sum() and failure_rate<=.01
    report={'status':'completed_once_frozen_primary_confirmation','primary_method':selection['primary_method'],'baseline':metric(b),'selected':metric(v),
        'mrr_delta':float(delta.mean()),'relative_mrr_change':float(delta.mean()/b.mean()) if b.mean() else None,'paired_identity_ci95':ci,
        'improved_identities':int((delta>0).sum()),'worsened_identities':int((delta<0).sum()),'subgroups':subgroups,
        'reference_exclusion_mask_verified':True,'candidate_failure_fraction':failure_rate,'eligible_for_full_competition_test':bool(eligible),
        'full_400_offline_inference_tested':False,'new_method_noise_robustness_tested':False,'production_promoted':False,
        'foundation_pretraining_overlap':'Unknown; project selection/training pools excluded, target structures preexist in catalogue',
        'selected_configuration_changed':False,'pandas_imported':'pandas' in sys.modules,'selection_sha256':inference['selection_sha256'],
        'new_locked_labels_now_consumed':True,'old_augmentation_locked128_opened':False,'official_score':None,'seconds':time.monotonic()-start}
    (a.out/'strict_confirmation_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':main()
