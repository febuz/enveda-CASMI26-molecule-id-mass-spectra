"""Remote-only allowlisted installed packages, without pandas or network installs."""
from pathlib import Path
import argparse
import importlib.util
import json
import os
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--worker', type=Path, required=True)
    parser.add_argument('--pinned', type=Path, required=True)
    parser.add_argument('--args-json', required=True)
    parser.add_argument('--extra-packages-json', default='[]')
    parser.add_argument('--timeout-seconds', type=int, default=1800)
    parser.add_argument('--gpu', action='store_true')
    args = parser.parse_args()
    assert Path('/kaggle/working').exists() or Path('/content').exists(), 'Remote only'
    root = args.worker.parent/'allowed_packages'
    root.mkdir(exist_ok=True)
    if args.pinned.exists():
        sys.path.insert(0, str(args.pinned))
    manifest = []
    packages = ['numpy', 'polars', '_polars_runtime_32', '_polars_runtime_64',
                '_polars_runtime_compat', 'pyarrow', 'rdkit', 'typing_extensions', 'packaging']
    packages.extend(json.loads(args.extra_packages_json))
    for name in packages:
        spec = importlib.util.find_spec(name)
        if spec is None:
            continue
        if spec.origin:
            origin = Path(spec.origin)
            source = origin.parent if spec.submodule_search_locations else origin
        elif spec.submodule_search_locations:
            source = Path(next(iter(spec.submodule_search_locations)))
        else:
            continue
        target = root/source.name
        if not target.exists():
            target.symlink_to(source, target_is_directory=source.is_dir())
        manifest.append({'module': name, 'source': str(source)})
        parent = source.parent
        stem = name.lstrip('_')
        stems={'PIL':['pillow','Pillow'],'yaml':['yaml','pyyaml','PyYAML']}.get(name,[stem])
        siblings=[p for prefix in stems for p in list(parent.glob(prefix+'*.dist-info'))+list(parent.glob(prefix+'.libs'))]
        for sibling in siblings:
            destination = root/sibling.name
            if not destination.exists():
                destination.symlink_to(sibling, target_is_directory=sibling.is_dir())
    assert not (root/'pandas').exists()
    (args.worker.parent/'runtime_manifest.json').write_text(json.dumps({
        'mode': 'python -S with allowlisted symlinks', 'packages': manifest,
        'pandas_included': False, 'network_install': False}, indent=2))
    environment = {**os.environ, 'PYTHONPATH': str(root), 'PYTHONNOUSERSITE': '1',
                   'POLARS_MAX_THREADS': '2', 'OMP_NUM_THREADS': '2',
                   'OPENBLAS_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1',
                   'NUMEXPR_NUM_THREADS': '1',
                   'CUDA_VISIBLE_DEVICES': os.environ.get('CUDA_VISIBLE_DEVICES', '0') if args.gpu else ''}
    subprocess.run([sys.executable, '-S', str(args.worker), *json.loads(args.args_json)],
                   check=True, timeout=args.timeout_seconds, env=environment)


if __name__ == '__main__':
    main()
