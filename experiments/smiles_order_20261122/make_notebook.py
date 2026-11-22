"""Stage a private Kaggle CPU audit of traversal order, without labels."""

from pathlib import Path
import ast
import hashlib
import json

here = Path(__file__).resolve().parent
root = here.parents[1]
template = root / "experiments/audit_20261119/kaggle/casmi26-audit-v4-np-eval"
target = here / "kaggle/casmi26-smiles-order-audit"
target.mkdir(parents=True, exist_ok=True)
j = json.loads((template / "notebook.ipynb").read_text())
j["cells"][0]["source"] = [
    "# CASMI26 SMILES traversal audit\n",
    "Label-blind comparison of random and canonical graph traversals.\n",
]
source = (here / "audit.py").read_text()
ast.parse(source)
j["cells"][1]["source"].append(f"(PROJECT/'smiles_order_audit.py').write_text({source!r})\n")
j["cells"][1]["source"].append(
    "assert hashlib.sha256((PROJECT/'smiles_order_audit.py').read_bytes()).hexdigest()=="
    + repr(hashlib.sha256(source.encode()).hexdigest()) + "\n")
j["cells"][2]["source"] = [
    "TRAIN=next(INPUT.rglob('train.parquet'))\n",
    "args=['--train',str(TRAIN),'--out',str(OUT)]\n",
    "subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),"
    "'--worker',str(PROJECT/'smiles_order_audit.py'),'--pinned',str(PINNED),"
    "'--extra-packages-json','[\"scipy\"]','--timeout-seconds','1800',"
    "'--args-json',json.dumps(args)],check=True,timeout=2100)\n",
]
for cell in j["cells"]:
    if cell["cell_type"] == "code":
        ast.parse("".join(cell["source"]))
(target / "notebook.ipynb").write_text(json.dumps(j, indent=1))
m = json.loads((template / "kernel-metadata.json").read_text())
m["id"] = "develuse/casmi26-smiles-order-audit"
m["title"] = "casmi26 smiles order audit"
m["kernel_sources"] = ["develuse/casmi26-fragment-ablation-and-audit",
                       "develuse/casmi26-canonical-structure-cache"]
(target / "kernel-metadata.json").write_text(json.dumps(m, indent=2))
print(target)
