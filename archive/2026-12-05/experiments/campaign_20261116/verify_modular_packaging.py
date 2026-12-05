"""Source/file-integrity preflight only. Never executes models or data tests."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import tracking


def main():
    names = ['make_account_modules.py', 'make_account_index.py', 'make_shared_colab.py',
             'modular_core_tests.py', 'modular_spark_tests.py', 'chemistry_contract_adapter.py',
             'transformer_gpu_validation.py', 'recover_transformer_receipts.py',
             'verify_modular_packaging.py']
    for name in names:
        ast.parse((BASE / name).read_text(), filename=name)
    notebooks = sorted((ROOT / 'notebooks/account_modules').glob('*.ipynb'))
    notebooks += [ROOT / 'notebooks/casmi26_shared_colab_gpu_transformer.ipynb']
    code_cells = 0
    for path in notebooks:
        nb = json.loads(path.read_text())
        for cell in nb['cells']:
            if cell['cell_type'] == 'code':
                ast.parse(''.join(cell['source']), filename=path.name)
                assert cell['execution_count'] is None and not cell['outputs']
                code_cells += 1
        if '00_Index' not in path.name:
            assert nb['metadata']['accelerator'] == 'GPU'
            assert nb['metadata']['colab']['gpuType'] == 'T4'
    local = json.loads((BASE / 'account_module_manifest.json').read_text())
    drive = json.loads((ROOT / 'reports/campaign_20261116/account_notebooks_drive.json').read_text())
    assert len(drive['notebooks']) == 10
    for row in drive['notebooks']:
        assert row['sha256_readback_verified']
        assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest() == row['sha256']
        source = next(item for item in local if item['module'] == row['module'])
        assert source['sha256'] == row['sha256'] and source['account'] == row['account']
    assert [r['account'] for r in local if r['module'] in ['09', '10']] == ['develusey@gmail.com'] * 2
    report = {'checked_at': datetime.now(timezone.utc).isoformat(),
              'status': 'passed_source_preflight_only', 'python_files': len(names),
              'notebooks': len(notebooks), 'code_cells_parsed': code_cells,
              'account_files_sha_verified': 10, 'colab_execution': False,
              'model_or_data_test_run_locally': False}
    (ROOT / 'reports/campaign_20261116/modular_source_preflight.json').write_text(json.dumps(report, indent=2))
    digest = hashlib.sha256()
    for path in sorted([BASE / name for name in names] + notebooks):
        digest.update(str(path.relative_to(ROOT)).encode())
        digest.update(path.read_bytes())
    tracking.record({'version': '2026-11-16.colab.modular.accounts.v1',
                     'status': 'prepared_drive_readback_verified_not_executed',
                     'code_sha256': tracking.code_hash(), 'experiment_source_sha256': digest.hexdigest(),
                     'model': 'ten T4 account modules and shared Colab transformer validation',
                     'local_tested': False, 'kaggle_tested': False, 'colab_tested': False,
                     'validation_protocol': 'source AST checks and raw Drive SHA-256 readback; no new module runtime execution',
                     'notebook_index_id': '1tx7k84YnvCSltcm1jRaKVpjyBpv1gNm1',
                     'drive_account': 'develusey@gmail.com', 'account_count': 8, 'module_count': 10,
                     'notes': 'Modules 04/09/10 assigned to develusey. Existing Kaggle model results separate; CPU stages within T4 hosts explicit; MIST/GLACIER not run. No score or medal claim.'})
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
