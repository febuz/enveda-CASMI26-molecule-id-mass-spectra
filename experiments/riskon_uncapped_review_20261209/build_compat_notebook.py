"""Build a hash-bound compatibility revision of the owner's uncapped RiskOn.

This changes only batched VT0 iteration. Ranking weights and policies are
preserved for controlled comparison; this is not approval for submission.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import pprint

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
expected='f7dcfac09120f59990ce21bb26f412d9703d373b698ae351ec37762aca90284b'
if hashlib.sha256(a.source.read_bytes()).hexdigest()!=expected:
    raise ValueError('Unexpected source notebook; review its lineage first')
here=Path(__file__).parent
nb=json.loads(a.source.read_text())
replaced=0
module_hashes={}
config=None
for i,cell in enumerate(nb['cells']):
    if cell['cell_type']!='code':continue
    source=''.join(cell['source'])
    tree=ast.parse(source)
    for node in tree.body:
        if not isinstance(node,ast.Assign):continue
        names=[t.id for t in node.targets if isinstance(t,ast.Name)]
        if 'CFG' in names:
            namespace={}
            exec(compile(ast.Module(body=[node],type_ignores=[]),'configuration','exec'),namespace)
            config=namespace['CFG']
        if names and names[0] in ('_BASE_MODULES','_MODULAR_LIBS'):
            modules=ast.literal_eval(node.value)
            if 'shared_matrix_runtime.py' in modules:
                for name in ['shared_matrix_runtime.py','polars_batch_compat.py']:
                    modules[name]=(here/name).read_text()
                lines=source.splitlines(keepends=True)
                source=''.join(lines[:node.lineno-1])+names[0]+' = '+pprint.pformat(modules,width=110,sort_dicts=False)+'\n'+''.join(lines[node.end_lineno:])
                replaced+=1
            for name,text in modules.items():
                compile(text,name,'exec')
                module_hashes[name]=hashlib.sha256(text.encode()).hexdigest()
    compile(source,f'cell_{i}','exec')
    cell.update(source=source.splitlines(keepends=True),execution_count=None,outputs=[])
if replaced!=1 or config is None:raise ValueError('Missing or duplicated module/config contract')
nb['cells'].insert(0,{'cell_type':'markdown','metadata':{},'source':[
 '# RiskOn uncapped — compatibiliteitsrevisie voor beoordeling\n',
 'Gebaseerd op het 5mart-auditpakket. Alleen de Polars-batchinterface is gewijzigd.\n',
 'Alle eerdere scorebeleiden zijn behouden. Geen gemeten scorewinst of verwachting boven 0,50.\n',
 'L2Lead behaalde officieel 0,179. De L2PC-route is daarom geen goedgekeurde inzending.\n']})
a.out.mkdir(parents=True,exist_ok=True)
target=a.out/'finalist-2-riskon-l2pc-uncapped-compat.ipynb'
target.write_text(json.dumps(nb,indent=1,ensure_ascii=False)+'\n')
record={'parent_sha256':expected,'notebook_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
 'modified_module_count':2,'module_sha256':module_hashes,'configuration_executed':True,
 'configuration':config,'score_policy_changed':False,'candidate_cap_added':False,
 'submission_ready':False,'expected_official_score':None,'official_score':None,
 'blockers':['Full live inference and timing unmeasured','L2 transfer failure official 0.179',
             'uncalibrated changes to popularity/neighbor/ranking policies in parent']}
(a.out/'build_manifest.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'notebook':str(target),'sha256':record['notebook_sha256'],'modules':len(module_hashes)}))
