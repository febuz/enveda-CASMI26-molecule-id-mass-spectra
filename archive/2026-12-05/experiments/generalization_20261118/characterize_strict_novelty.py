"""Separate data-steward description; no predictions, metrics or model selection."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from rdkit import Chem,DataStructs
from rdkit.Chem import rdFingerprintGenerator
from rdkit.Chem.Scaffolds import MurckoScaffold
GEN=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048)

def scaffold(mol):
    value=MurckoScaffold.GetScaffoldForMol(mol)
    return Chem.MolToSmiles(value,isomericSmiles=False) if value.GetNumAtoms() else None

def main():
    p=argparse.ArgumentParser()
    for n in ['train','prior','consumed','split','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic()
    # Exactly reproduce the conservative project preselection supersets. Do not
    # open the older augmentation locked file or any prediction/outcome file.
    raw=pl.scan_parquet(a.train).select('normalized_smiles','inchikey14','adduct','precursor_mz')
    old=(raw.filter((pl.col('adduct')=='[M+H]+')&(pl.col('precursor_mz')>0)&(pl.col('precursor_mz')<=1000))
        .unique('inchikey14',keep='first').with_columns(pl.col('inchikey14').hash(seed=20261116).alias('h')).sort('h').head(14032).collect(engine='streaming'))
    aug=(raw.filter(pl.col('adduct').is_in(['[M+H]+','[M-H]-'])).unique('normalized_smiles',keep='first')
        .with_columns(pl.col('normalized_smiles').hash(seed=202611182).alias('h')).sort('h').head(8448).collect(engine='streaming'))
    strings=set(old['normalized_smiles'])|set(aug['normalized_smiles'])
    strings.update(pl.read_parquet(a.prior/'external_labels.parquet',columns=['smiles'])['smiles'])
    strings.update(pl.read_parquet(a.consumed/'sealed_fresh_labels.parquet',columns=['smiles'])['smiles'])
    del old,aug;gc.collect();fingerprints=[];scaffolds=set();invalid=0
    for s in sorted(strings):
        m=Chem.MolFromSmiles(s)
        if m is None:invalid+=1;continue
        Chem.RemoveStereochemistry(m);fingerprints.append(GEN.GetFingerprint(m));sc=scaffold(m)
        if sc:scaffolds.add(sc)
    labels=pl.read_parquet(a.split/'sealed_strict_labels.parquet');rows=[]
    for row in labels.iter_rows(named=True):
        m=Chem.MolFromSmiles(row['smiles']);assert m is not None;Chem.RemoveStereochemistry(m);sc=scaffold(m)
        similarity=max(DataStructs.BulkTanimotoSimilarity(GEN.GetFingerprint(m),fingerprints))
        rows.append({'molecule_id':row['molecule_id'],'ingest_source':row['ingest_source'],'max_project_pool_tanimoto':similarity,
            'acyclic':sc is None,'scaffold_in_project_pool':sc in scaffolds if sc else None})
    frame=pl.DataFrame(rows);frame.write_csv(a.out/'strict_novelty_descriptors.csv');similarity=frame['max_project_pool_tanimoto'].to_numpy()
    report={'status':'completed_strict_panel_novelty_description','molecules':len(frame),'project_comparison_structures':len(fingerprints),
        'invalid_comparison_structures':invalid,'fingerprint':'RDKit Morgan radius2,2048bits,no chirality',
        'max_similarity_quantiles':{str(q):float(np.quantile(similarity,q)) for q in [0,.1,.25,.5,.75,.9,1]},
        'max_similarity_below':{str(t):int((similarity<t).sum()) for t in [.5,.7,.9]},
        'acyclic_targets':int(frame['acyclic'].sum()),'nonempty_scaffold_seen':int(frame['scaffold_in_project_pool'].fill_null(False).sum()),
        'nonempty_scaffold_unseen':int(((~frame['acyclic'])&(~frame['scaffold_in_project_pool'].fill_null(False))).sum()),
        'target_structures_exported':False,'prediction_or_correctness_files_read':False,'model_fit_or_selection':False,
        'old_augmentation_locked_file_opened':False,'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-start,
        'scope':'Descriptive distance to specified project preselection/development pools only; not to all foundation pretraining or the candidate catalogue; no accuracy inference.'}
    (a.out/'strict_novelty_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
