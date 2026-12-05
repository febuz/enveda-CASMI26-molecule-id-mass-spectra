"""Static notebook/source parity and dataframe policy; never imports ML code."""
from pathlib import Path
import ast,hashlib,json
ROOT=Path(__file__).parent
PROJECT=ROOT.parents[1]
FILES=['dreams_adapter.py','gpu_stress_worker.py','gpu_stress_controller.py','public_gpu_fixture.py',
       'spark_candidate_test.py','spark_runtime.py','external_spark_evaluation.py']
BLOCKED={'toPandas','to_pandas','pandas_udf','applyInPandas','mapInPandas'}
def sha(text):return hashlib.sha256(text.encode()).hexdigest()
def check(source,name):
    tree=ast.parse(source)
    for n in ast.walk(tree):
        assert not (isinstance(n,ast.Import) and any(v.name.split('.')[0]=='pandas' for v in n.names)),name
        assert not (isinstance(n,ast.ImportFrom) and (n.module or '').split('.')[0]=='pandas'),name
        assert not (isinstance(n,ast.Attribute) and n.attr in BLOCKED),name
    return tree
def main():
    expected={name:sha((ROOT/name).read_text()) for name in FILES}
    for name in FILES:check((ROOT/name).read_text(),name)
    results={}
    for filename,names in [
        ('casmi26_advanced_ml_gpu_pyspark_polars.ipynb',FILES[:-1]),
        ('casmi26_external_spark_ensemble_validation.ipynb',['spark_runtime.py','external_spark_evaluation.py'])]:
        nb=json.loads((PROJECT/'notebooks'/filename).read_text());embedded={}
        for c in nb['cells']:
            if c['cell_type']!='code':continue
            for n in ast.walk(check(''.join(c['source']),filename)):
                if not (isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='write_text'
                        and isinstance(n.func.value,ast.BinOp) and isinstance(n.func.value.right,ast.Constant)):continue
                name=n.func.value.right.value
                if name in names:
                    source=ast.literal_eval(n.args[0]);check(source,name);embedded[name]=sha(source)
        assert embedded=={name:expected[name] for name in names},'Embedded source drift: '+filename
        results[filename]=embedded
    report={'status':'passed_static_only','worker_sha256':expected,'notebooks':results,
            'models_executed_locally':False,'gpu_executed':False}
    (PROJECT/'reports/advanced_ml_20261116/notebook_source_parity.json').write_text(json.dumps(report,indent=2))
    print('Source parity and pandas-free AST checks passed for both remote notebooks. No model executed.')
if __name__=='__main__':main()
