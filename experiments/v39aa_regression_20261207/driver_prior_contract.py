"""Execute the actual generated driver branch with the frozen training prior."""
import ast,hashlib,json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
assert not str(Path.cwd()).startswith('/Users/')
p=Path('casmi_final_fixed_prior.py');source=p.read_text()
build=json.loads(p.with_suffix('.build.json').read_text())
assert hashlib.sha256(source.encode()).hexdigest()==build['output_sha256']
tree=ast.parse(source)
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
branches=[n for n in ast.walk(main) if isinstance(n,ast.If) and isinstance(n.test,ast.Compare)
          and isinstance(n.test.left,ast.Attribute) and n.test.left.attr=='csi_logodds_blend']
assert len(branches)==1
code=compile(ast.fix_missing_locations(ast.Module(body=branches,type_ignores=[])),str(p),'exec')
contract=json.loads(Path('prior_contract_report.json').read_text())
prior=Path('/media/knight2/claude-data/knight1/joint_matrix_20261206/e5full/fixed_bit_prior.npy')
a=SimpleNamespace(csi_logodds_blend=.5,csi_fixed_prior=prior,
                  csi_fixed_prior_sha256=contract['training_file_sha256'],
                  csi_fixed_prior_vector_sha256=contract['training_vector_sha256'])
ns={'a':a,'np':np,'log':lambda **kwargs:None}
exec(code,ns)
pi=np.load(prior,allow_pickle=False)
assert np.array_equal(ns['csi_log_pi'],np.log(pi))
assert np.array_equal(ns['csi_log_1mpi'],np.log(1-pi))
assert ns['csi_prior_audit']['status']=='loaded_fixed_training_prior'
a.csi_fixed_prior=None
try:
    exec(code,{'a':a,'np':np,'log':lambda **kwargs:None})
    raise RuntimeError('driver silently recomputed missing training prior')
except ValueError:pass
report={'status':'PASS','actual_driver_branch_executed':True,'exact_log_prior_match':True,
        'driver_rejects_missing_training_prior':True,'driver_sha256':build['output_sha256'],
        'gpu_used':False,'quality_measured':False,
        'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
Path('driver_prior_contract_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
