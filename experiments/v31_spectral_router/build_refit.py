"""Build the A2 recalibrated V31 candidate only after its development gate passes."""
import ast
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BASE = (
    ROOT / "experiments/v27g_v27f_r3a2_20261130/kaggle/casmi26-v27g-v27f-r3a2-rankers"
)
OUT = HERE / "kaggle/casmi26-v31-v27g-a2-recalibrated"
LABEL = "V31-V27g-A2-Recalibrated"


def replace_one(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Ambiguous notebook change")
    return source.replace(old, new)


def main():
    report = json.loads(
        (ROOT / "reports/v31_spectral_router/refit_report.json").read_text()
    )
    if (report["d_lb"] <= 0 or report["lo90"] <= 0) and "--diagnostic" not in sys.argv:
        raise ValueError("Cross-fitted development gate did not pass")
    raw = (BASE / "notebook.ipynb").read_bytes()
    if (
        hashlib.sha256(raw).hexdigest()
        != "760665551bdc263d0f9a22fbc882b407aafd234e88115f66cd6b0a432cde57ac"
    ):
        raise ValueError("Unexpected V27g source")
    nb = copy.deepcopy(json.loads(raw))
    meta = json.loads((BASE / "kernel-metadata.json").read_text())
    refs = (
        meta["dataset_sources"]
        + meta["kernel_sources"]
        + ["competition:" + s for s in meta["competition_sources"]]
    )
    source = "".join(nb["cells"][4]["source"])
    call = next(
        n
        for n in ast.walk(ast.parse(source))
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "validate_sources"
    )
    source = replace_one(
        source, ast.get_source_segment(source, call.args[0]), repr(refs)
    )
    nb["cells"][4]["source"] = source.splitlines(True)
    w = report["fit_on_all"]["weights"]
    source = "".join(nb["cells"][5]["source"])
    source = replace_one(
        source,
        "'--e5-weights','0.25,0.10,0.15,0.0,0.25'",
        "'--e5-weights',"
        + repr(",".join(str(w[k]) for k in ("P", "B", "S", "R4b", "R4s"))),
    )
    source = replace_one(
        source, "'--bio5-w','0.42'", "'--bio5-w'," + repr(str(w["m1"]))
    )
    if w["pop"] != 0.15:
        asset_cell = "".join(nb["cells"][3]["source"])
        asset_cell += (
            "\nimport shutil\n"
            "_v31_ranker=PROJECT/'v31_ranker'\n"
            "shutil.copytree(RANKER,_v31_ranker,dirs_exist_ok=True)\n"
            "RANKER=_v31_ranker\n"
            "_v31_config=RANKER/'final_config.json'\n"
            "_v31_cfg=json.loads(_v31_config.read_text())\n"
            f"_v31_cfg['w_pop']={w['pop']!r}\n"
            "_v31_config.write_text(json.dumps(_v31_cfg))\n"
        )
        nb["cells"][3]["source"] = asset_cell.splitlines(True)
    nb["cells"][5]["source"] = source.splitlines(True)
    for cell in nb["cells"]:
        cell["source"] = (
            "".join(cell["source"])
            .replace("V27g-V27f-R3A2Rankers", LABEL)
            .splitlines(True)
        )
        if cell["cell_type"] == "code":
            compile("".join(cell["source"]), "cell", "exec")
    OUT.mkdir(parents=True, exist_ok=True)
    metadata_id = "develuse/casmi26-v31-a2-recalibrated"
    meta.update(
        id=metadata_id,
        title="CASMI26 V31 A2 Recalibrated",
        is_private=True,
        enable_internet=False,
        enable_gpu=False,
    )
    (OUT / "notebook.ipynb").write_text(
        json.dumps(nb, indent=1, ensure_ascii=False) + "\n"
    )
    (OUT / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    registry = json.loads((BASE / "source_registry.json").read_text())
    rp = OUT / "source_registry.json"
    rp.write_text(json.dumps(registry, indent=1) + "\n")
    sys.path.insert(0, str(ROOT / "experiments/final_notebook"))
    from source_policy import validate_sources
    from submission_policy_snapshot import validate_snapshot_policy

    p = validate_sources(refs, registry)
    audit = validate_snapshot_policy(OUT / "notebook.ipynb", refs, registry, p)
    assert audit["matches_logged_snapshot"] and audit["reachable_approvals_unchanged"]

    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    manifest = {
        "candidate": LABEL,
        "builder": "codex",
        "kernel_slug": "casmi26-v31-a2-recalibrated",
        "notebook_sha256": sha(OUT / "notebook.ipynb"),
        "registry_sha256": sha(rp),
        "registry_path": str(rp.relative_to(ROOT)),
        "source_policy": p["source_policy"],
        "weights": w,
        "diagnostic_owner_authorized": "--diagnostic" in sys.argv,
        "validation_gate_passed": report["d_lb"] > 0 and report["lo90"] > 0,
        "development_report_sha256": sha(
            ROOT / "reports/v31_spectral_router/refit_report.json"
        ),
    }
    (OUT / "build_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
