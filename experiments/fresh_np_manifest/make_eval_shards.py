"""Stage four fixed, private Kaggle CPU DEV shards from the v4 engine."""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEMPLATE = ROOT / "experiments/audit_20261119/kaggle/casmi26-audit-v4-np-eval"
worker = (HERE / "harness_fresh.py").read_text()
ast.parse(worker)
worker_sha = hashlib.sha256(worker.encode()).hexdigest()

for shard in range(4):
    slug = f"casmi26-fresh-np-dev-shard-{shard}"
    target = HERE / "kaggle" / slug
    target.mkdir(parents=True, exist_ok=True)
    nb = json.loads((TEMPLATE / "notebook.ipynb").read_text())
    nb["cells"][0]["source"] = [
        f"# CASMI26 fresh NP development shard {shard}/4\n",
        "Frozen 1,000-identity metadata manifest; 200 CONFIRM identities remain closed. "
        "Exploratory candidate panels only.\n",
    ]
    setup = nb["cells"][1]["source"]
    matches = [i for i, line in enumerate(setup)
               if line.startswith("(PROJECT/'harness_v4.py').write_text(")]
    assert len(matches) == 1
    setup[matches[0]] = f"(PROJECT/'harness_v4.py').write_text({worker!r})\n"
    setup.append(f"assert hashlib.sha256((PROJECT/'harness_v4.py').read_bytes()).hexdigest()=='{worker_sha}'\n")
    run = nb["cells"][2]["source"]
    run.insert(0, "import os\n")
    run.insert(1, "matches=list(INPUT.rglob('fresh_np_manifest.parquet'))\n")
    run.insert(2, "assert len(matches)==1, matches\n")
    run.insert(3, "os.environ['CASMI_FRESH_MANIFEST']=str(matches[0])\n")
    run.insert(4, f"os.environ['CASMI_FRESH_SHARD']='{shard}'\n")
    run[:] = [line.replace("'--budget','39000'", "'--budget','30000'")
              .replace("'--timeout-seconds','41000'", "'--timeout-seconds','31000'")
              .replace("timeout=41300", "timeout=31300") for line in run]
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            ast.parse("".join(cell["source"]))
    (target / "notebook.ipynb").write_text(json.dumps(nb, indent=1))
    meta = json.loads((TEMPLATE / "kernel-metadata.json").read_text())
    meta["id"] = "develuse/" + slug
    meta["title"] = "casmi26 fresh np dev shard " + str(shard)
    meta["kernel_sources"].append("develuse/casmi26-fresh-np-manifest")
    (target / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
    print(target)
