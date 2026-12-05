"""Build the independent V6 own-asset R+fp+V4 Kaggle notebook.

The additional V4 library gate is the pre-tested robustness variant from the
21 November v4 audit.  It changes only the final scoring configuration; all
trained weights and input assets stay pinned to our own competition pipeline.
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

from experiments.final_notebook.make_final_notebook import main as make_base


ROOT = Path(__file__).resolve().parents[2]
SLUG = "casmi26-v6-own-robust-rfp"
FOLDER = ROOT / "experiments" / "final_notebook" / "kaggle" / SLUG


def build() -> None:
    make_base(SLUG, gpu=False, own_only=True, full_limit_commit=24)
    path = FOLDER / "notebook.ipynb"
    notebook = json.loads(path.read_text())
    source = "".join(notebook["cells"][3]["source"])
    old = "RANKER=RANKERS[0] if RANKERS else None"
    assert source.count(old) == 1
    new = """RANKER=RANKERS[0] if RANKERS else None
assert RANKER is not None, 'V6 requires our fitted R+fp ranker'
import shutil
v6_cfg=json.loads((RANKER/'final_config.json').read_text())
assert v6_cfg['winner']=='R+fp' and v6_cfg['ranker_subdir']=='Rplusfp'
RANKER_V6=PROJECT/'ranker_v6';shutil.copytree(RANKER,RANKER_V6)
v6_cfg['winner']='R+fp+V4'
v6_cfg['selected_on']='harness v4 NP DEV: robust runner-up, pre-recorded 2026-11-21'
(RANKER_V6/'final_config.json').write_text(json.dumps(v6_cfg,indent=1))
RANKER=RANKER_V6"""
    source = source.replace(old, new)
    ast.parse(source)
    notebook["cells"][3]["source"] = source.splitlines(True)
    notebook["cells"][0]["source"] = [
        "# CASMI26 V6: own R+fp ranker with V4 library gate\n",
        "\n",
        "The robustness variant was selected on NP DEV before this official run. "
        "No third-party prior or pretrained model is attached. "
        "The commit run checks 24 molecules through the full chain; "
        "the official rerun applies the full chain to the hidden test.\n",
    ]
    path.write_text(json.dumps(notebook, indent=1))
    metadata = json.loads((FOLDER / "kernel-metadata.json").read_text())
    assert all(x.startswith("develuse/") for x in metadata["dataset_sources"])
    assert all(x.startswith("develuse/") for x in metadata["kernel_sources"])
    assert metadata["enable_internet"] is False
    print(json.dumps({
        "notebook": str(path),
        "notebook_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "kernel": metadata["id"],
        "winner": "R+fp+V4",
        "dataset_sources": metadata["dataset_sources"],
        "kernel_sources": metadata["kernel_sources"],
    }, indent=2))


if __name__ == "__main__":
    build()
