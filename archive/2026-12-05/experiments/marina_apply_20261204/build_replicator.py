"""Generate the CPU replication notebook from exactly the executed scripts."""
import ast,json
from pathlib import Path
base=Path(__file__).resolve().parent;root=base.parents[1]
code="from pathlib import Path\nimport subprocess,sys\nroot=Path('/content/marina/src');root.mkdir(parents=True,exist_ok=True)\n"
sources={name:(base/name).read_text() for name in ('prepare_asset.py','marina_score.py','pipeline.py','apply_and_archive.py','PROTOCOL.rst')}
sources['bootstrap.py']=(root/'experiments/crossencoder_isomers_20261203/bootstrap.py').read_text()
for name,text in sources.items():code+='(root/'+repr(name)+').write_text('+repr(text)+')\n'
ast.parse(code)
notebook={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':[
 {'cell_type':'markdown','id':'marina_source_terms','metadata':{},'source':[
 '# MARINA-DB source replication (CPU only)\n',
 'Tong et al.; Zenodo23467495, DOI10.5281/zenodo.23467495. Data CC BY-NC4.0; retain attribution/non-commercial terms.\n',
 'Original raw input archive is downloaded, hash checked, then MS/MS indexed. Standard Kaggle credentials must already be configured in the private runtime for the pinned baseline output and private archive. No credentials in this notebook.\n',
 'The scripts below are the executed source for issue55. No MARINA checkpoint, NMR training, or GPU is used.\n']},
 {'cell_type':'code','id':'marina_replication_source','metadata':{},'outputs':[],'execution_count':None,'source':code.splitlines(keepends=True)},
 {'cell_type':'code','id':'marina_cpu_build_apply_archive','metadata':{},'outputs':[],'execution_count':None,'source':["subprocess.run([sys.executable,str(root/'pipeline.py')],check=True,timeout=10800)\n"]}]}
(base/'prepare_marina.ipynb').write_text(json.dumps(notebook,indent=1)+'\n')
print('CPU replicator source generated; no model/data execution')
