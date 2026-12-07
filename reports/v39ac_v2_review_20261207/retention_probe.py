"""Remote CPU fixture: distinguish source preservation from metric identity."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import polars as pl
from rdkit import Chem,rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize
assert not str(Path.cwd()).startswith('/Users/') and rdBase.rdkitVersion=='2026.03.3'
smiles=['CC(=O)C','CC(O)=C'];raw=[Chem.MolToInchiKey(Chem.MolFromSmiles(s))[:14] for s in smiles]
def official(s):
 m=Chem.MolFromSmiles(s);Chem.RemoveStereochemistry(m);m=rdMolStandardize.TautomerEnumerator().Canonicalize(m);return Chem.MolToInchiKey(m)[:14]
assert len(set(raw))==2 and len({official(s) for s in smiles})==1
with tempfile.TemporaryDirectory() as td:
 p=Path(td)
 pl.DataFrame({'molecule_id':['Q','Q'],'adduct':['[M+H]+','[M+Na]+'],'instrument_type':['fixture_A','fixture_B'],'collision_energy_ev':[[10.],[40.]]}).write_parquet(p/'test.parquet')
 pl.DataFrame({'molecule_id':['Q','Q'],'cand_key':raw,'cand_smiles':smiles}).write_parquet(p/'dump.parquet')
 result=subprocess.run([sys.executable,'retention_sidecar.py','--work',str(p),'--dump',str(p/'dump.parquet'),'--test',str(p/'test.parquet')],capture_output=True,text=True)
 assert result.returncode==0,result.stderr
 side=pl.read_parquet(p/'retention_sidecar.parquet')
 report={'status':'LIMITATIONS_REPRODUCED_SYNTHETIC_FIXTURE','input_adducts':2,'output_adducts':side['adduct'].n_unique(),
   'input_instruments':2,'output_instruments':side['instrument_type'].n_unique(),
   'collision_energy_retained':'collision_energy_ev' in side.columns,
   'labelled_metric_keys':side['metric_key'].n_unique(),'official_metric_identities':1,
   'source_smiles_preserved':side['original_smiles_when_available'].to_list()==smiles,
   'does_not_establish_actual_production_key_error':True,'gpu_used':False,'quality_measured':False,
   'source_sha256':{n:hashlib.file_digest(Path(n).open('rb'),'sha256').hexdigest() for n in ['retention_probe.py','retention_sidecar.py']}}
Path('retention_probe_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
