"""Build a separate final-inference notebook with the C1-01 mass-anchor fix enabled."""
import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLUG = "casmi26-dapson-massguard-20261208"
BUILDER = ROOT / "experiments/final_notebook/make_final_notebook.py"
NOTEBOOK = ROOT / "experiments/final_notebook/kaggle" / SLUG / "notebook.ipynb"


def main():
    subprocess.run([sys.executable, str(BUILDER), SLUG, "--own-only"], cwd=ROOT, check=True)
    nb = json.loads(NOTEBOOK.read_text())
    run_cells = []
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        if "args=['--test'" not in source:
            continue
        marker = "'--full-limit',str(FULL_LIMIT)]"
        if source.count(marker) != 1:
            raise ValueError("Could not identify the unique generated driver argument list")
        source = source.replace(marker, "'--full-limit',str(FULL_LIMIT),'--instrument-mass-anchor']", 1)
        cell["source"] = source.splitlines(keepends=True)
        run_cells.append(cell)
    if len(run_cells) != 1:
        raise ValueError(f"Expected one final-driver cell, found {len(run_cells)}")
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            ast.parse("".join(cell["source"]))
    if "--instrument-mass-anchor" not in "".join(run_cells[0]["source"]):
        raise AssertionError("Mass-anchor flag missing from generated notebook")
    NOTEBOOK.write_text(json.dumps(nb, indent=1) + "\n")
    receipt = {
        "status": "built_not_executed",
        "slug": SLUG,
        "notebook": str(NOTEBOOK.relative_to(ROOT)),
        "notebook_sha256": hashlib.sha256(NOTEBOOK.read_bytes()).hexdigest(),
        "mass_anchor_enabled": True,
        "code_cells_ast_parsed": sum(c["cell_type"] == "code" for c in nb["cells"]),
        "kaggle_pushed": False,
        "kernel_run_started": False,
    }
    out = ROOT / "experiments/dapson_pool_repair_20261208/notebook_build_receipt.json"
    out.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
