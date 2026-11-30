"""Build V31 from the fixed V27g notebook with complete runtime source validation."""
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
SLUG = "casmi26-v31-spectral-router"
OUT = HERE / "kaggle" / SLUG
OLD = "V27g-V27f-R3A2Rankers"
LABEL = "V31-V27g-SpectralRouter"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Ambiguous patch " + old[:100])
    return source.replace(old, new)


def main():
    original = (BASE / "notebook.ipynb").read_bytes()
    if (
        sha(original)
        != "760665551bdc263d0f9a22fbc882b407aafd234e88115f66cd6b0a432cde57ac"
    ):
        raise ValueError("Expected fixed V27g v3 baseline")
    nb = copy.deepcopy(json.loads(original))
    meta = json.loads((BASE / "kernel-metadata.json").read_text())
    refs = (
        meta["dataset_sources"]
        + meta["kernel_sources"]
        + ["competition:" + s for s in meta["competition_sources"]]
    )
    cell = "".join(nb["cells"][4]["source"])
    tree = ast.parse(cell)
    call = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "validate_sources"
    )
    cell = once(cell, ast.get_source_segment(cell, call.args[0]), repr(refs))
    nb["cells"][4]["source"] = cell.splitlines(True)
    # Extract the embedded driver as data, then replace its source literal.
    cell = "".join(nb["cells"][1]["source"])
    literals = [
        n.value
        for n in ast.walk(ast.parse(cell))
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
    ]
    driver = next(
        s
        for s in literals
        if "def main(" in s and "library_lock" in s and "--e5-weights" in s
    )
    new = driver
    new = once(
        new,
        "    ap.add_argument('--h2e-ranker-dir',",
        "    ap.add_argument('--v31-original',type=Path)\n    ap.add_argument('--h2e-ranker-dir',",
    )
    new = once(
        new,
        "                        if a.bio5_w > 0.0 and (bio5_m1_km or bio5_m2_sc or bio5_m3_sc):",
        "                        from v31_router import original_score, alpha_from_similarity\n"
        "                        _alpha31=alpha_from_similarity(np.max(dm))\n"
        "                        _original31=original_score(panel,a.v31_original,pop)\n"
        "                        _scores31=[]\n"
        "                        for _base31 in (score,_original31):\n"
        "                            score=_base31\n"
        "                            if a.bio5_w > 0.0 and (bio5_m1_km or bio5_m2_sc or bio5_m3_sc):",
    )
    start = new.index("                            _ord = np.argsort(-score")
    end = new.index(
        "                    else:\n                        score = final_score", start
    )
    # The existing M1 block now belongs to the two-score loop.
    block = new[start:end]
    new = (
        new[:start]
        + "".join(
            "    " + line if line.strip() else line for line in block.splitlines(True)
        )
        + (
            "                            _scores31.append(score)\n"
            "                        score=_alpha31*_scores31[0]+(1-_alpha31)*_scores31[1]\n"
        )
        + new[end:]
    )
    compile(new, "casmi_final.py", "exec")
    cell = once(cell, repr(driver), repr(new))
    helper = (HERE / "router.py").read_text()
    cell += "\n(PROJECT/'v31_router.py').write_text(" + repr(helper) + ")\n"
    nb["cells"][1]["source"] = cell.splitlines(True)
    cell = "".join(nb["cells"][3]["source"])
    cell += """
V31_ORIGINAL=PROJECT/'v31_original'
V31_ORIGINAL.mkdir(exist_ok=True)
for component,marker,tag in [('prod','final_config.json','casmi26-audit-v4-analysis'),('h2e','h2e_report.json','casmi26-h2e-rkfix'),('r4','h2g_regularized_report.json','casmi26-h2g-regularized-ranker')]:
    target=next(p.parent for p in INPUT.rglob(marker) if tag in str(p))
    (V31_ORIGINAL/component).symlink_to(target,target_is_directory=True)
"""
    nb["cells"][3]["source"] = cell.splitlines(True)
    cell = "".join(nb["cells"][5]["source"])
    cell = once(
        cell,
        "t=time.time()",
        "args+=['--v31-original',str(V31_ORIGINAL)]\nt=time.time()",
    )
    cell = once(cell, sha(driver.encode()), sha(new.encode()))
    # Include the new helper in the existing source manifest.
    cell = once(
        cell,
        '"casmi_final.py":',
        f'"v31_router.py": "{sha(helper.encode())}", "casmi_final.py":',
    )
    nb["cells"][5]["source"] = cell.splitlines(True)
    for c in nb["cells"]:
        c["source"] = "".join(c["source"]).replace(OLD, LABEL).splitlines(True)
        if c["cell_type"] == "code":
            compile("".join(c["source"]), "cell", "exec")
    meta.update(
        id="develuse/" + SLUG,
        title="CASMI26 V31 Spectral Router",
        is_private=True,
        enable_internet=False,
        enable_gpu=False,
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "notebook.ipynb").write_text(
        json.dumps(nb, indent=1, ensure_ascii=False) + "\n"
    )
    (OUT / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    registry = json.loads((BASE / "source_registry.json").read_text())
    regpath = OUT / "source_registry.json"
    regpath.write_text(json.dumps(registry, indent=1) + "\n")
    sys.path.insert(0, str(ROOT / "experiments/final_notebook"))
    from source_policy import validate_sources
    from submission_policy_snapshot import validate_snapshot_policy

    policy = validate_sources(refs, registry)
    snap = validate_snapshot_policy(OUT / "notebook.ipynb", refs, registry, policy)
    assert snap["matches_logged_snapshot"] and snap["reachable_approvals_unchanged"]
    manifest = {
        "candidate": LABEL,
        "builder": "codex",
        "kernel_slug": SLUG,
        "notebook_sha256": sha((OUT / "notebook.ipynb").read_bytes()),
        "registry_sha256": sha(regpath.read_bytes()),
        "registry_path": str(regpath.relative_to(ROOT)),
        "source_policy": policy["source_policy"],
        "base_notebook_sha256": sha(original),
        "driver_sha256": sha(new.encode()),
        "router_sha256": sha(helper.encode()),
    }
    (OUT / "build_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
