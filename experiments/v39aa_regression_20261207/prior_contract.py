"""Remote CPU evidence: training/inference CSI skew and corrected loader."""
from pathlib import Path
import json,hashlib,tempfile
import numpy as np
from fixed_prior import load_fixed_prior
assert not str(Path.cwd()).startswith('/Users/')
b=Path('/media/knight2/claude-data/knight1')
p=b/'joint_matrix_20261206/e5full/fixed_bit_prior.npy'
file_sha=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
pi=np.load(p,allow_pickle=False);vector_sha=hashlib.sha256(pi.tobytes()).hexdigest()
production=json.loads((b/'arm_deploy_20261206/v39aa_v2_out/submission_audit.json').read_text())['csi_prior']
training=json.loads((b/'joint_matrix_20261206/e5full/preparation.json').read_text())['prior']
assert file_sha==training['sha256']
assert np.array_equal(load_fixed_prior(p,file_sha,vector_sha),pi)
rejected=[]
for f,v in [('wrong_file',vector_sha), (file_sha,'wrong_vector')]:
    try:
        load_fixed_prior(p,f,v);raise RuntimeError('accepted wrong hash')
    except ValueError:rejected.append(True)
assert len(rejected)==2
report={'status':'PASS','training_file_sha256':file_sha,'training_vector_sha256':vector_sha,
        'production_vector_sha256':production['prior_vector_sha256'],
        'prior_vector_different':vector_sha!=production['prior_vector_sha256'],
        'training_selected_smiles_sha256':training['selected_smiles_sha256'],
        'production_selected_smiles_sha256':production['selected_smiles_sha256'],
        'training_eligible':training['eligible'],'production_eligible':production['eligible_unique_smiles'],
        'loader_exact_numeric_match':True,'rejects_wrong_hash':True,'gpu_used':False,'quality_measured':False,
        'fixed_prior_source_sha256':hashlib.file_digest(Path('fixed_prior.py').open('rb'),'sha256').hexdigest(),
        'limitation':'Different feature computation is verified; score loss attributable to it is not measured.'}
Path('prior_contract_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
