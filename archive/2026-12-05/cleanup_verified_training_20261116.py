"""Scoped deletion of obsolete CASMI artifacts after private Kaggle readback."""
from pathlib import Path
import datetime, hashlib, json, shutil, subprocess, zipfile

REPO = Path('/Users/develuse/Kaggle/CASMI/CASMI2026')
STAGE = Path('/private/tmp/casmi_training_archive_20261116')
READBACK = Path('/private/tmp/casmi_training_archive_readback_20261116')
ENV_MANIFEST = Path('/private/tmp/casmi_obsolete_training_environments.json')
manifest = json.loads((READBACK / 'inventory.json').read_text())
assert manifest == json.loads((STAGE / 'inventory.json').read_text())
for entry in manifest['files']:
    p = READBACK / entry['archive_name']
    assert p.stat().st_size == entry['bytes']
    assert hashlib.file_digest(p.open('rb'), 'sha256').hexdigest() == entry['sha256']

receipt = {
    'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'authorization': 'User requested cleanup of training-only local files; archive unique artifacts on Kaggle first.',
    'archive_dataset': 'develuse/casmi26-local-training-archive',
    'archive_version': 1, 'archive_private': True, 'archive_status': 'ready',
    'archive_readback': 'all four files match original SHA-256 and bytes',
    'free_bytes_before_scoped_deletion': shutil.disk_usage(REPO).free,
    'package_cache_cleanup': {'command': 'uv cache clean --force rdkit lightgbm polars polars-runtime-32 pyarrow torch',
                              'reported_removed': '2733 files (502.4MiB)',
                              'force_reason': 'Unrelated live multimail server holds the global cache lock; its declared dependencies contain none of the selected packages.'},
    'deleted_files': [], 'deleted_training_environments': [],
    'retained': ['source code', 'Git history', 'reports and receipts', 'active Kaggle CLI', 'credentials', 'unrelated accounting and mail projects'],
}

for folder in [REPO / 'reports/neural_cpu_sample', Path('/private/tmp/casmi_rebuild/reports/neural_cpu_sample'), STAGE, READBACK]:
    for entry in manifest['files']:
        if entry['archive_name'] == 'neural_report.json':
            continue  # Tiny, useful evidence remains beside the historical reports.
        p = folder / entry['archive_name']
        if not p.exists():
            continue
        assert not p.is_symlink() and p.is_file()
        actual = hashlib.file_digest(p.open('rb'), 'sha256').hexdigest()
        assert actual == entry['sha256'], f'Changed file retained: {p}'
        receipt['deleted_files'].append({'path': str(p), 'bytes': p.stat().st_size, 'sha256': actual,
                                         'recovery': receipt['archive_dataset'] + '/versions/1'})
        p.unlink()

partial = REPO / 'enveda-CASMI26-molecule-id-mass-spectra.zip'
if partial.exists():
    assert not partial.is_symlink() and partial.stat().st_size == 31457280
    assert not zipfile.is_zipfile(partial), 'Valid archive requires separate source verification'
    opened = subprocess.run(['lsof', str(partial)], capture_output=True, text=True)
    assert opened.returncode == 1 and not opened.stdout.strip(), 'Archive still open; retained'
    receipt['deleted_files'].append({'path': str(partial), 'bytes': partial.stat().st_size,
                                     'reason': 'Closed, truncated ZIP; original competition files remain on Kaggle'})
    partial.unlink()

processes = subprocess.run(['ps', '-axo', 'command'], capture_output=True, text=True, check=True).stdout
envs = json.loads(ENV_MANIFEST.read_text())
for entry in envs:
    p = Path(entry['path'])
    assert p.parent == Path('/Users/develuse/.cache/uv/archive-v0') and not p.is_symlink()
    assert str(p) not in processes, f'Environment active: {p}'
    if not p.exists():
        continue
    assert (p / 'pyvenv.cfg').is_file()
    assert any(x['Name'] == 'rdkit' for x in entry['packages'])
    entry['reason'] = 'Inactive cached CASMI chemistry/training environment; reinstallable from recorded package versions'
    receipt['deleted_training_environments'].append(entry)
    shutil.rmtree(p)

receipt['free_bytes_after_scoped_deletion'] = shutil.disk_usage(REPO).free
receipt['logical_file_entry_bytes_removed'] = sum(x['bytes'] for x in receipt['deleted_files'])
receipt['environment_logical_bytes_removed'] = sum(x['original_logical_bytes'] for x in receipt['deleted_training_environments'])
receipt['size_note'] = 'Logical sizes can count hard-linked copies more than once. Disk free bytes fluctuate with other macOS activity; no sum is presented as exact physical reclamation.'
out = REPO / 'reports/local_training_cleanup_2026-11-16.json'
out.write_text(json.dumps(receipt, indent=2))
(REPO / 'reports/local_training_archive_manifest_2026-11-16.json').write_text(json.dumps(manifest, indent=2))
print(json.dumps({k: receipt[k] for k in ['archive_dataset', 'archive_readback', 'logical_file_entry_bytes_removed',
                                        'environment_logical_bytes_removed', 'free_bytes_after_scoped_deletion']}, indent=2))
print('Receipt:', out)
