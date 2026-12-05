"""Build the matched V23a PubChem-off ablation (calibration probe, Claude 26-11).

Purpose: measure on the public LB what the X7/PCP300 PubChem channel contributes on the current stack. DEV (H1) predicted
+0.097 for PC150 vs E1 and about +0.016 for PCP300 vs PC150; the LB moved +0.007 (V10->V12) and +0.003 (V12->V14).
The only change from V23a v1 (nb 4ba2330c) is that the four PubChem arguments are dropped, so pc_window() never runs.
Inputs (kernel sources) stay identical, so source_policy and the zero-trust guard are unchanged; own-pubchem is mounted but unused.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "experiments/taxonomy_strategy_20261124/kaggle/casmi26-v23a-h2espec-pcp300-m1-w28"
NEW_SLUG = "casmi26-v23a-nopc-ablation"
TARGET = ROOT / f"experiments/taxonomy_strategy_20261124/kaggle/{NEW_SLUG}"
EXPECTED_SOURCE_SHA = "4ba2330cc0316ec6cff93325408acd05f850537da201bf21a42cc91af535f50f"
OLD_NAME, NEW_NAME = "'V23a-H2eSpec-PCP300-M1-w28'", "'V23a-noPC-ablation'"
PC_ARGS = ",\n      '--pubchem-layer',PCLD[0],'--pubchem-k','150','--pubchem-popw','0.3','--pubchem-k2','300']"


def replace_exact(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise AssertionError(f"expected exactly one occurrence: {old!r}")
    return text.replace(old, new)


def main() -> None:
    raw = (SOURCE / "notebook.ipynb").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == EXPECTED_SOURCE_SHA, "V23a source changed"
    nb = json.loads(raw)
    meta = json.loads((SOURCE / "kernel-metadata.json").read_text())
    driver_before = "".join(nb["cells"][1]["source"])

    nb["cells"][0]["source"] = ("# CASMI26 V23a-noPC ablation: V23a v1 with the PubChem (X7/PCP300) channel switched off\n\n"
        "Calibration probe (Claude, 26-11). Identical to V23a v1 (nb 4ba2330c) except that --pubchem-layer, --pubchem-k, "
        "--pubchem-popw and --pubchem-k2 are dropped, so no PubChem candidates enter the pool. Same inputs, same driver, "
        "same rankers, same M1 w=0.28. Read only as the paired difference with V23a (58933046).\n").splitlines(True)

    c2 = "".join(nb["cells"][2]["source"])
    c2 = replace_exact(c2, OLD_NAME, NEW_NAME)
    c2 = replace_exact(c2, "# Block 0: configuration and mode detection (V23a M1-w28: H2e_ens_spec + PCP300 + taxonomy, CPU offline)",
                       "# Block 0: configuration and mode detection (V23a-noPC ablation: H2e_ens_spec + taxonomy, PubChem off, CPU offline)")
    nb["cells"][2]["source"] = c2.splitlines(True)

    c3 = "".join(nb["cells"][3]["source"])
    c3 = replace_exact(c3, OLD_NAME, NEW_NAME)
    nb["cells"][3]["source"] = c3.splitlines(True)

    c5 = "".join(nb["cells"][5]["source"])
    c5 = replace_exact(c5, PC_ARGS, "]")
    c5 = replace_exact(c5, "'--parent-prior',str(PPF[0])]", "'--parent-prior',str(PPF[0])]\nassert '--pubchem-layer' not in args, 'ablation: PubChem must be off'")
    nb["cells"][5]["source"] = c5.splitlines(True)

    assert "".join(nb["cells"][1]["source"]) == driver_before, "embedded driver must be unchanged"
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            compile("".join(c["source"]), f"cell{i}", "exec") if i != 1 else None

    meta.update(id=f"develuse/{NEW_SLUG}", title=NEW_SLUG.replace("-", " "))
    assert not meta["enable_internet"] and not meta["enable_gpu"]
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / "notebook.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False))
    (TARGET / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
    print(TARGET, hashlib.sha256((TARGET / "notebook.ipynb").read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
