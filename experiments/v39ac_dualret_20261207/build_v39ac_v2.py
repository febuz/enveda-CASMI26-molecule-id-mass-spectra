#!/usr/bin/env python3
"""Build V39ac v2 (V39s + DualRetention sidecar + UltraMS U-head + AtlasFusion, NO E1S) as CPU Kaggle kernels."""
from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LABEL = "V39ac-V39s-DualRet-UMS-Atlas"
SLUG = "casmi26-v39ac-v39s-dualret-ums-atlas"
COMP = "competition:enveda-CASMI26-molecule-id-mass-spectra"

FETCH = "develuse/casmi26-ultrams-unsup-fetch"
HEAD = "develuse/casmi26-ultrams-head-20261206"
ATLAS_FETCH = "develuse/casmi26-atlas-fetch-20261205"
V39S = "develuse/casmi26-v39s-v33a-library-hybrid"
V39S_NB = "experiments/c10_library_all_20261205/kaggle/casmi26-v39s-v33a-library-hybrid"


def git(*a: str) -> str:
    return subprocess.check_output(["git", *a], cwd=REPO, text=True)


def sha(t: str | bytes) -> str:
    return hashlib.sha256(t.encode() if isinstance(t, str) else t).hexdigest()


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
    assert sha(drv).startswith("cec8cb82094c4d74")
    tmp_src, tmp_dst = HERE / "_drv_src.py", HERE / "_drv_dst.py"
    tmp_src.write_text(drv)
    subprocess.check_call(
        [sys.executable, str(REPO / "experiments/arm_deploy_20261206/patch_driver.py"), str(tmp_src), str(tmp_dst)],
        stdout=subprocess.DEVNULL,
    )
    drv2 = tmp_dst.read_text()
    tmp_src.unlink()
    tmp_dst.unlink()
    nb["cells"][1]["source"] = c1.replace(line[0], key + repr(drv2) + ")")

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

    # Cell 4: combined source_registry + source_policy.py (NO Search exception needed!)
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
    m_old = '"casmi_final.py": "cec8cb82094c4d742bebde16203ccbd8e9c61acb1cd3030bef083ea3a0f07706"'
    assert c5.count(m_old) == 1
    c5 = c5.replace(m_old, f'"casmi_final.py": "{sha(drv2)}"')
    nb["cells"][5]["source"] = c5

    # Cell 6: DualRetention sidecar -> UltraMS U-head -> AtlasFusion (top-1 frozen vs V39s)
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
        # 1) DualRetention sidecar (pre-dedup provenance + stereo audit, zero pandas)
        "_r=subprocess.run([sys.executable,str(V39ACD/'retention_sidecar.py'),'--work',str(WORK),'--dump',str(WORK/'e5_dump.parquet'),'--test',str(TEST)],capture_output=True,text=True,env=_env,timeout=1800)\n"
        "print(_r.stdout[-2000:]);print(_r.stderr[-1000:]);assert _r.returncode==0,'Retention sidecar failed'\n"
        # 2) UltraMS U-head (ranks 2-25, top-1 frozen)
        "_r=subprocess.run([sys.executable,str(V39ACD/'ums_channel.py'),'--test',str(TEST),'--work',str(WORK),'--ultrams',str(UDIR),'--head',str(HDIR),'--bpi',str(V39ACD/'build_pc_index.py'),'--fusion',str(V39ACD/'fusion')],capture_output=True,text=True,env=_env,timeout=5400)\n"
        "print(_r.stdout[-4000:]);print(_r.stderr[-2000:]);assert _r.returncode==0,'UltraMS step failed'\n"
        # 3) AtlasFusion (ICEBERG+GLACIER RRF 7804457 on ranks 2-25, top-1 frozen)
        "_r=subprocess.run([sys.executable,str(V39ACD/'atlas_rerank.py'),'--test',str(TEST),'--work',str(WORK),'--atlas',str(ATLAS)],capture_output=True,text=True,env=_env,timeout=5400)\n"
        "print(_r.stdout[-4000:]);print(_r.stderr[-2000:]);assert _r.returncode==0,'Atlas step failed'\n"
        # 4) Verify top-1 invariance vs V39s, 400x25, pandas_imported==False, and audit SHA
        "def _load(p):\n"
        "    with open(p) as _f:\n"
        "        return {r['molecule_id']: r['smiles'].split(';') for r in csv.DictReader(_f)}\n"
        "_base=_load(WORK/'submission.v39s.csv'); _fin=_load(WORK/'submission.csv')\n"
        "assert len(_fin)==400 and all(len(v)==25 for v in _fin.values())\n"
        "assert sum(1 for k in _base if _base[k][0]!=_fin[k][0])==0, 'Top-1 moved vs V39s!'\n"
        "_ord_chg=sum(1 for k in _base if _base[k]!=_fin[k])\n"
        "_a=json.loads((WORK/'submission_audit.json').read_text())\n"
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
    (out / "kernel-metadata.json").write_text(
        json.dumps(
            {
                "id": "develuse/" + SLUG,
                "code_file": "notebook.ipynb",
                "language": "python",
                "kernel_type": "notebook",
                "is_private": True,
                "enable_gpu": False,
                **meta,
            },
            indent=2,
        )
    )
    nbsha = hashlib.sha256((out / "notebook.ipynb").read_bytes()).hexdigest()
    (out / "build_manifest.json").write_text(
        json.dumps(
            {
                "builder": "gemini",
                "kernel_slug": SLUG,
                "notebook_sha256": nbsha,
                "enable_gpu": False,
                "source_commit": git("rev-parse", "HEAD").strip(),
                "candidate": LABEL,
                "base": "V39s nb 0b50013f",
                "driver_patched_sha256": sha(drv2),
                "source_policy_sha256": sha(policy),
                "v39ac_files": {k: sha(v) for k, v in files.items()},
                "registry_path": str((out / "source_registry.json").relative_to(REPO)),
                "registry_sha256": hashlib.sha256((out / "source_registry.json").read_bytes()).hexdigest(),
                "expected_policy_registry_sha256": pol["registry_sha256"],
                "source_policy": pol["source_policy"],
            },
            indent=2,
        )
    )
    print(json.dumps({"slug": SLUG, "notebook_sha256": nbsha, "registry_sha256": pol["registry_sha256"], "policy": pol["source_policy"]}))


if __name__ == "__main__":
    main()
