#!/usr/bin/env python3
"""Build a finalist notebook without L2_tims (PREREG_V39CH_V39CI_NOL2.md; owner 10-12-2026).

Exact-once, anchor-based edits on a scored finalist notebook (Safe-PopW v1 9c38a842 / RiskOn-RC9-10 v1 81655c48):
  1. CFG: candidate label; finalize weight 'ev_dual_neural': 0.26 -> 0.0.
  2. Stage 8b: the L2_tims scorer cell becomes a stub that only logs the removal (no scorer, no l2tims_score.parquet).
  3. Stage 9: the neural hub cell becomes a stub; ev_dual_neural is never created, so the cross-library peel
     consensus takes its built-in e5_unbiased fallback (shared_matrix_runtime) and finalize skips the channel.
  4. Stage 10: the '+ 0.26 * CTX.candidates["ev_dual_neural"]' term leaves the pre-BIO5 composite.
  5. Markdown of stages 8b and 9 and the title cell get a one-line removal note.
Every other cell stays byte-identical (embedded modules, datasets, source registry). Fails on a missing or repeated
anchor. Writes the notebook, kernel-metadata.json, source_registry.json, build_manifest.json and a build receipt.
With --cpu the kernel metadata asks for a Kaggle CPU session (enable_gpu false, machine_shape "None").
No pandas.

Usage: nol2_build.py --notebook BASE.ipynb --expect-sha PREFIX --label LABEL --kernel develuse/SLUG \
                     --meta BASE_kernel-metadata.json --registry BASE_source_registry.json --out-dir DIR \
                     --base-kernel develuse/BASE --base-version 1 [--cpu]
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path

PREREG = "experiments/weaklinks_20261210/PREREG_V39CH_V39CI_NOL2.md"
NOTE = "> **{label}: L2_tims verwijderd (eigenaar 10-12-2026).** Deze stap draait niet meer; zie `" + PREREG + "`.\n\n"
STUB_8B = '''# Stage 8b — L2_tims removed (owner 10-12-2026, PREREG_V39CH_V39CI_NOL2.md): no scorer run, no l2tims_score.parquet.
CTX.stage_timings["8b_l2tims_gpu_scorer"] = 0.0
print(json.dumps({"stage": "8b_l2tims_gpu_scorer", "status": "REMOVED_OWNER_10_12_L2", "seconds": 0.0}))
'''
STUB_9 = '''# Stage 9 — neural hub removed with L2_tims (owner 10-12-2026, PREREG_V39CH_V39CI_NOL2.md).
# ev_dual_neural is never created: the cross-library peel consensus falls back to e5_unbiased and finalize skips it.
if "ev_dual_neural" in CTX.candidates.columns:
    CTX.candidates = CTX.candidates.drop("ev_dual_neural")
CTX.stage_timings["9_multi_neural_hub"] = 0.0
print(json.dumps({"stage": "9_multi_neural_hub", "policy": CFG["policy_profile"], "joined_parquets": [], "hook": {"active_channels": [], "status": "REMOVED_OWNER_10_12_L2"}}))
'''
L2_TERM = '    + 0.26 * CTX.candidates["ev_dual_neural"].to_numpy()\n'


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def once(s: str, old: str, new: str, what: str) -> str:
    assert s.count(old) == 1, f"{what}: anchor found {s.count(old)}x"
    return s.replace(old, new)


def main():
    ap = argparse.ArgumentParser()
    for n in ("notebook", "meta", "registry", "out-dir"):
        ap.add_argument("--" + n, type=Path, required=True)
    for n in ("expect-sha", "label", "kernel", "base-kernel"):
        ap.add_argument("--" + n, required=True)
    ap.add_argument("--base-version", type=int, required=True)
    ap.add_argument("--cpu", action="store_true", help="Kaggle CPU kernel (enable_gpu false, machine_shape None), as lane1 V39cf/cg")
    a = ap.parse_args()

    raw = a.notebook.read_bytes()
    base_sha = sha(raw)
    assert base_sha.startswith(a.expect_sha), f"base sha {base_sha[:16]} != {a.expect_sha}"
    nb, base = json.loads(raw.decode("utf-8")), json.loads(raw.decode("utf-8"))
    cells = nb["cells"]
    src = lambda i: "".join(cells[i]["source"])
    put = lambda i, s: cells[i].__setitem__("source", s.splitlines(keepends=True))

    def find(kind, anchor):
        hits = [i for i, c in enumerate(cells) if c["cell_type"] == kind and anchor in "".join(c["source"])]
        assert len(hits) == 1, f"{kind} anchor {anchor!r}: {hits}"
        return hits[0]

    rc = {"base_notebook_sha256": base_sha, "label": a.label, "kernel": a.kernel, "edits": {}}

    # 1. CFG
    ic = find("code", "CFG = {'candidate':")
    s = src(ic)
    old_label = s[s.index("CFG = {'candidate':"):].split(",", 1)[0]
    s = once(s, old_label, f"CFG = {{'candidate': {a.label!r}", "CFG label")
    s = once(s, "'ev_dual_neural': 0.26,", "'ev_dual_neural': 0.0,", "CFG ev_dual_neural weight")
    compile(s, "cfg", "exec")
    put(ic, s)
    cfg = ast.literal_eval(s[s.index("CFG = ") + 6: s.index("\n\nPROJECT")])
    rc["edits"]["cfg"] = {"cell": ic, "old_label": old_label, "ev_dual_neural": [0.26, 0.0]}

    # 2. Stage 8b
    i8 = find("code", "l2tims_stage.score_candidates(")
    put(i8, STUB_8B); compile(STUB_8B, "8b", "exec")
    rc["edits"]["stage_8b"] = {"cell": i8, "old_sha256": sha("".join(base["cells"][i8]["source"]).encode())}

    # 3. Stage 9
    i9 = find("code", "CTX.apply_dual_neural_and_extlib_hook(")
    put(i9, STUB_9); compile(STUB_9, "9", "exec")
    rc["edits"]["stage_9"] = {"cell": i9, "old_sha256": sha("".join(base["cells"][i9]["source"]).encode())}

    # 4. Stage 10 pre-BIO5 composite
    i10 = find("code", 'CTX.add_evidence_channel("score_pre_bio5"')
    s = once(src(i10), L2_TERM, "", "pre-BIO5 L2 term")
    compile(s, "10", "exec"); put(i10, s)
    rc["edits"]["stage_10"] = {"cell": i10, "removed_line": L2_TERM.strip()}

    # 5. Markdown notes (8b, 9, title)
    note = NOTE.format(label=a.label)
    md = []
    for anchor in ("l2tims_stage.py", "neurale scorers"):
        hits = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown" and anchor in "".join(c["source"])]
        assert len(hits) == 1, f"markdown anchor {anchor!r}: {hits}"
        put(hits[0], note + src(hits[0])); md.append(hits[0])
    assert cells[0]["cell_type"] == "markdown"
    put(0, f"# {a.label}\n\n{a.label} = {a.base_kernel} v{a.base_version} zonder L2_tims (eigenaar 10-12-2026, `{PREREG}`).\n\n" + src(0))
    md.append(0)
    rc["edits"]["markdown"] = sorted(md)

    # Invariants: only the edited cells differ; no live L2 reference left in code cells outside the module dicts.
    changed = [i for i, (c0, c1) in enumerate(zip(base["cells"], cells)) if c0 != c1]
    assert len(base["cells"]) == len(cells) and changed == sorted({ic, i8, i9, i10, *md}), changed
    for i, c in enumerate(cells):
        t = "".join(c["source"])
        if c["cell_type"] != "code" or "_BASE_MODULES = {" in t or "_MODULAR_LIBS" in t:
            continue
        assert "l2tims_stage" not in t, f"cell {i} still runs l2tims_stage"
        assert 'CTX.candidates["ev_dual_neural"]' not in t, f"cell {i} still reads ev_dual_neural"
    rc["changed_cells"] = changed

    a.out_dir.mkdir(parents=True, exist_ok=True)
    slug = a.kernel.split("/", 1)[1]
    nb_path = a.out_dir / f"{slug}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    nb_sha = sha(nb_path.read_bytes())

    meta = json.loads(a.meta.read_text())
    meta.pop("id_no", None)
    meta.update({"id": a.kernel, "title": a.label, "code_file": nb_path.name})
    if a.cpu:   # GPU quota spent until 12-12; the notebook is device-agnostic once Stage 8b is gone
        meta.update({"enable_gpu": False, "machine_shape": "None"})
    (a.out_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")

    reg = json.loads(a.registry.read_text())
    emb_cell = find("code", "source_registry = {")
    emb = ast.literal_eval(src(emb_cell).splitlines()[0].split("=", 1)[1].strip())
    assert {k: v for k, v in reg.items() if k != "_policy_profile"} == emb, "registry file differs from the embedded registry"
    reg["_policy_profile"] = {"allow_precomputed_vt0": cfg["allow_precomputed_vt0"],
                              "allow_third_party_checkpoints": cfg["allow_third_party_checkpoints"],
                              "policy": cfg["policy_profile"], "risk_tier": cfg["risk_tier"]}
    reg_path = a.out_dir / "source_registry.json"
    reg_path.write_text(json.dumps(reg, indent=2, sort_keys=True) + "\n")

    n_code = sum(c["cell_type"] == "code" for c in cells)
    manifest = {
        "builder": "claude", "candidate": a.label, "kernel": a.kernel, "notebook_sha256": nb_sha,
        "cell_count": len(cells), "code_cells": n_code, "markdown_cells": len(cells) - n_code,
        "enable_gpu": meta.get("enable_gpu"), "policy_profile": cfg["policy_profile"], "risk_tier": cfg["risk_tier"],
        "registry_sha256": sha(reg_path.read_bytes()),
        "root_causes_addressed": cfg.get("root_causes_addressed"),
        "derived_from": {"kernel": a.base_kernel, "version": a.base_version, "notebook_sha256_submitted": base_sha},
        "changes": ["L2_tims removed everywhere: stage 8b scorer stub, stage 9 hub stub (no ev_dual_neural; peel consensus falls back to e5_unbiased), pre-BIO5 0.26*L2 term dropped, finalize weight ev_dual_neural 0.26 -> 0.0",
                    f"label {a.label}"],
        "prereg": PREREG,
        "build": {"script": "experiments/weaklinks_20261210/nol2_build.py",
                  "receipt": f"experiments/weaklinks_20261210/build_receipt_{slug}.json"},
    }
    (a.out_dir / "build_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    rc.update({"out_notebook_sha256": nb_sha, "registry_sha256": manifest["registry_sha256"],
               "kernel_metadata": meta})
    print(json.dumps(rc, indent=1))


if __name__ == "__main__":
    main()
