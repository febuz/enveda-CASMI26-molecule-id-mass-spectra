"""Remote CPU contracts using published arrays plus explicit synthetic fixtures."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
import numpy as np
import polars as pl
from runtime import Assets,metric_key,spectral_cosine


def main():
    root=Path('/kaggle/input');work=Path('/kaggle/working');app=Path(__file__).parent
    profile=json.loads((app/'profile.json').read_text());lock=json.loads((work/'approved_loaded_inputs.json').read_text())
    a=Assets(root,profile,lock);p=a.file('samartalwar/casmi-2026-spectral-library-massbankharmonized','spectra.parquet')
    r=pl.scan_parquet(p).filter(pl.col('mzs').list.len()>=4).head(1).collect().row(0,named=True)
    q=dict(molecule_id='FUNCTIONAL_SELF_MATCH_ONLY',precursor_mz=r['precursor_mz'],adduct=r['adduct'],ionization_mode=r['ion_mode'].lower(),ms2_mzs=r['mzs'],ms2_normalized_intensities=r['intensities'])
    pl.DataFrame([q],infer_schema_length=None).write_parquet(work/'fixture_query.parquet')
    pl.DataFrame([{'molecule_id':q['molecule_id'],'smiles':r['smiles']}]).write_csv(work/'fixture_baseline.csv')
    subprocess.run([sys.executable,str(app/'runtime.py'),'--profile',str(app/'profile.json'),'--lock',str(work/'approved_loaded_inputs.json'),'--baseline',str(work/'fixture_baseline.csv'),'--test',str(work/'fixture_query.parquet'),'--out',str(work/'rerun_contract')],check=True)
    report=json.loads((work/'rerun_contract/submission_audit.json').read_text());assert report['status']=='passed'
    assert report['submission_sha256']==hashlib.sha256((work/'rerun_contract/submission.csv').read_bytes()).hexdigest()
    details=[json.loads(s) for s in (work/'rerun_contract/molecule_detail.jsonl').read_text().splitlines()]
    csv=pl.read_csv(work/'rerun_contract/submission.csv').row(0,named=True)
    assert details[0]['smiles']==csv['smiles'].split(';') and len(details[0]['keys'])==len(set(details[0]['keys']))<=25
    broken={k:dict(v) for k,v in lock.items()};key='dmitriigluzdov/casmi26-fold-safe-fpnet/split.parquet';broken[key]['sha256']='0'*64
    try:Assets(root,profile,broken).file('dmitriigluzdov/casmi26-fold-safe-fpnet','split.parquet')
    except AssertionError:pass
    else:raise AssertionError('Changed bytes accepted')
    assert metric_key('C[C@H](O)C(=O)O')==metric_key('C[C@@H](O)C(=O)O')
    cos,n=spectral_cosine([10.,20.,30.,40.],[1,2,3,4],[10.,20.,30.,40.],np.sqrt([1,2,3,4]));assert n==4 and abs(cos-1)<1e-10
    # Rebuild a two-record synthetic source checkout, explicitly not a historic reproduction.
    source=work/'massbank_fixture';source.mkdir(exist_ok=True)
    text='''ACCESSION: FIXTURE001
LICENSE: CC BY 4.0
AUTHORS: Contract fixture, not scientific data
CH$NAME: ethanol fixture
CH$SMILES: CCO
AC$MASS_SPECTROMETRY: MS_TYPE MS2
AC$MASS_SPECTROMETRY: ION_MODE POSITIVE
MS$FOCUSED_ION: PRECURSOR_M/Z 47.0491
MS$FOCUSED_ION: PRECURSOR_TYPE [M+H]+
PK$PEAK: m/z int. rel.int.
  10.0 1.0 250
  20.0 2.0 500
  30.0 3.0 750
  40.0 4.0 999
//
'''
    (source/'allowed.txt').write_text(text);(source/'excluded.txt').write_text(text.replace('CC BY 4.0','CC BY-NC-ND 4.0').replace('FIXTURE001','FIXTURE002'))
    for cmd in [['git','init','-q',str(source)],['git','-C',str(source),'add','.'],['git','-C',str(source),'-c','user.name=CASMI Contract','-c','user.email=contract@example.invalid','commit','-qm','Synthetic reproducibility fixture']]:subprocess.run(cmd,check=True)
    commit=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
    subprocess.run([sys.executable,str(app/'rebuild_massbank.py'),'--source',str(source),'--commit',commit,'--out',str(work/'massbank_rebuild_contract')],check=True)
    rebuilt=json.loads((work/'massbank_rebuild_contract/BUILD.json').read_text());assert rebuilt['spectra']==1 and rebuilt['structures']==1 and rebuilt['excluded']==1
    result={'status':'passed','checks':['frozen-byte inference','final CSV/detail/hash agreement','metric identity deduplication','changed source rejection','one-to-one spectral normalization','MassBank source commit lock','MassBank ND exclusion','MassBank provenance and fingerprints'],'quality_status':'not_evaluated','fixtures':'one published MassBank self-match plus synthetic records; not holdout performance'}
    (work/'contract_results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))


if __name__=='__main__':main()
