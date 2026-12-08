"""Publish validated private packages, then request exact-byte Kaggle CPU readback.

No competition submission, GPU allocation or public dataset creation.
"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from production import *


def publish_production(args):
    root = Path(args.root)
    release = root / 'release_v1'
    lock = (root / 'publisher.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    deadline = time.monotonic() + args.wait_hours * 3600
    while not (release / 'READY.json').exists():
        status_path = root / 'pipeline_status.json'
        if status_path.exists() and json.loads(status_path.read_text()).get('stage') == 'failed':
            raise RuntimeError('Production failed; refusing publication')
        if time.monotonic() > deadline:
            raise TimeoutError('No validated production release before deadline')
        time.sleep(30)
    manifest = json.loads((release / 'manifest.json').read_text())
    ready = json.loads((release / 'READY.json').read_text())
    if production_digest(release / 'manifest.json') != ready['manifest_sha256']:
        raise ValueError('Validated manifest changed')
    packs = {name: [] for name in ('m2', 'm3', 'm4', 'control')}
    for table, descriptors in manifest['tables'].items():
        domain = SPEC['tables'][table]['domain'].lower()
        pack = domain if domain in packs else 'control'
        packs[pack].extend(descriptors)
    packs['control'].extend(manifest['files'])
    slugs = []
    for pack, descriptors in packs.items():
        slug = 'develuse/casmi26-' + pack + '-stereo-production-20261208'
        slugs.append(slug)
        path = root / 'kaggle_packages' / pack
        path.mkdir(parents=True, exist_ok=True)
        files = []
        for descriptor in descriptors:
            source = release / descriptor['path']
            if production_digest(source) != descriptor['sha256']:
                raise ValueError('Publication input changed')
            name = descriptor['path'].replace('/', '__')
            dest = path / name
            if not dest.exists():
                os.link(source, dest)
            files.append(dict(relative_path=descriptor['path'], packaged_path=name, sha256=descriptor['sha256']))
        package = dict(package=pack, dataset=slug, expected_initial_version=1,
            manifest_sha256=ready['manifest_sha256'], files=files,
            release_scope=manifest['production_scope'], dependencies=([] if pack == 'control' else
                ['develuse/casmi26-control-stereo-production-20261208'] +
                ([] if pack == 'm2' else ['develuse/casmi26-m2-stereo-production-20261208'])))
        production_json(path / 'package_manifest.json', package)
        (path / 'release_manifest.json').write_bytes((release / 'manifest.json').read_bytes())
        production_json(path / 'production_report.json', json.loads((release / 'production_report.json').read_text()))
        production_json(path / 'dataset-metadata.json', dict(id=slug,
            title='CASMI26 ' + pack.upper() + ' Stereo Production 20261208',
            licenses=[dict(name='CC0-1.0')], isPrivate=True,
            description='Private source-bound production. See package_manifest.json and production_report.json. '
                        'COCONUT November2026 CC0; PubChem original structural records with original CID/source attribution. '
                        'Restored FROM SAME ORIGINAL CID; unknown stereo remains unknown. No official score claim.'))
        receipt = root / ('upload_receipt_' + pack + '.json')
        if not receipt.exists():
            result = subprocess.run(['kaggle', 'datasets', 'create', '-p', str(path), '--keep-tabular'],
                                    capture_output=True, text=True)
            production_json(root / ('upload_' + pack + '.json'), dict(returncode=result.returncode,
                stdout=result.stdout, stderr=result.stderr, dataset=slug))
            result.check_returncode()
            # Receipt outside the package avoids adding an unbound extra data file
            # on a later retry; dataset creation is never silently versioned.
            production_json(receipt, dict(dataset=slug, version=1, visibility='private_CLI_default',
                package_manifest_sha256=production_digest(path / 'package_manifest.json')))
        ready_deadline = time.monotonic() + 1800
        while True:
            state = subprocess.run(['kaggle', 'datasets', 'status', slug], check=True, capture_output=True, text=True)
            if state.stdout.strip().lower() == 'ready':
                break
            if time.monotonic() > ready_deadline:
                raise TimeoutError('Kaggle dataset processing: ' + slug)
            time.sleep(30)
    # A separate CPU job reconstructs the logical bundle from Kaggle INPUT bytes.
    # It runs every checksum, PK, FK and fingerprint check again; no training.
    sources = {str(Path('data_production_v1_20261208') / name): (HERE / name).read_text()
               for name in ('production.py', 'validate_release.py')}
    sources.update({str(Path('data_model_v1_20261207') / name):
                    (HERE.parent / 'data_model_v1_20261207' / name).read_text() for name in ('validate.py', 'schema.json')})
    code = '''import os,subprocess,sys,venv,json,hashlib,shutil
from pathlib import Path
sources=__SOURCES__
for name,text in sources.items():
    p=Path('/kaggle/working/experiments')/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
root=Path('/tmp/casmi_reconstructed');root.mkdir()
packages=list(Path('/kaggle/input').rglob('package_manifest.json'))
assert len(packages)==4, 'Expected exactly M2/M3/M4/control packages'
release_hashes=set();seen=set()
for p in packages:
    spec=json.loads(p.read_text());release_hashes.add(spec['manifest_sha256'])
    for f in spec['files']:
        assert f['relative_path'] not in seen;seen.add(f['relative_path'])
        src=p.parent/f['packaged_path']
        with src.open('rb') as h:assert hashlib.file_digest(h,'sha256').hexdigest()==f['sha256']
        target=root/f['relative_path'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,target)
    data=(p.parent/'release_manifest.json').read_bytes()
    assert hashlib.sha256(data).hexdigest()==spec['manifest_sha256']
    (root/'manifest.json').write_bytes(data)
assert len(release_hashes)==1
venv.EnvBuilder(with_pip=False).create('/tmp/casmi_release_env')
python='/tmp/casmi_release_env/bin/python'
subprocess.run([sys.executable,'-m','pip','--python',python,'install','--quiet',
               'rdkit==2026.03.3','polars==1.36.1','pyarrow==22.0.0','numpy==2.2.6'],check=True)
env={**os.environ,'POLARS_MAX_THREADS':'2','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1'}
subprocess.run([python,'/kaggle/working/experiments/data_production_v1_20261208/validate_release.py',
                '--root',str(root)],env=env,check=True)
report=json.loads((root/'validation_report.json').read_text())
report.update(platform='Kaggle CPU independent input-byte readback', packages=4, packaged_files=len(seen))
Path('/kaggle/working/dataset_readback.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
'''.replace('__SOURCES__', repr(sources))
    kernel = root / 'kaggle_readback'
    kernel.mkdir(exist_ok=True)
    production_json(kernel / 'notebook.ipynb', dict(nbformat=4, nbformat_minor=5,
        metadata={'kernelspec': dict(display_name='Python 3', language='python', name='python3')},
        cells=[dict(cell_type='code', id='production-input-byte-readback', metadata={}, execution_count=None,
                    outputs=[], source=code.splitlines(True))]))
    production_json(kernel / 'kernel-metadata.json', dict(id='develuse/casmi26-stereo-production-readback',
        title='CASMI26 Stereo Production Readback', code_file='notebook.ipynb', language='python', kernel_type='notebook',
        is_private=True, enable_gpu=False, enable_internet=True, dataset_sources=slugs, competition_sources=[], kernel_sources=[]))
    result = subprocess.run(['kaggle', 'kernels', 'push', '-p', str(kernel)], capture_output=True, text=True)
    production_json(root / 'kaggle_readback_push.json', dict(returncode=result.returncode, stdout=result.stdout,
        stderr=result.stderr, datasets=slugs, manifest_sha256=ready['manifest_sha256']))
    result.check_returncode()


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--root', required=True)
    p.add_argument('--wait-hours', type=float, default=9)
    publish_production(p.parse_args())
