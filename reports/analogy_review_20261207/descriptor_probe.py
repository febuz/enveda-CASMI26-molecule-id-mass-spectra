"""Read-only synthetic probe of the chapter's actual descriptor definition."""
import ast,hashlib,json
from pathlib import Path
from rdkit import Chem,rdBase,RDLogger
from rdkit.Chem import Descriptors,rdMolDescriptors
RDLogger.DisableLog('rdApp.*')
p=Path('run_stereo_aprior_study.py');tree=ast.parse(p.read_text())
node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='stereo_stats')
exec(compile(ast.Module(body=[node],type_ignores=[]),'exact_stereo_stats','exec'))
rows=[]
for label,smi in [('carboxylic_acid','CC(=O)O'),('ester','CC(=O)OC'),('acetal','COC(OC)C'),('amine_no_nitro','CN')]:
 r=stereo_stats(smi);rows.append({'fixture':label,'smiles':smi,'acid_counter':r['vec'][6]*2,'named_nitro_counter':r['vec'][7]*5})
r={'rdkit':rdBase.rdkitVersion,'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'fixtures':rows,'model_quality_measured':False,'gpu_used':False}
Path('descriptor_probe.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
