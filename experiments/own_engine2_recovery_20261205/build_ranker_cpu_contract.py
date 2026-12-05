"""Build the remote CPU-only end-to-end contract for issue #56.

This is a software contract, not a model-quality run: it creates a synthetic
prepared set, trains tiny own FPNet checkpoints, fits the preregistered
ranker, exercises real inference and fusion, and checks deterministic/error
paths. It never reads the competition train file and never submits.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def main() -> None:
    files: dict[str, str] = {}
    own = [
        HERE / "runtime_contract.py",
        HERE / "train.py",
        HERE / "ranker.py",
        HERE / "inference.py",
        HERE / "vendor/fpmodel.py",
        HERE / "vendor/NOTICE",
        HERE / "vendor/LICENSE-SOURCE",
        HERE / "tests_claude/test_ranker_inference.py",
    ]
    own += sorted((HERE / "recovered_prepare").glob("*"))
    for path in own:
        if path.is_file():
            files[str(path.relative_to(HERE))] = _read(path)
    external = {
        "engine2_overflow_hardening_20261205/tests/make_synth.py": EXP
        / "engine2_overflow_hardening_20261205/tests/make_synth.py",
        "campaign_20261117/numeric_contract.py": EXP / "campaign_20261117/numeric_contract.py",
        "engine_fusion_20261205/fusion_cell.py": EXP / "engine_fusion_20261205/fusion_cell.py",
    }
    for name, path in external.items():
        files[name] = _read(path)

    setup = r'''
import hashlib, importlib.util, json, pathlib, shutil, subprocess, sys, venv

src = pathlib.Path('/tmp/engine2_ranker_contract_source')
src.mkdir(exist_ok=True)
for name, text in FILES.items():
    p = src / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')

env = pathlib.Path('/tmp/engine2_ranker_contract_env')
venv.EnvBuilder(with_pip=False).create(env)
python = str(env / 'bin/python')
site = pathlib.Path(subprocess.check_output(
    [python, '-c', 'import site; print(site.getsitepackages()[0])'], text=True
).strip())
subprocess.run([
    sys.executable, '-m', 'pip', 'install', '-q', '--target', str(site),
    'numpy==2.2.6', 'polars==1.35.2', 'pyarrow==21.0.0',
    'rdkit==2026.03.3', 'scipy==1.15.3', 'lightgbm==4.6.0'
], check=True)

# Kaggle's preinstalled CPU torch is linked into the isolated interpreter; no
# wheel download or third-party checkpoint is used.
for package in [
    'torch', 'functorch', 'torchgen', 'triton', 'nvidia', 'filelock',
    'typing_extensions', 'sympy', 'mpmath', 'networkx', 'jinja2',
    'markupsafe', 'fsspec', 'packaging'
]:
    spec = importlib.util.find_spec(package)
    if spec is None:
        continue
    if spec.submodule_search_locations:
        locations = list(spec.submodule_search_locations)
        assert len(locations) == 1, (package, locations)
        target = pathlib.Path(locations[0])
        link = site / package
    else:
        target = pathlib.Path(spec.origin)
        link = site / target.name
    if not link.exists():
        link.symlink_to(target, target_is_directory=target.is_dir())

result = src / 'tests_claude' / 'engine2_ranker_contract_result.json'
    proc = subprocess.run(
        [python, str(src / 'tests_claude' / 'test_ranker_inference.py')],
        check=False, capture_output=True, text=True, timeout=1800
    )
    # Keep the child traceback in the Kaggle log; otherwise papermill only
    # reports CalledProcessError and the remote failure is not diagnosable.
    print(proc.stdout, flush=True)
    print(proc.stderr, file=sys.stderr, flush=True)
    result.write_text(proc.stdout + proc.stderr, encoding='utf-8')
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, proc.args)
hashes = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in FILES.items()}
pathlib.Path('/kaggle/working/engine2_ranker_source_hashes.json').write_text(
    json.dumps(hashes, indent=2), encoding='utf-8'
)
pathlib.Path('/kaggle/working/engine2_ranker_contract_result.json').write_text(
    proc.stdout, encoding='utf-8'
)
print('ENGINE2_RANKER_CONTRACT_FINISHED', flush=True)
'''

    slug = "casmi26-engine2-ranker-contract-20261205"
    out = HERE / "kaggle" / slug
    out.mkdir(parents=True, exist_ok=True)
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": "# Engine-2 ranker/inference CPU contract\nSynthetic data only; no competition train rows, external checkpoint, or submission.",
            },
            {
                "cell_type": "code",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": "FILES=" + repr(files) + "\n" + setup,
            },
        ],
    }
    (out / "notebook.ipynb").write_text(json.dumps(notebook, indent=1) + "\n", encoding="utf-8")
    (out / "kernel-metadata.json").write_text(
        json.dumps(
            {
                "id": "develuse/" + slug,
                "title": "CASMI26 Engine2 Ranker Contract 20261205",
                "code_file": "notebook.ipynb",
                "language": "python",
                "kernel_type": "notebook",
                "is_private": True,
                "enable_gpu": False,
                "enable_internet": True,
                "dataset_sources": [],
                "kernel_sources": [],
                "competition_sources": [],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    manifest = {
        "builder": "codex",
        "purpose": "remote CPU software contract only",
        "source_hashes": {name: hashlib.sha256(text.encode()).hexdigest() for name, text in files.items()},
        "notebook_sha256": hashlib.sha256((out / "notebook.ipynb").read_bytes()).hexdigest(),
        "synthetic_only": True,
        "gpu_training_launched": False,
        "official_submission": False,
        "expected_terminal_marker": "ENGINE2_RANKER_CONTRACT_FINISHED",
    }
    (out / "build_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"folder": str(out), "notebook_sha256": manifest["notebook_sha256"]}))


if __name__ == "__main__":
    main()
