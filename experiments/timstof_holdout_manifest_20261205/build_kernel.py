"""Build the Kaggle CPU evidence kernel for issue #11, step 1.

Embeds verify_train_rows.py verbatim in a one-cell notebook, one source line per
string literal, so the executed source can be checked against git by SHA-256
(same contract as the other evidence kernels). Usage: python3 build_kernel.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLUG = "casmi26-timstof-manifest-verify-20261205"


def main() -> None:
    worker = (HERE / "verify_train_rows.py").read_text()
    freezer = (HERE / "freeze_manifest.py").read_text()
    lines = worker.split("\n")
    freeze_lines = freezer.split("\n")
    assert lines[-1] == "", "worker must end with a newline"
    head = ["import hashlib, subprocess, sys\n", "from pathlib import Path\n",
            'worker = Path("/kaggle/working/verify_train_rows.py")\n', "worker.write_text(\n"]
    body = ["    " + repr(line + "\n") + "\n" for line in lines[:-1]]
    tail = [")\n", 'freezer = Path("/kaggle/working/freeze_manifest.py")\n', "freezer.write_text(\n"]
    freeze_body = ["    " + repr(line + "\n") + "\n" for line in freeze_lines[:-1]]
    tail += [")\n", 'print("freezer_sha256", hashlib.sha256(freezer.read_bytes()).hexdigest())\n',
             'manifest = next(Path("/kaggle/input").rglob("validation_manifest.parquet"))\n',
             'frozen = Path("/kaggle/working/frozen_manifest")\n',
             'run_freeze = subprocess.run([sys.executable, str(freezer), "--parquet", str(manifest), "--out", str(frozen)], capture_output=True, text=True)\n',
             'print(run_freeze.stdout[-4000:])\n', 'print(run_freeze.stderr[-4000:])\n', 'print("freeze_returncode", run_freeze.returncode)\n',
             'assert run_freeze.returncode == 0\n', 'print("worker_sha256", hashlib.sha256(worker.read_bytes()).hexdigest())\n',
            "result = subprocess.run([sys.executable, str(worker)], capture_output=True, text=True)\n",
            "print(result.stdout[-4000:])\n", "print(result.stderr[-4000:])\n", 'print("returncode", result.returncode)\n']
    source = head + body + tail[:3] + freeze_body + tail[3:]
    # prove the cell rebuilds the worker byte for byte before anything is written
    embedded = "".join(source).split("worker.write_text(", 1)[1].split(")\n", 1)[0]
    rebuilt = eval("(\n" + "\n".join(line.strip() for line in embedded.split("\n")) + "\n)")
    assert rebuilt == worker, "embedded source does not rebuild the worker"

    out = HERE / "kaggle" / SLUG
    out.mkdir(parents=True, exist_ok=True)
    notebook = {"cells": [{"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": source}],
                "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
                "nbformat": 4, "nbformat_minor": 5}
    (out / "notebook.ipynb").write_text(json.dumps(notebook, indent=1) + "\n")
    meta = {"id": "develuse/" + SLUG, "title": "casmi26 timstof manifest verify 20261205", "code_file": "notebook.ipynb",
            "language": "python", "kernel_type": "notebook", "is_private": True, "enable_gpu": False, "enable_internet": False,
            "dataset_sources": ["develuse/casmi26-ensemble-assets"],
            "competition_sources": ["enveda-CASMI26-molecule-id-mass-spectra"], "kernel_sources": []}
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    manifest = {"built_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "issue": 11, "kernel": meta["id"],
                "worker_sha256": hashlib.sha256((HERE / "verify_train_rows.py").read_bytes()).hexdigest(),
                "notebook_sha256": hashlib.sha256((out / "notebook.ipynb").read_bytes()).hexdigest(),
                "kernel_metadata_sha256": hashlib.sha256((out / "kernel-metadata.json").read_bytes()).hexdigest(),
                "platform": "Kaggle CPU, internet off, no GPU, no model",
                "inputs": meta["dataset_sources"] + meta["competition_sources"]}
    (HERE / "build_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
