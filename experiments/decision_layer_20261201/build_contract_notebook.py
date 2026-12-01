"""Private Kaggle CPU execution of decision/cascade contracts, without datasets."""
import json
from pathlib import Path
root=Path(__file__).parent
names=['decision_layer.py','cascade.py','cli.py','test_decision.py','test_cascade.py','jev_adapter.py','test_jev.py','test_hardening.py']
setup='from pathlib import Path\n'
for name in names:setup+="Path('/kaggle/working/"+name+"').write_text("+repr((root/name).read_text())+")\n"
code="""import unittest,sys,json,time,hashlib
from pathlib import Path
sys.path.insert(0,'/kaggle/working')
start=time.monotonic()
suite=unittest.defaultTestLoader.discover('/kaggle/working',pattern='test_*.py')
r=unittest.TextTestRunner(verbosity=2).run(suite)
report={'status':'passed' if r.wasSuccessful() else 'failed','tests':r.testsRun,'failures':len(r.failures),'errors':len(r.errors),'seconds':time.monotonic()-start,'scope':'Kaggle CPU decision/cascade synthetic contracts; no molecular score or measured GPU saving','source_sha256':{n:hashlib.sha256(Path('/kaggle/working',n).read_bytes()).hexdigest() for n in ['decision_layer.py','cascade.py']}}
Path('/kaggle/working/decision_contract_report.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2));assert r.wasSuccessful()
"""
cells=[{'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s}for s in [setup,code]]
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3'}},'cells':cells}
out=root/'kaggle';out.mkdir(exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(nb,indent=2)+'\n')
(out/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-m8-decision-contracts','title':'CASMI26 M8 decision contracts','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_internet':False,'dataset_sources':[],'kernel_sources':[],'competition_sources':[]},indent=2)+'\n')
print(out)
