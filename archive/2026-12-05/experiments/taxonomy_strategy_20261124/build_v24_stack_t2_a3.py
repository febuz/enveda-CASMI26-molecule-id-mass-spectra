"""Build the V24 stack candidate for slot 4 on 26-11 (owner decision, bus #456): Gemini's Micro A3 notebook plus zcode's T2.

Base: develuse/casmi26-v24-micro-a3-peakw v1 (nb cab58dab; V23a with log1p(n_peaks)-weighted spectrum averaging; review PASS #452).
Added, exactly as in zcode's V23a-T2 build (nb 3f64a0c6; review PASS #451): the t2_regen.py write line in cell 1 (sha a9ef4d54) and
'--t2-k 80' in the driver args. The A3 driver (casmi_final_v24_micro_a3.py = casmi_final_v22.py + 3 lines) has the same T2 block as V23.
Nothing else changes. Builder and submitter: Claude. Reviewer: a non-builder (zcode or Gemini).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
A3 = ROOT / "experiments/taxonomy_strategy_20261124/kaggle/casmi26-v24-micro-a3-peakw"
T2 = ROOT / "experiments/z4_t2_h2e_20261126/kaggle/casmi26-v23a-t2"
NEW_SLUG = "casmi26-v24-stack-t2-a3"
TARGET = ROOT / f"experiments/taxonomy_strategy_20261124/kaggle/{NEW_SLUG}"
SHA_A3 = "cab58dab3cd2e8b73f6f59c7807752ac225777e0791b593ae4b393d7092e11ac"
SHA_T2 = "3f64a0c675147e5ade3135fc162fee5cd6f560057af92a590ad75ec8c17eb1b7"
SHA_T2_REGEN = "a9ef4d5436c73917"
OLD_NAME, NEW_NAME = "'V24-MicroA3-PeakW-H2eSpec-PCP300-M1w28'", "'V24-Stack-T2-A3-H2eSpec-PCP300-M1w28'"


def replace_exact(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise AssertionError(f"expected exactly one occurrence: {old[:80]!r}")
    return text.replace(old, new)


def main() -> None:
    raw_a3, raw_t2 = (A3 / "notebook.ipynb").read_bytes(), (T2 / "notebook.ipynb").read_bytes()
    assert hashlib.sha256(raw_a3).hexdigest() == SHA_A3, "A3 source changed"
    assert hashlib.sha256(raw_t2).hexdigest() == SHA_T2, "V23a-T2 source changed"
    nb, t2nb = json.loads(raw_a3), json.loads(raw_t2)
    meta = json.loads((A3 / "kernel-metadata.json").read_text())

    t2_lines = [ln for ln in t2nb["cells"][1]["source"] if ln.startswith("(PROJECT/'t2_regen.py').write_text(")]
    assert len(t2_lines) == 1
    import ast
    code = ast.literal_eval(t2_lines[0][len("(PROJECT/'t2_regen.py').write_text("):].rstrip().rstrip(")"))
    assert hashlib.sha256(code.encode()).hexdigest()[:16] == SHA_T2_REGEN, "t2_regen.py differs"
    src1 = nb["cells"][1]["source"]
    idx = next(i for i, ln in enumerate(src1) if ln.startswith("(PROJECT/'casmi_final.py').write_text("))
    line = t2_lines[0] if t2_lines[0].endswith("\n") else t2_lines[0] + "\n"
    nb["cells"][1]["source"] = src1[:idx + 1] + [line] + src1[idx + 1:]

    nb["cells"][0]["source"] = ("# CASMI26 V24 stack: T2 (zcode) + Micro A3 peak weighting (Gemini) on V23a\n\n"
        "Owner decision 26-11 (bus #456): one combined candidate for slot 4. Base = Micro A3 notebook (cab58dab: V23a + log1p(n_peaks)-"
        "weighted spectrum averaging in fp_probabilities). Added exactly as in V23a-T2 (3f64a0c6): t2_regen.py embedded and --t2-k 80. "
        "Nothing else changed. Built and submitted by Claude.\n").splitlines(True)
    for ci in (2, 3):
        c = "".join(nb["cells"][ci]["source"])
        nb["cells"][ci]["source"] = replace_exact(c, OLD_NAME, NEW_NAME).splitlines(True)
    c5 = "".join(nb["cells"][5]["source"])
    c5 = replace_exact(c5, "'--pubchem-k2','300']", "'--pubchem-k2','300','--t2-k','80']")
    nb["cells"][5]["source"] = c5.splitlines(True)

    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code" and i != 1:
            compile("".join(c["source"]), f"cell{i}", "exec")
    meta.update(id=f"develuse/{NEW_SLUG}", title=NEW_SLUG.replace("-", " "))
    assert not meta["enable_internet"] and not meta["enable_gpu"]
    assert meta["kernel_sources"] == json.loads((T2 / "kernel-metadata.json").read_text())["kernel_sources"], "inputs must equal V23a-T2"
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / "notebook.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False))
    (TARGET / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
    print(TARGET, hashlib.sha256((TARGET / "notebook.ipynb").read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
