"""Add 64 independent competition TRAIN structures for simulation, without their spectra."""
import hashlib
import json
from pathlib import Path
import polars as pl
from rdkit import Chem,RDLogger
from rdkit.Chem import rdMolDescriptors,rdFingerprintGenerator
from rdkit.Chem.MolStandardize import rdMolStandardize

ROOT=Path('/mnt/pmem1/casmi26')
OUT=ROOT/'runs/post_glacier/data'
records=[json.loads(line) for line in (OUT/'queries.jsonl').read_text().splitlines()]
excluded={r['metric_key'] for r in records}
source_keys={r['source_key'] for r in records}
manifest=pl.read_parquet(ROOT/'runs/r3/r3_manifest.parquet')
keys=manifest.filter(pl.col('cohort')=='R3TRAIN')['key'].to_list()
keys=sorted(set(keys)-source_keys,key=lambda x:hashlib.sha256((x+'extra-simulation-v1').encode()).hexdigest())[:256]
table=pl.scan_parquet('/home/knight2/casmi26/data/train.parquet').filter(pl.col('inchikey14').is_in(keys)).select('inchikey14','normalized_smiles').unique().collect()
RDLogger.DisableLog('rdApp.*');taut=rdMolStandardize.TautomerEnumerator()
fp=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=256)
extra=[]
bykey={r['inchikey14']:r['normalized_smiles'] for r in table.iter_rows(named=True)}
for source_key in keys:
 if source_key not in bykey:continue
 mol=Chem.MolFromSmiles(bykey[source_key])
 if mol is None:continue
 Chem.RemoveStereochemistry(mol);mol=taut.Canonicalize(mol)
 full_key=Chem.MolToInchiKey(mol,options='-W5')
 if not full_key or len(full_key)!=27:continue
 key=full_key[:14]
 if key in excluded:continue
 excluded.add(key)
 extra.append({'metric_key':key,'source_key':source_key,'cohort':'R3EXTRA','truth_smiles':Chem.MolToSmiles(mol,isomericSmiles=False),'truth_fp':fp.GetFingerprintAsNumPy(mol).tolist(),'formula':rdMolDescriptors.CalcMolFormula(mol),'mass':rdMolDescriptors.CalcExactMolWt(mol),'provenance':'additional competition TRAIN structures; observed spectra not supplied'})
 if len(extra)==64:break
(OUT/'extra.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in extra))
(OUT/'extra.manifest.json').write_text(json.dumps({'identities':len(extra),'canonical_overlap_with_pilot':0,'source':'competition R3TRAIN, separate structures','queries_sha256':hashlib.sha256((OUT/'queries.jsonl').read_bytes()).hexdigest(),'extra_sha256':hashlib.sha256((OUT/'extra.jsonl').read_bytes()).hexdigest()},indent=2))
print('extra_training_structures',len(extra),flush=True)
