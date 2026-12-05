"""Offline interface fixtures, executed on Kaggle CPU; no model or live credentials."""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import types

started = time.perf_counter()
source = Path('private_kaggle_access.py').read_text()
tree = ast.parse(source)
definitions = ast.Module(body=[node for node in tree.body if isinstance(
    node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef))], type_ignores=[])
scope = dict(globals())
exec(compile(definitions, 'private_kaggle_access.py', 'exec'), scope)
checks = []


def check(name, condition):
    assert condition, name
    checks.append(name)


token = 'KGAT_' + 'x'*32  # Deliberately synthetic fixture, not a credential.
normalize = scope['normalized_private_token']
for name, value in [('raw', token), ('whitespace', ' '+token+'\n'),
                    ('quoted', '"'+token+'"'), ('assignment', 'KAGGLE_API_TOKEN='+token),
                    ('export', "export KAGGLE_API_TOKEN='"+token+"'")]:
    check('normalize_'+name, normalize(value) == token)
for index, value in enumerate((None, '', 'KAGGLE_API_TOKEN', 'not_a_token', token+'\nextra')):
    check('invalid_'+str(index), normalize(value) is None)

colab = types.ModuleType('google.colab')
def secrets(values):
    colab.userdata = types.SimpleNamespace(get=lambda name: values.get(name))
    sys.modules['google.colab'] = colab

os.environ.pop('KAGGLE_API_TOKEN', None)
secrets({'KAGGLE_API_TOKEN': 'invalid', 'kaggle': token})
check('invalid_primary_does_not_hide_valid_alias', scope['find_private_token']() == token)
secrets({'KAGGLE_API_TOKEN': 'invalid'})
check('invalid_token_returns_none', scope['find_private_token']() is None)
os.environ['KAGGLE_API_TOKEN'] = token
check('environment_fallback', scope['find_private_token']() == token)
os.environ.pop('KAGGLE_API_TOKEN')

with tempfile.TemporaryDirectory() as temporary:
    root = Path(temporary)
    package = root/'kaggle'/'api'
    package.mkdir(parents=True)
    (root/'kaggle'/'__init__.py').write_text('')
    (package/'__init__.py').write_text('')
    (package/'kaggle_api_extended.py').write_text('''
import os, types
class KaggleApi:
    def authenticate(self):
        mode = os.environ.get('CASMI_AUTH_FIXTURE')
        if mode == 'exit': raise SystemExit(1)
        if mode == 'nameerror': raise NameError('secret_should_not_be_echoed')
    def get_config_value(self, name):
        return 'other' if os.environ.get('CASMI_AUTH_FIXTURE') == 'wrong_account' else 'develuse'
    def kernels_status(self, **kwargs):
        # Actual SDK returns an object, not a dictionary.
        return types.SimpleNamespace(status=types.SimpleNamespace(name='COMPLETE'))
    def kernels_output(self, **kwargs):
        return None
''')
    os.environ['PYTHONPATH'] = str(root)
    control = scope['RemoteKaggleControl']()
    check('sdk_object_status_serializes', control.kernels_status('fixture/fixture')['status'] == 'COMPLETE')
    check('download_none_serializes', control.kernels_output('fixture/fixture') is None)
    for mode in ('exit', 'nameerror', 'wrong_account'):
        os.environ['CASMI_AUTH_FIXTURE'] = mode
        try:
            control.kernels_status('fixture/fixture')
        except RuntimeError as exc:
            check('controlled_failure_'+mode, 'secret_should_not_be_echoed' not in str(exc))
        else:
            raise AssertionError('SDK failure was incorrectly accepted')
    os.environ.pop('CASMI_AUTH_FIXTURE')
    os.environ.pop('PYTHONPATH')

    # The complete optional cell must let public tests continue without a token.
    for label, values in [('missing', {}), ('invalid', {'KAGGLE_API_TOKEN': 'invalid'})]:
        secrets(values)
        work = root/label
        work.mkdir()
        runtime = {**globals(), 'WORK': work}
        exec(compile(tree, 'private_kaggle_access.py', 'exec'), runtime)
        receipt = json.loads((work/'private_access_receipt.json').read_text())
        check(label+'_private_phase_explicit_not_run', not runtime['RUN_PRIVATE_TESTS'] and receipt['status'] == 'NOT RUN')

report = {
    'status': 'passed_offline_interface_fixtures', 'provider': 'Kaggle CPU',
    'tests': checks, 'count': len(checks), 'seconds': time.perf_counter()-started,
    'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
    'live_colab_authentication_tested': False, 'live_kaggle_authentication_tested': False,
    'chemical_accuracy_measured': False, 'gpu_used': False,
}
Path('private_access_smoke_report.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
