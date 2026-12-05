"""Refresh embedded worker sources without executing a model locally."""
from pathlib import Path
import argparse,ast,hashlib,json
ROOT=Path(__file__).parent
p=argparse.ArgumentParser();p.add_argument('--backend',choices=['synapse','sparkling','both'],default='both');a=p.parse_args()
for backend in ['synapse','sparkling'] if a.backend=='both' else [a.backend]:
    path=ROOT/'kaggle'/('casmi26-'+backend+'-polars-spark-test')/'notebook.ipynb'
    nb=json.loads(path.read_text())
    for cell in nb['cells']:
        if cell.get('cell_type')!='code':continue
        source=''.join(cell['source']);tree=ast.parse(source);lines=source.splitlines(True);edits=[]
        offset=lambda line,col:sum(len(x) for x in lines[:line-1])+col
        for n in ast.walk(tree):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='write_text' and isinstance(n.func.value,ast.BinOp) and isinstance(n.func.value.right,ast.Constant):
                name=n.func.value.right.value
                if name in ['spark_candidate_test.py','spark_runtime.py']:
                    v=n.args[0];edits.append((offset(v.lineno,v.col_offset),offset(v.end_lineno,v.end_col_offset),repr((ROOT/name).read_text())))
        for lo,hi,text in sorted(edits,reverse=True):source=source[:lo]+text+source[hi:]
        cell['source']=source.splitlines(True);cell['id']=hashlib.sha256(source.encode()).hexdigest()[:12]
    path.write_text(json.dumps(nb,indent=1))
    print(backend,'embedded sources refreshed')
