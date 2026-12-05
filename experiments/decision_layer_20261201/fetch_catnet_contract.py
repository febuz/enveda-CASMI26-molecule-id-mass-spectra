"""Recover the published own CatNet source contract remotely; never execute its training code."""
import ast,hashlib,json
from pathlib import Path
from kaggle.api.kaggle_api_extended import KaggleApi

assert str(Path.cwd()).startswith('/mnt/'),'Remote dependency recovery only'
base=Path('/mnt/pmem1/casmi26/research_ext/decision_20261201/dependencies');base.mkdir(parents=True,exist_ok=True)
api=KaggleApi();api.authenticate();api.kernels_pull('develuse/casmi26-spectrum-cat-classifier',str(base),metadata=True,quiet=True)
p=base/'casmi26-spectrum-cat-classifier.ipynb';nb=json.loads(p.read_text());selected=[]
for cell in nb['cells']:
    if cell['cell_type']!='code':continue
    source=''.join(cell['source'])
    try:tree=ast.parse(source)
    except SyntaxError:continue
    if any(isinstance(n,ast.FunctionDef) and n.name=='encode_rows'for n in tree.body):selected.append(source)
assert len(selected)==1,'Ambiguous or changed source layout'
source=selected[0];digest=hashlib.sha256(source.encode()).hexdigest()
assert digest=='70cbcf90a3fa8c8d07bf0a1a4102de51c587b7aecf368840afa350fbfb030720','Published source changed; review before reuse'
(base/'catnet_training_source.py').write_text(source)
receipt={'kernel':'develuse/casmi26-spectrum-cat-classifier','source_sha256':digest,'notebook_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'training_code_executed':False}
(base/'recovery.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
