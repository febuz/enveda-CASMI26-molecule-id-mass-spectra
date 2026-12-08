"""Remote CPU positive integration: CSV really changes; source strings survive."""
import csv
import json
import sys
import tempfile
from pathlib import Path
sys.modules['pandas'] = None
import polars as pl
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
import mass_guard as mg

assert not str(Path.cwd()).startswith('/Users/')
with tempfile.TemporaryDirectory() as td:
    root=Path(td);w=root/'working';w.mkdir()
    d=root/'input/competitions/enveda-CASMI26-molecule-id-mass-spectra';d.mkdir(parents=True)
    mass=rdMolDescriptors.CalcExactMolWt(Chem.MolFromSmiles('CCO'))
    pl.DataFrame({'molecule_id':['q1','q2'],'adduct':['[M+H]+','unknown'],'precursor_mz':[mass+mg.PROTON,300.]}).write_parquet(d/'test.parquet')
    original='molecule_id,smiles\nq1,CCCCCCCC;CCO;[N+](C)(C)(C)C\nq2,N[C@@H](C)C(=O)O;N[C@H](C)C(=O)O\n'
    (w/'submission.csv').write_text(original)
    report=mg.run(w,root/'input')
    rows=list(csv.DictReader((w/'submission.csv').open()))
    checks={'actual_csv_reordered':rows[0]['smiles']=='CCO;[N+](C)(C)(C)C;CCCCCCCC',
            'stereo_strings_noop_for_unknown_query':rows[1]['smiles']=='N[C@@H](C)C(=O)O;N[C@H](C)C(=O)O',
            'incoming_bytes_backed_up':(w/'submission.pre_massguard.csv').read_text()==original,
            'applied_change_hash':report['input_sha256']!=report['output_sha256'],
            'counted_change':report['changed_lists']==report['top1_changed']==1,
            'zero_removed':report['candidate_strings_removed']==0}
    result={'checks':checks,'passed':all(checks.values()),'fixture':'synthetic positive application; no quality labels',
            'code_sha256':mg.sha(mg.__file__),'quality_measured':False,'gpu_used':False}
    Path('positive_apply_report.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2));assert result['passed']
