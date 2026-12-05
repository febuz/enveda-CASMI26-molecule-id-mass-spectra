"""Stage a private Kaggle CPU scorecard run from already frozen panel outputs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = HERE / "kaggle/casmi26-paired-scorecard-v1"
TARGET.mkdir(parents=True, exist_ok=True)
source = (HERE / "paired_scorecard.py").read_text()
source_hash = hashlib.sha256(source.encode()).hexdigest()
cells = [
    {"cell_type": "markdown", "metadata": {}, "source": [
        "# CASMI26 paired scorecard\n",
        "Frozen NP development replay only. This notebook verifies paired metrics, "
        "robustness and exact input alignment. It has no test labels and makes no "
        "leaderboard or independent generalization claim.\n"]},
    {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
     "source": ["from pathlib import Path\nimport subprocess, sys, json, hashlib\n",
                f"SOURCE = {source!r}\n",
                f"assert hashlib.sha256(SOURCE.encode()).hexdigest() == '{source_hash}'\n",
                "script = Path('/kaggle/working/paired_scorecard.py')\n"
                "script.write_text(SOURCE)\n"
                "matches = list(Path('/kaggle/input').rglob('per_identity.parquet'))\n"
                "assert len(matches) == 1, matches\n"
                "for baseline, candidate in [('v4','v5'),('v5','v5b')]:\n"
                "    subprocess.run([sys.executable,str(script),'--input',str(matches[0]),"
                "'--baseline',baseline,'--candidate',candidate,'--out',"
                "f'/kaggle/working/scorecard_{baseline}_{candidate}.json'],check=True)\n"
                "for p in sorted(Path('/kaggle/working').glob('scorecard_*.json')):\n"
                "    r=json.loads(p.read_text())\n"
                "    print(p.name, r['identities'], r['robustness'])\n"]},
]
notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3",
                                                        "language": "python", "name": "python3"}},
            "nbformat": 4, "nbformat_minor": 5}
(TARGET / "notebook.ipynb").write_text(json.dumps(notebook, indent=2))
metadata = {
    "id": "develuse/casmi26-paired-scorecard-v1",
    "title": "CASMI26 paired scorecard v1",
    "code_file": "notebook.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": False,
    "enable_tpu": False,
    "enable_internet": False,
    "dataset_sources": [],
    "competition_sources": [],
    "kernel_sources": ["develuse/casmi26-prior-np-replay"],
}
(TARGET / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2))
print(TARGET)
