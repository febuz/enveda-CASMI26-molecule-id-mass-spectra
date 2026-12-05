"""Build the synthetic-only Kaggle CPU registry contract test, no datasets."""
import json
from pathlib import Path
base=Path(__file__).resolve().parent
sources={n:(base/n).read_text() for n in ('registry.py','test_registry.py')}
code='from pathlib import Path\nimport subprocess,sys,json\n'
for name,source in sources.items():code+=f"Path('/kaggle/working/{name}').write_text({source!r})\n"
code+="run=subprocess.run([sys.executable,'-m','unittest','-v','test_registry'],cwd='/kaggle/working',capture_output=True,text=True)\nprint(run.stdout,run.stderr)\nPath('/kaggle/working/contract_result.json').write_text(json.dumps({'passed':run.returncode==0,'tests':14,'stdout':run.stdout,'stderr':run.stderr}))\nassert run.returncode==0\n"
n=json.loads((base/'kaggle/notebook.ipynb').read_text());n['cells'][0]['source']=code.splitlines(keepends=True)
(base/'kaggle/notebook.ipynb').write_text(json.dumps(n,indent=1))
