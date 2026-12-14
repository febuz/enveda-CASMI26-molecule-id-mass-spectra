#!/usr/bin/env python3
"""Deterministic builder: dj_slag v4-wissel = dj_slag v3 (notebook sha e089bde0) + the place-1 swap model, arm A.
   Writes pkg4w/ and out4w/ next to this file. claude (session casusindex), 14-12-2026."""
import ast, hashlib, json, re, shutil
from pathlib import Path
import lightgbm as lgb
V = Path(__file__).resolve().parent; H = V.parent; DS3, DS4 = "develuse/casmi26-dj-slag-v3", "develuse/casmi26-dj-slag-v4w"
sha = lambda b: hashlib.sha256(b).hexdigest(); src = lambda c: "".join(c["source"])
def put(c, s): c["source"] = s.splitlines(keepends=True)
def once(s, a, b): assert s.count(a) == 1, (s.count(a), a[:90]); return s.replace(a, b)

# --- package: v3 package unchanged + swap module + 3 swap boosters
pk = V / "pkg4w"; shutil.rmtree(pk, ignore_errors=True); shutil.copytree(H / "pkg3", pk); (pk / "dj_slag_receipt.json").unlink()
for f in ["wisselmod.py"] + [f"wissel_final_seed{s}.txt" for s in (7, 8, 9)]:
    shutil.copy(V / f, pk / f)
assert all(lgb.Booster(model_file=str(pk / f"wissel_final_seed{s}.txt")).num_feature() == 358 for s in (7, 8, 9))
meta = json.loads((pk / "dj_slag_meta.json").read_text())
meta.update(version="v4w", swap_model={"arm": "A", "prereg": "PREREG_DJ_SLAG_WISSEL_20261214.md", "seeds": [7, 8, 9], "K": 5,
            "rule": "p_c*(1-1/r_c) > 0.5*p_a, never under the shield", "trained_on": "U0 (1,162) and R3DEV (711), out-of-fold v3 scores",
            "V_reading": {"v3": 0.54941, "A": 0.55615, "delta": 0.00674, "ci95": [-0.00448, 0.01803], "passed_rule": False}})
(pk / "dj_slag_meta.json").write_text(json.dumps(meta, indent=1))
rh = {f.name: sha(f.read_bytes()) for f in sorted(pk.iterdir()) if f.is_file()}
(pk / "dj_slag_receipt.json").write_text(json.dumps(rh, indent=1)); rec = (pk / "dj_slag_receipt.json").read_bytes()
(V / "pkg4w_metadata.json").write_text(json.dumps({"title": "casmi26-dj-slag-v4w", "id": DS4, "isPrivate": True, "licenses": [{"name": "CC-BY-NC-SA-4.0"}]}, indent=1))

# --- notebook: v3 with cell 0 (head), 1 (CFG), the registry cell and stage 10d changed
base = (H / "out3/notebook.ipynb").read_bytes(); assert sha(base).startswith("e089bde0"), "base is not dj_slag v3"
nb = json.loads(base); cells = nb["cells"]
c1 = once(src(cells[1]), "'candidate': 'dj_slag_v3',", "'candidate': 'dj_slag_v4_wissel',")
old = re.search(r"'dj_slag_receipt_sha256': '([0-9a-f]{64})'", c1).group(1); c1 = once(c1, old, sha(rec)); put(cells[1], c1); ast.parse(c1)
i5 = next(i for i, c in enumerate(cells) if "source_policy_report = sp.validate_sources(" in src(c)); c5 = src(cells[i5])
reg = json.loads((H / "out3/source_registry.json").read_text())
ent = dict(reg[DS3]); ent["evidence"] = ent["evidence"].replace("Own dj_slag v3 package", "Own dj_slag v4-wissel package (= the v3 package)") + (
    " Plus the place-1 swap model: wisselmod.py and three LightGBM boosters fitted out-of-fold on the same 1,873 open molecules;"
    " evidence per candidate from own SMARTS for 34 neutral losses and 8 diagnostic ions.")
k3 = json.dumps(DS3) + ": "; p0 = c5.index(k3); old_ent, n2 = json.JSONDecoder().raw_decode(c5[p0 + len(k3):]); assert old_ent == reg[DS3]
c5 = c5[:p0] + json.dumps(DS4) + ": " + json.dumps(ent) + c5[p0 + len(k3) + n2:]
c5 = c5.replace("'" + DS3 + "'", "'" + DS4 + "'").replace(json.dumps(DS3), json.dumps(DS4)); put(cells[i5], c5); ast.parse(c5)
reg[DS4] = ent; del reg[DS3]
assert DS3 not in "".join(src(c) for c in cells if c["cell_type"] == "code" and "_apply_dj_slag" not in src(c))
head = ("# dj_slag v4-wissel\n\n> **dj_slag v4-wissel (claude, 14-12-2026, `PREREG_DJ_SLAG_WISSEL_20261214.md`, arm A).** dj_slag v3 plus one change in stage 10d: "
        "a place-1 swap model. A LightGBM model with three classes (place 1 right / challenger right / neither) looks at the v3 top-5 challengers, "
        "with evidence per candidate: neutral losses and diagnostic ions that are in the spectrum and match a group of the candidate. A challenger goes to place 1 when "
        "p_c x (1 - 1/r_c) > 0.5 x p_a; never under the shield (library hit >= 0.70). Out of fold: U0 +0.037, R3DEV +0.021. "
        "**Honest:** on set V (n=819, read once) v3 0.54941 -> 0.55615, +0.0067 [-0.0045; +0.018], 45 better / 43 worse: the preregistered rule was NOT met. "
        "Expected LB: the v3 LB plus or minus noise; the effect on the hidden test is unknown because the share of shielded lists differs per set. "
        "In the visible test all 400 lists are shielded, so the commit run should give the same submission as v3. If the swap model fails, the v3 order stays.\n\n")
c0 = src(cells[0]); assert c0.startswith("# dj_slag v3\n"); put(cells[0], head + "## dj_slag v3\n" + c0[len("# dj_slag v3\n"):])
i10 = next(i for i, c in enumerate(cells) if "_apply_dj_slag" in src(c)); put(cells[i10], (V / "stage_cell_v4w.py").read_text())
for c in cells:
    if c["cell_type"] == "code":
        ast.parse(src(c)); assert not c.get("outputs")
assert not any(t in src(cells[i10]) for t in (".fit(", "lgb.train", ".backward("))
changed = [i for i, (a, b) in enumerate(zip(json.loads(base)["cells"], cells)) if src(a) != src(b)]; assert changed == sorted({0, 1, i5, i10}), changed
out = V / "out4w"; out.mkdir(exist_ok=True); data = json.dumps(nb, ensure_ascii=False, indent=1).encode(); assert len(data) < 1_000_000; (out / "notebook.ipynb").write_bytes(data)
km = json.loads((H / "out3/kernel-metadata.json").read_text())
km.update(id="develuse/dj-slag-v4-wissel", title="dj-slag-v4-wissel", is_private=True, enable_internet=False, enable_gpu=False)
km["dataset_sources"] = [DS4 if x == DS3 else x for x in km["dataset_sources"]]
(out / "kernel-metadata.json").write_text(json.dumps(km, indent=1) + "\n"); rj = json.dumps(reg, indent=1, sort_keys=True) + "\n"; (out / "source_registry.json").write_text(rj)
man = {"notebook_sha256": sha(data), "bytes": len(data), "version": "v4w", "package_receipt_sha256": sha(rec), "base": "dj_slag v3 " + sha(base)[:16],
       "cells_changed": changed, "builder_sha256": sha(Path(__file__).read_bytes()), "builder_agent": "claude (session casusindex)",
       "registry_path": str(out / "source_registry.json"), "registry_sha256": sha(rj.encode()), "kernel": km["id"]}
(out / "build_manifest.json").write_text(json.dumps(man, indent=1) + "\n"); print(json.dumps(man, indent=1))
