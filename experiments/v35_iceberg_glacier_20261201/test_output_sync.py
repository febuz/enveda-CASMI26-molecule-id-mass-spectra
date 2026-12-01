"""Remote regression for the embedded V35 output transaction."""
import ast
import csv
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import rdkit
from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize

assert rdkit.__version__ == '2026.03.3'
RDLogger.DisableLog('rdApp.*')
template = Path(sys.argv[1])
text = template.read_text()
node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == '_promote')
function = ast.get_source_segment(text, node)
cases = []
with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    ns = {'WORK': work, '_csv': csv, 'os': os, 'json': json, 'hashlib': hashlib}
    exec(compile(function, 'actual_promote', 'exec'), ns)
    promote = ns['_promote']
    t = rdMolStandardize.TautomerEnumerator()
    keys = [Chem.MolToInchiKey(t.Canonicalize(Chem.MolFromSmiles(s)))[:14] for s in ('CCO', 'COC')]
    detail = {'molecule_id': 'm1', 'smiles': ['CCO', 'COC'], 'keys': keys, 'library_lock': True,
              'smiles60': ['CCO', 'COC'], 'keys60': keys, 'scores60': [2., 1.]}
    initial = {
        work/'submission.csv': b'molecule_id,smiles\nm1,CCO;COC\n',
        work/'molecule_detail.jsonl': (json.dumps(detail)+'\n').encode(),
        work/'submission_audit.json': json.dumps({'status': 'passed', 'submission_sha256': 'old', 'seconds': 10}).encode()
    }
    (work/'baseline_submission.csv').write_bytes(initial[work/'submission.csv'])
    for path, content in initial.items():
        path.write_bytes(content)
    rows = [{'molecule_id': 'm1', 'smiles': 'COC;CCO'}]
    promote(rows, 'ok')
    got = json.loads((work/'molecule_detail.jsonl').read_text())
    assert got['smiles'] == ['COC', 'CCO'] and got['keys'] == keys[::-1]
    assert got['smiles60'] == detail['smiles60'] and got['scores60'] == detail['scores60']
    assert got['library_lock'] is False
    audit = json.loads((work/'submission_audit.json').read_text())
    assert audit['submission_sha256'] == hashlib.sha256((work/'submission.csv').read_bytes()).hexdigest()
    assert audit['molecule_detail_sha256'] == hashlib.sha256((work/'molecule_detail.jsonl').read_bytes()).hexdigest()
    cases.append('reordered CSV, detail, metric keys and both hashes agree')
    current = {p: p.read_bytes() for p in initial}
    for bad, label in [
        ([{'molecule_id': 'wrong', 'smiles': 'COC;CCO'}], 'wrong IDs'),
        ([{'molecule_id': 'm1', 'smiles': 'invalid;CCO'}], 'invalid molecule'),
        ([{'molecule_id': 'm1', 'smiles': 'C[C@H](O)C(=O)O;C[C@@H](O)C(=O)O'}], 'metric duplicate'),
        ([{'molecule_id': 'm1', 'smiles': 'CCO;'}], 'empty candidate')
    ]:
        try:
            promote(bad, 'bad')
        except AssertionError:
            pass
        else:
            raise AssertionError('Expected rejection for '+label)
        assert all(p.read_bytes() == value for p, value in current.items())
        cases.append(label+' rejected before replacing outputs')
    for path, content in initial.items():
        path.write_bytes(content)
    actual_replace = os.replace
    calls = [0]
    def fail_second(source, target):
        calls[0] += 1
        if calls[0] == 2:
            raise OSError('injected interrupted artifact replacement')
        return actual_replace(source, target)
    try:
        with patch.object(os, 'replace', side_effect=fail_second):
            promote(rows, 'interrupt')
    except OSError:
        pass
    else:
        raise AssertionError('Expected injected write failure')
    assert all(p.read_bytes() == value for p, value in initial.items())
    cases.append('interrupted replacement restores all three original files')
    promote(rows, 'retry')
    current = {p: p.read_bytes() for p in initial}
    promote(rows, 'repeat')
    assert all(p.read_bytes() == value for p, value in current.items())
    cases.append('retry and repeated application preserve consistent output')
print(json.dumps({'rdkit': rdkit.__version__, 'passed': len(cases), 'cases': cases}, indent=2))
