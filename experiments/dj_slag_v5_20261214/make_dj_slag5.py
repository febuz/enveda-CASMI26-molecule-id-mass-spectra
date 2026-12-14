#!/usr/bin/env python3
"""Deterministic builder: dj_slag v5 (SAFE | RiskOn) = dj_slag v3 (out3/notebook.ipynb) + v5mod (head14 + xgb_pc + pc_distill)."""
import ast, hashlib, json, re, sys
from pathlib import Path

BASE = Path("/media/knight2/claude-data/knight1/experimenten_20261214/finale_v5")
V3_OUT = Path("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/out3")
DS5 = "develuse/casmi26-dj-slag-v5"
sha = lambda b: hashlib.sha256(b).hexdigest()
src = lambda c: "".join(c["source"])
def put(c, s): c["source"] = s.splitlines(keepends=True)
def once(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:90])
    return s.replace(a, b)

rec5 = (BASE / "pkg5/dj_slag_v5_receipt.json").read_bytes()
rec5_sha = sha(rec5)
base_bytes = (V3_OUT / "notebook.ipynb").read_bytes()
assert sha(base_bytes).startswith("e089bde0"), "Expected dj_slag-v3 notebook sha e089bde0..."
stage5_src = (BASE / "stage_cell_dj5.py").read_text()

for mode in ("SAFE", "RiskOn"):
    nb = json.loads(base_bytes)
    cells = nb["cells"]

    # 1. Update CFG in cells[1]
    c1 = src(cells[1])
    c1 = once(c1, "'candidate': 'dj_slag_v3',", f"'candidate': 'dj_slag_v5_{mode.lower()}',")
    if mode == "RiskOn":
        old_r3 = re.search(r"'dj_slag_receipt_sha256': '([0-9a-f]{64})'", c1).group(1)
        c1 = once(c1, old_r3, "45c5b869346698d3103b3afe838e032df981a88728cbd5cdcb91691d94cdda30")
    c1 = once(
        c1,
        "'isdb_budget_s': 900.0,",
        f"'isdb_budget_s': 900.0, 'dj_slag_v5_receipt_sha256': '{rec5_sha}', 'v5_mode': '{mode}',"
    )
    put(cells[1], c1)
    ast.parse(c1)

    # 2. Update source_registry & sp.validate_sources in cells[i5]
    i5 = next(i for i, c in enumerate(cells) if "source_policy_report = sp.validate_sources(" in src(c))
    c5 = src(cells[i5])
    reg = json.loads((V3_OUT / "source_registry.json").read_text())
    ds5_entry = {
        "dependencies": ["develuse/casmi26-dj-slag-v3"],
        "nist_status": "excluded_by_documented_lineage",
        "evidence": "Own dj_slag v5 package: feat4 extra features, 5-fold headbase14 LightGBM models, 5-fold head14 XGBoost rank:ndcg models, 5-fold zero-pandas XGBClassifier (PyCaret xgb refit), and 5-fold zero-pandas XGBRegressor (pc150 distillation); all pinned by dj_slag_v5_receipt.json."
    }
    anchor = "\"develuse/casmi26-dj-slag-v3\": "
    if mode == "RiskOn":
        ds4w = "develuse/casmi26-dj-slag-v4w"
        ds4w_entry = dict(reg["develuse/casmi26-dj-slag-v3"])
        ds4w_entry["evidence"] = ds4w_entry["evidence"].replace("Own dj_slag v3 package", "Own dj_slag v4-wissel package (= v3 package)") + " Plus the place-1 swap model (wisselmod.py and wissel_final_seed{7,8,9}.txt, arm A)."
        ds5_entry["dependencies"] = [ds4w]
        p0 = c5.index(anchor)
        ent3, n3 = json.JSONDecoder().raw_decode(c5[p0 + len(anchor):])
        c5 = once(c5, c5[p0 : p0 + len(anchor) + n3], f"{json.dumps(DS5)}: {json.dumps(ds5_entry)}, {json.dumps(ds4w)}: {json.dumps(ds4w_entry)}")
        c5 = once(c5, "sp.validate_sources(['develuse/casmi26-dj-slag-v3',", f"sp.validate_sources(['{DS5}', '{ds4w}',")
        del reg["develuse/casmi26-dj-slag-v3"]
        reg[ds4w] = ds4w_entry
    else:
        c5 = once(c5, anchor, f"{json.dumps(DS5)}: {json.dumps(ds5_entry)}, {anchor}")
        c5 = once(c5, "sp.validate_sources(['develuse/casmi26-dj-slag-v3',", f"sp.validate_sources(['{DS5}', 'develuse/casmi26-dj-slag-v3',")
    put(cells[i5], c5)
    ast.parse(c5)
    reg[DS5] = ds5_entry

    # 3. Update header markdown & stage 10d cell
    head = (
        f"# dj_slag v5 ({mode})\n\n"
        f"> **dj_slag v5 {mode} (14-12-2026).** Bouwt deterministisch voort op `dj_slag-v3` (`e089bde0`) met `feat4` (90 kenmerken), "
        f"`head14` (`XGBoost rank:ndcg` + `headbase14` 102 context-kenmerken) en zero-pandas `xgb_pc` + `pc_distill` (`0.15 * z_dist + 0.15 * z_xgbpc`). "
        f"OOF `U0+R3DEV` (n=1.873): MRR@25 `0.63469` (`+0.02175` vs E5, `+0.00437` vs `dj_slag-v3`, `c1=+0.00087`, `c2=+0.00314`, `c3=+0.01268`). "
        f"Mode `{mode}`: " + ("strikt rank-1 locked zonder R2.direct-override." if mode == "SAFE" else "met R2.direct-regel voor externe hits >= 0.80 naar plaats 2.") + "\n\n"
    )
    put(cells[0], head + src(cells[0]))
    i10 = next(i for i, c in enumerate(cells) if "_apply_dj_slag" in src(c))
    put(cells[i10], stage5_src)

    # 4. Static checks across all cells
    for c in cells:
        if c["cell_type"] == "code":
            s_c = src(c)
            ast.parse(s_c)
            assert not c.get("outputs")
            assert "import pandas" not in s_c and "from pandas" not in s_c
    assert not any(t in src(cells[i10]) for t in (".fit(", "lgb.train", ".backward("))

    out = BASE / f"out5_{mode.lower()}"
    out.mkdir(parents=True, exist_ok=True)
    data = json.dumps(nb, ensure_ascii=False, indent=1).encode()
    assert len(data) < 1_000_000
    (out / "notebook.ipynb").write_bytes(data)

    km = json.loads((V3_OUT / "kernel-metadata.json").read_text())
    km.update(
        id=f"develuse/dj-slag-v5-{mode.lower()}",
        title=f"dj-slag-v5-{mode.lower()}",
        is_private=True,
        enable_internet=False,
        enable_gpu=False,
    )
    if mode == "RiskOn":
        km["dataset_sources"] = [x if x != "develuse/casmi26-dj-slag-v3" else "develuse/casmi26-dj-slag-v4w" for x in km["dataset_sources"]]
    if DS5 not in km["dataset_sources"]:
        km["dataset_sources"].append(DS5)

    (out / "kernel-metadata.json").write_text(json.dumps(km, indent=1) + "\n")
    reg_bytes = (json.dumps(reg, indent=1, sort_keys=True) + "\n").encode()
    (out / "source_registry.json").write_bytes(reg_bytes)
    man = {
        "notebook_sha256": sha(data),
        "bytes": len(data),
        "version": f"v5_{mode.lower()}",
        "v5_receipt_sha256": rec5_sha,
        "registry_sha256": sha(reg_bytes),
        "registry_path": f"experiments/dj_slag_v5_20261214/out5_{mode.lower()}/source_registry.json",
        "base": "dj_slag v3 " + sha(base_bytes)[:16],
        "kernel": km["id"],
    }
    (out / "build_manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(json.dumps(man, indent=1))
