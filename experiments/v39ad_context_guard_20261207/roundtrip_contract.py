"""Remote CPU regression against all six observed serialization edge cases."""
from pathlib import Path
import hashlib,json
import numpy as np
from rdkit import Chem,RDLogger
from rdkit.Chem import rdFingerprintGenerator
from rdkit.Chem.MolStandardize import rdMolStandardize
from metric_fingerprint import canonical_bits
assert not str(Path.cwd()).startswith('/Users/')
RDLogger.DisableLog('rdApp.*')
audit=json.loads(Path('roundtrip_audit.json').read_text())
assert audit['status']=='COMPLETE' and audit['rows']==522709 and audit['non_roundtrippable']==6
gen=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048,includeChirality=False)
for row in audit['examples']:
    b,reason=canonical_bits(row['source_smiles'],row['canonical_smiles'],row['metric_key'],gen)
    assert reason=='canonical_smiles_roundtrip_failed'
    assert int(b.sum())==row['direct_fp_bits'] and row['direct_key']==row['metric_key']
# A wrong mapping must fail instead of silently assigning a fingerprint.
try:
    canonical_bits('CCO','CCO','WRONG',gen)
    raise RuntimeError('accepted wrong metric')
except ValueError:
    pass
m=Chem.MolFromSmiles('CCO');key=Chem.MolToInchiKey(m)[:14]
b,reason=canonical_bits('CCO','CCO',key,gen)
assert reason is None and np.array_equal(b,gen.GetFingerprintAsNumPy(m))
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
report={'status':'PASS','edge_cases':6,'normal_fp_unchanged':True,'wrong_mapping_rejected':True,
        'gpu_used':False,'quality_measured':False,'audit_sha256':sha('roundtrip_audit.json'),
        'source_sha256':{p:sha(p) for p in ['roundtrip_contract.py','metric_fingerprint.py','quality_screen.py']}}
Path('roundtrip_contract_report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
