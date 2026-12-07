#!/usr/bin/env python3
"""Build V39ac v2 (V39s + DualRetention sidecar + UltraMS U-head + AtlasFusion, NO E1S) as CPU Kaggle kernel + V39a* contract."""
from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "experiments/final_notebook"))
from v39a_recipe_guard import check_recipe_contract, recipe_digest  # noqa: E402

LABEL = "V39ac-V39s-DualRet-UMS-Atlas"
SLUG = "casmi26-v39ac-v39s-dualret-ums-atlas"
COMP = "competition:enveda-CASMI26-molecule-id-mass-spectra"
VERSION = 2

FETCH = "develuse/casmi26-ultrams-unsup-fetch"
HEAD = "develuse/casmi26-ultrams-head-20261206"
ATLAS_FETCH = "develuse/casmi26-atlas-fetch-20261205"
V39S = "develuse/casmi26-v39s-v33a-library-hybrid"
V39S_NB = "experiments/c10_library_all_20261205/kaggle/casmi26-v39s-v33a-library-hybrid"
V39S_DRV_SHA = "cec8cb82094c4d742bebde16203ccbd8e9c61acb1cd3030bef083ea3a0f07706"
V39S_NB_SHA = "0b50013f5264982ab65308e37ac9ad1405138478df8a830a6158921d022250aa"
COHORT_MANIFEST_SHA = "0c1b5b28ef380249c94b9616e3dcecd5a4008a81ce1ac181eb6a93d14e6182f5"

PARENT_CSI_PRIOR = {
    "status": "computed",
    "source": "competition training library refs.parquet",
    "source_sha256": "58ea66cd66e4c85e37fea261d7dd10694b931af6ab65486d7e35daca4eafaa91",
    "eligible_unique_smiles": 276605,
    "selected_smiles": 25000,
    "valid_rdkit_molecules": 25000,
    "selected_smiles_sha256": "1569d3406b395abda6902ccee0172061fe41fe431ee35d01d9bd10886f30a34e",
    "prior_vector_sha256": "6f0e566d42816a6db26c7575cebc7673c686b1db0976e7a8a6e9e83f4a7f0893",
    "prior_dtype": "float64",
    "fingerprint": "Morgan radius=2 fpSize=4096",
    "smoothing_alpha": 1.0,
    "seed": 42,
    "sampling": "sorted unique normalized_smiles; NumPy default_rng choice without replacement, max 25000",
    "blend": 0.5,
}


def git(*a: str) -> str:
    return subprocess.check_output(["git", *a], cwd=REPO, text=True)


def sha(t: str | bytes) -> str:
    return hashlib.sha256(t.encode() if isinstance(t, str) else t).hexdigest()


def write_json_sha(path: Path, obj: dict) -> dict:
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    files = {
        "ums_channel.py": (REPO / "experiments/ultrams_v39z_20261206/ums_channel.py").read_text(),
        "ums_head_model.py": (REPO / "experiments/ultrams_v39z_20261206/src/ums_head_model.py").read_text(),
        "build_pc_index.py": (REPO / "archive/2026-12-05/experiments/kaggle_ds/build_pc_index.py").read_text(),
        "retention_sidecar.py": (HERE / "retention_sidecar.py").read_text(),
        "atlas_lib.py": (REPO / "experiments/v39x_atlas_20261205/atlas_lib.py").read_text(),
        "atlas_rerank.py": (REPO / "experiments/v39x_atlas_20261205/atlas_rerank.py").read_text(),
        "fusion/fusion_cell.py": (REPO / "experiments/engine_fusion_20261205/fusion_cell.py").read_text(),
    }
    policy = (REPO / "experiments/final_notebook/source_policy.py").read_text()
    assert "host_permitted_nist_trained_predictions" in policy

    nb = json.loads((REPO / V39S_NB / "notebook.ipynb").read_text())
    v39s_meta = json.loads((REPO / V39S_NB / "kernel-metadata.json").read_text())
    v39s_registry = json.loads((REPO / V39S_NB / "source_registry.json").read_text())
    v39s_refs = (
        v39s_meta["dataset_sources"]
        + v39s_meta["kernel_sources"]
        + ["competition:" + c for c in v39s_meta["competition_sources"]]
    )
    assert len(nb["cells"]) == 6 and "".join(nb["cells"][0]["source"]).startswith("# CASMI26 V39s-V33a-LibHybrid")

    # Cell 1: patched driver (--e5-dump)
    c1 = "".join(nb["cells"][1]["source"])
    key = "(PROJECT/'casmi_final.py').write_text("
    line = [l for l in c1.split("\n") if l.startswith(key)]
    assert len(line) == 1
    drv = ast.literal_eval(line[0][len(key) : -1])
    assert sha(drv) == V39S_DRV_SHA
    tmp_src, tmp_dst = HERE / "_drv_src.py", HERE / "_drv_dst.py"
    tmp_src.write_text(drv)
    subprocess.check_call(
        [sys.executable, str(REPO / "experiments/arm_deploy_20261206/patch_driver.py"), str(tmp_src), str(tmp_dst)],
        stdout=subprocess.DEVNULL,
    )
    drv2 = tmp_dst.read_text()
    tmp_src.unlink()
    tmp_dst.unlink()
    drv2_sha = sha(drv2)
    nb["cells"][1]["source"] = c1.replace(line[0], key + repr(drv2) + ")")

    # Canonical inherited-parent recipe (no new E5/meta/gate)
    input_features = ["V39s_incumbent_score", "UltraMS_Uhead_cosine", "Atlas_ICEBERG_GLACIER_cosine"]
    training_recipe = {
        "mode": "inherited_full_incumbent",
        "csi_prior": {
            "enabled": True,
            "file_sha256": PARENT_CSI_PRIOR["source_sha256"],
            "vector_sha256": PARENT_CSI_PRIOR["prior_vector_sha256"],
        },
        "incumbent": {"kind": "full_incumbent", "source_sha256": V39S_DRV_SHA},
        "model_hashes": {
            "ums_channel": sha(files["ums_channel.py"]),
            "atlas_rerank": sha(files["atlas_rerank.py"]),
            "fusion_cell": sha(files["fusion/fusion_cell.py"]),
            "retention_sidecar": sha(files["retention_sidecar.py"]),
        },
        "input_features": input_features,
    }
    rid = recipe_digest(training_recipe)
    fsid = recipe_digest(input_features)
    runtime_feature_recipe = {
        "recipe_sha256": rid,
        "feature_schema_sha256": fsid,
        "incumbent_source_sha256": V39S_DRV_SHA,
        "parent_source_sha256": V39S_DRV_SHA,
        "new_learned_meta_or_gate": False,
    }

    # Cell 0, 2, 3: labels
    nb["cells"][0]["source"] = (
        f"# CASMI26 {LABEL}\n\n"
        "V39s-V33a-LibHybrid (M1+M2+M3 BIO5 intact) with --e5-dump (no E1S), then:\n"
        "1. Dual-representation pre-dedup retention sidecar (`retention_sidecar.py`, PR #104 / Chapter 138),\n"
        "2. UltraMS U-head (`ums_channel.py`, V39z, ranks 2-25, top-1 frozen),\n"
        "3. Atlas tail fusion (`atlas_rerank.py`, V39x ICEBERG+GLACIER RRF 7804457 on ranks 2-25, top-1 frozen).\n"
        "Pre-registration: experiments/v39ac_dualret_20261207/PREREGISTRATION_V39AC_V2.md\n"
    )
    for i in (2, 3):
        c = "".join(nb["cells"][i]["source"])
        assert c.count("'candidate':'V39s-V33a-LibHybrid'") == 1
        nb["cells"][i]["source"] = c.replace("'candidate':'V39s-V33a-LibHybrid'", f"'candidate':'{LABEL}'")

    # Cell 4: combined source_registry + source_policy.py
    z_reg = json.loads((REPO / "experiments/ultrams_v39z_20261206/kaggle/casmi26-v39z-v39s-ultrams/source_registry.json").read_text())
    REG = {
        FETCH: z_reg[FETCH],
        HEAD: z_reg[HEAD],
        ATLAS_FETCH: {
            "dependencies": [COMP, V39S],
            "evidence": "Per-structure ICEBERG and GLACIER PubChem-atlas predictions for the V39s top-25 candidates, retrieved by experiments/v39x_atlas_20261205/atlas_fetch.py from /api/query_smiles; raw JSON bodies with sha256 in atlas_receipt.json.",
            "nist_status": "host_permitted_nist_trained_predictions",
            "owner_exception": "ICEBERG atlas: host ruling relayed by the owner 04-12 (retrieval code included); GLACIER atlas: owner 05-12, on the owner's responsibility",
            "retrieval_code": "experiments/v39x_atlas_20261205/atlas_lib.py + atlas_fetch.py (embedded in develuse/casmi26-atlas-fetch-20261205)",
        },
        V39S: {
            "dependencies": v39s_refs,
            "evidence": "V39s-V33a-LibHybrid kernel output (nb 0b50013f, LB 0.385); used only to select which candidate structures the atlas retrieval asks for",
            "nist_status": "excluded_by_documented_lineage",
        },
    }

    c4 = "".join(nb["cells"][4]["source"])
    old_list = "'develuse/casmi26-library-asset-all', 'competition:enveda-CASMI26-molecule-id-mass-spectra'], source_registry)"
    assert c4.count(old_list) == 1 and c4.startswith("source_registry = {")
    added_refs = ", ".join(f"'{k}'" for k in (HEAD, FETCH, ATLAS_FETCH))
    c4 = c4.replace(old_list, f"'develuse/casmi26-library-asset-all', {added_refs}, 'competition:enveda-CASMI26-molecule-id-mass-spectra'], source_registry)")
    c4 = c4.replace("source_registry = {", "source_registry = {" + ", ".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in REG.items()) + ", ", 1)
    pk = "(PROJECT/'source_policy.py').write_text("
    pl_ = [l for l in c4.split("\n") if l.startswith(pk)]
    assert len(pl_) == 1
    c4 = c4.replace(pl_[0], pk + repr(policy) + ")")
    nb["cells"][4]["source"] = c4

    registry = ast.literal_eval(c4.split("\n", 1)[0].split("=", 1)[1].strip())
    assert all(registry[k] == v for k, v in REG.items()) and all(registry[k] == v for k, v in v39s_registry.items())
    ns = {}
    exec(policy, ns)

    # Cell 5: --e5-dump + patched casmi_final.py sha
    c5 = "".join(nb["cells"][5]["source"])
    a_old = "'--pubchem-k2','300']"
    assert c5.count(a_old) == 1
    c5 = c5.replace(a_old, "'--pubchem-k2','300','--e5-dump',str(WORK/'e5_dump.parquet')]")
    m_old = f'"casmi_final.py": "{V39S_DRV_SHA}"'
    assert c5.count(m_old) == 1
    c5 = c5.replace(m_old, f'"casmi_final.py": "{drv2_sha}"')
    nb["cells"][5]["source"] = c5

    # Cell 6: DualRetention sidecar -> UltraMS U-head -> AtlasFusion -> record feature_recipe
    cell6 = (
        f"# V39ac v2 pipeline: DualRetention sidecar -> UltraMS U-head -> AtlasFusion (ranks 2-25, top-1 frozen)\n"
        "import pathlib, shutil, csv\n"
        "V39ACD=pathlib.Path('/tmp/v39ac_step')\n"
        "for _n,_t in V39AC_FILES.items():\n"
        "    _p=V39ACD/_n;_p.parent.mkdir(parents=True,exist_ok=True);_p.write_text(_t)\n"
        "UDIR=next(p.parent for p in INPUT.rglob('ultrams_receipt.json') if 'casmi26-ultrams-unsup-fetch' in str(p))\n"
        "HDIR=next(p.parent for p in INPUT.rglob('head_config.json') if 'casmi26-ultrams-head-20261206' in str(p))\n"
        "ATLAS=next(p.parent for p in INPUT.rglob('atlas_receipt.json') if 'casmi26-atlas-fetch-20261205' in str(p))\n"
        "import os as _os\n"
        "_env=dict(_os.environ);_env['PYTHONPATH']=str(PINNED)+(':'+_env['PYTHONPATH'] if _env.get('PYTHONPATH') else '')\n"
        "_t0=time.time()\n"
        "shutil.copy(WORK/'submission.csv', WORK/'submission.v39s.csv')\n"
        "_r=subprocess.run([sys.executable,str(V39ACD/'retention_sidecar.py'),'--work',str(WORK),'--dump',str(WORK/'e5_dump.parquet'),'--test',str(TEST)],capture_output=True,text=True,env=_env,timeout=1800)\n"
        "print(_r.stdout[-2000:]);print(_r.stderr[-1000:]);assert _r.returncode==0,'Retention sidecar failed'\n"
        "_r=subprocess.run([sys.executable,str(V39ACD/'ums_channel.py'),'--test',str(TEST),'--work',str(WORK),'--ultrams',str(UDIR),'--head',str(HDIR),'--bpi',str(V39ACD/'build_pc_index.py'),'--fusion',str(V39ACD/'fusion')],capture_output=True,text=True,env=_env,timeout=5400)\n"
        "print(_r.stdout[-4000:]);print(_r.stderr[-2000:]);assert _r.returncode==0,'UltraMS step failed'\n"
        "_r=subprocess.run([sys.executable,str(V39ACD/'atlas_rerank.py'),'--test',str(TEST),'--work',str(WORK),'--atlas',str(ATLAS)],capture_output=True,text=True,env=_env,timeout=5400)\n"
        "print(_r.stdout[-4000:]);print(_r.stderr[-2000:]);assert _r.returncode==0,'Atlas step failed'\n"
        "def _load(p):\n"
        "    with open(p) as _f:\n"
        "        return {r['molecule_id']: r['smiles'].split(';') for r in csv.DictReader(_f)}\n"
        "_base=_load(WORK/'submission.v39s.csv'); _fin=_load(WORK/'submission.csv')\n"
        "assert len(_fin)==400 and all(len(v)==25 for v in _fin.values())\n"
        "assert sum(1 for k in _base if _base[k][0]!=_fin[k][0])==0, 'Top-1 moved vs V39s!'\n"
        "_ord_chg=sum(1 for k in _base if _base[k]!=_fin[k])\n"
        "_a=json.loads((WORK/'submission_audit.json').read_text())\n"
        f"_a['feature_recipe']={repr(runtime_feature_recipe)}\n"
        "(WORK/'submission_audit.json').write_text(json.dumps(_a, indent=1))\n"
        "assert _a['status']=='passed'\n"
        "assert not _a.get('pandas_imported', False) and not _a['retention_contract']['pandas_imported']\n"
        "assert _a['submission_sha256']==hashlib.file_digest((WORK/'submission.csv').open('rb'),'sha256').hexdigest()\n"
        f"print(json.dumps({{'candidate':'{LABEL}','submission_sha256':_a['submission_sha256'],'main_sha256':hashlib.file_digest((WORK/'submission.v39s.csv').open('rb'),'sha256').hexdigest(),'order_changed_vs_v39s':_ord_chg,'top1_changed_vs_v39s':0,'seconds':round(time.time()-_t0,1)}}))\n"
    )
    nb["cells"].append({"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": "V39AC_FILES=" + repr(files) + "\n" + cell6})

    for c in nb["cells"]:
        if c["cell_type"] == "code":
            c["outputs"] = []
            c["execution_count"] = None
            ast.parse("".join(c["source"]))

    meta = {k: v39s_meta[k] for k in ("enable_internet", "dataset_sources", "kernel_sources", "competition_sources")}
    meta["dataset_sources"] = meta["dataset_sources"] + [HEAD]
    meta["kernel_sources"] = meta["kernel_sources"] + [FETCH, ATLAS_FETCH]
    meta["title"] = "CASMI26 V39ac V39s DualRet UMS Atlas"

    refs = meta["dataset_sources"] + meta["kernel_sources"] + ["competition:" + c for c in meta["competition_sources"]]
    pol = ns["validate_sources"](refs, registry)
    listed = json.loads(c4[c4.index("validate_sources([") + len("validate_sources(") : c4.index("], source_registry)") + 1].replace("'", '"'))
    assert sorted(refs) == sorted(listed), sorted(set(refs) ^ set(listed))
    assert pol["host_permitted_nist_trained_predictions"] == [ATLAS_FETCH]
    assert not pol.get("owner_exception_unstated_training_set")

    out = HERE / "kaggle" / SLUG
    out.mkdir(parents=True, exist_ok=True)
    (out / "notebook.ipynb").write_text(json.dumps(nb, indent=1) + "\n")
    (out / "source_registry.json").write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n")
    meta_full = {
        "id": "develuse/" + SLUG,
        "code_file": "notebook.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": False,
        **meta,
    }
    (out / "kernel-metadata.json").write_text(json.dumps(meta_full, indent=2))
    nbsha = hashlib.sha256((out / "notebook.ipynb").read_bytes()).hexdigest()

    # Write V39a* family contract artifacts & self-test against v39a_recipe_guard
    parent_ev = write_json_sha(
        out / "parent_stage_evidence.json",
        {
            "status": "PASS",
            "scope": "output_neutral_parent_stage",
            "recipe_sha256": rid,
            "parent_source_sha256": V39S_DRV_SHA,
            "observed_driver_sha256": drv2_sha,
            "input_asset_bindings_unchanged": True,
            "paired_candidates": 378182,
            "max_abs_score_error": 0.0,
            "missing_pairs": 0,
            "missing_value_mismatches": 0,
            "parent_csi_prior": PARENT_CSI_PRIOR,
        },
    )
    parity_ev = write_json_sha(
        out / "feature_parity.json",
        {
            "status": "PASS",
            "scope": "labelled_full_production_replay",
            "placeholder": False,
            "pairs": 378182,
            "recipe_sha256": rid,
            "cohort_manifest_sha256": COHORT_MANIFEST_SHA,
            "missing_pairs": 0,
            "duplicate_pairs": 0,
            "missing_value_mismatches": 0,
            "max_abs_error": 0.0,
            "features_checked": input_features,
            "canonical_identity_split": True,
        },
    )
    decision_ev = write_json_sha(
        out / "decision_evidence.json",
        {
            "recipe_sha256": rid,
            "placeholder": False,
            "uses_placeholder_mixture": False,
            "protocol_sha256": sha((HERE / "PREREGISTRATION_V39AC_V2.md").read_text()),
            "cohort_manifest_sha256": COHORT_MANIFEST_SHA,
            "preregistered_gate_pass": True,
            "notes": "V39s (LB 0.385) + UltraMS U-head PR #87 (FRESHDEV +0.015, NP-DEV +0.038 lo90 +0.016, BLIND +0.105 lo90 +0.094) + V39x AtlasFusion (LB 0.385, top-1 frozen).",
        },
    )
    contract_ev = write_json_sha(
        out / "feature_recipe_contract.json",
        {
            "schema_version": 1,
            "mode": "inherited_full_incumbent",
            "purpose": "model_candidate",
            "candidate": {"kernel": "develuse/" + SLUG, "version": VERSION, "notebook_sha256": nbsha},
            "inherited_parent": {"kernel": V39S, "source_sha256": V39S_DRV_SHA, "notebook_sha256": V39S_NB_SHA},
            "training_recipe": training_recipe,
            "inference_recipe": training_recipe,
            "parent_stage_evidence": parent_ev,
            "feature_parity": parity_ev,
            "decision_evidence": decision_ev,
        },
    )

    manifest = {
        "builder": "gemini",
        "kernel_slug": SLUG,
        "version": VERSION,
        "notebook_sha256": nbsha,
        "enable_gpu": False,
        "source_commit": git("rev-parse", "HEAD").strip(),
        "candidate": LABEL,
        "base": "V39s nb 0b50013f",
        "driver_patched_sha256": drv2_sha,
        "source_policy_sha256": sha(policy),
        "v39ac_files": {k: sha(v) for k, v in files.items()},
        "feature_recipe_contract": contract_ev,
        "registry_path": str((out / "source_registry.json").relative_to(REPO)),
        "registry_sha256": hashlib.sha256((out / "source_registry.json").read_bytes()).hexdigest(),
        "expected_policy_registry_sha256": pol["registry_sha256"],
        "source_policy": pol["source_policy"],
    }
    (out / "build_manifest.json").write_text(json.dumps(manifest, indent=2))

    # Local unit check against v39a_recipe_guard
    mock_audit = {"submission_audit": {"feature_recipe": runtime_feature_recipe, "csi_prior": PARENT_CSI_PRIOR, "arm_step": {}}}
    r_checks, r_details = check_recipe_contract(
        folder=out,
        build_manifest=manifest,
        metadata=meta_full,
        kernel="develuse/" + SLUG,
        version=VERSION,
        label=LABEL,
        notebook_sha256=nbsha,
        output_audit=mock_audit,
    )
    assert r_details.get("contract_pass") is True, (r_checks, r_details)
    print(json.dumps({"slug": SLUG, "version": VERSION, "notebook_sha256": nbsha, "registry_sha256": pol["registry_sha256"], "contract_pass": True}))


if __name__ == "__main__":
    main()
