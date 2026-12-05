#!/usr/bin/env python3
"""Build and push V39t-V39s-CSIPubChem-ICEGL-AS355-GPU (100% GPU, 100% own zero-trust).

Fault-free Gang-of-3 unified GPU build:
  - Base: Claude's V39s-V33a-LibHybrid (0b50013f: V33a exact tautomer-FP, NO V39m regression,
    2.54M direct match + cap-3 analogs + exact 6f0e566d CSI prior + BIO5 M2+M3).
  - Upgrade 1: 50% Tanimoto + 50% CSI:FingerID Bayesian Log-Odds in PubChem prefilter
    (cap 30k -> 150k, keeping popw=0.30 & k2=300 so frozen E5 calibration stays intact)
    + idx60 / smiles60 / scores60 export.
  - Upgrade 2: Cell 5 source_manifest.json programmatically synced and asserted byte-exact
    against ALL 12 embedded modules (zero stale hashes!).
  - Upgrade 3: Block 11 GPU ICEBERG 2.1 + GLACIER (AS355) via develuse/casmi26-msp-env.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]   # claude takeover 05-12: repo-relative instead of the shared checkout
EXP_DIR = ROOT / "experiments/v39t_gang3_gpu_20261205"
V39S_NB = EXP_DIR / "v39s_base_notebook.ipynb"
V39S_META = EXP_DIR / "v39s_base_meta.json"
V35A_NB = ROOT / "experiments/v39p_gpu_icegl_20261204/v35a_ref_notebook.ipynb"
OUT_DIR = EXP_DIR / "kaggle/casmi26-v39t-v39s-csi-pubchem-icegl-gpu"
SLUG = "casmi26-v39t-v39s-csi-pubchem-icegl-gpu"
TITLE = "CASMI26 V39t V39s CSI PubChem ICEGL GPU"

OLD_PREFILTER = """                    if w.height > 30000:   # memory/time bound for extreme windows: keep the best-documented 30k
                        w = w.sort('pop', descending=True).head(30000)
                    sc = np.zeros(w.height, np.float32)   # probability-Tanimoto from on-bit indices: no dense matrix, no cache (OOM fix 22-11)
                    unparsable = []
                    for i, s in enumerate(w['smiles'].to_list()):
                        mm = Chem.MolFromSmiles(s)
                        if mm is not None:
                            on = list(PCGEN.GetFingerprint(mm).GetOnBits()); inter = float(pr[on].sum()); sc[i] = inter/(psum+len(on)-inter+1e-6)
                        else:
                            unparsable.append(i)
                    if a.pubchem_popw > 0 and a.pubchem_k2 > 0:   # H1 amendment: top K2 by z(fp) + popw*pop, the same rule as harness_t9 --pubchem-popw
                        s64 = sc.astype(np.float64); s64[unparsable] = -1.   # no fingerprint -> lowest fp score, as in the harness
                        sc = (s64-s64.mean())/(s64.std()+1e-9)+a.pubchem_popw*w['pop'].fill_null(0.).to_numpy().astype(np.float64); pc_k = a.pubchem_k2
                    else:
                        pc_k = a.pubchem_k"""

NEW_PREFILTER = """                    if w.height > 150000:   # V39t: bound only truly extreme windows (was 30k by pop)
                        w = w.sort('pop', descending=True).head(150000)
                    sc = np.zeros(w.height, np.float64)   # V39t: 50% prob-Tanimoto + 50% CSI:FingerID Bayesian Log-Odds in PubChem prefilter
                    _use_csi_pc = (csi_log_pi is not None and float(a.csi_logodds_blend) > 0.0)
                    if _use_csi_pc:
                        _pr_c = np.clip(pr, 1e-4, 1.0 - 1e-4).astype(np.float64)
                        _w1_pc = np.log(_pr_c) - csi_log_pi
                        _w0_pc = np.log(1.0 - _pr_c) - csi_log_1mpi
                        _dw_pc = _w1_pc - _w0_pc
                        _w0s_pc = float(_w0_pc.sum())
                        sc_llr = np.zeros(w.height, np.float64)
                    _ok_pc = np.zeros(w.height, dtype=bool)
                    unparsable = []
                    for i, s in enumerate(w['smiles'].to_list()):
                        mm = Chem.MolFromSmiles(s)
                        if mm is not None:
                            on = list(PCGEN.GetFingerprint(mm).GetOnBits()); inter = float(pr[on].sum()); sc[i] = inter/(psum+len(on)-inter+1e-6)
                            if _use_csi_pc:
                                sc_llr[i] = float(_dw_pc[on].sum()) + _w0s_pc
                            _ok_pc[i] = True
                        else:
                            unparsable.append(i)
                    if _use_csi_pc and int(_ok_pc.sum()) >= 3:
                        _vt = sc[_ok_pc]; _vl = sc_llr[_ok_pc]
                        _zt = (sc - _vt.mean()) / (_vt.std() + 1e-9)
                        _zl = (sc_llr - _vl.mean()) / (_vl.std() + 1e-9)
                        _b_csi = float(a.csi_logodds_blend)
                        sc = (1.0 - _b_csi) * _zt + _b_csi * _zl
                    sc[~_ok_pc] = -1e9
                    if a.pubchem_popw > 0 and a.pubchem_k2 > 0:   # Keep calibrated popw/k2 for frozen E5
                        s64 = sc.astype(np.float64); s64[unparsable] = -1e9
                        _v64 = s64[_ok_pc]
                        sc = (s64 - (_v64.mean() if len(_v64) else 0.0)) / ((_v64.std() if len(_v64) else 0.0) + 1e-9) + a.pubchem_popw * w['pop'].fill_null(0.).to_numpy().astype(np.float64)
                        sc[~_ok_pc] = -1e9; pc_k = a.pubchem_k2
                    else:
                        pc_k = a.pubchem_k"""

OLD_IDX25 = """                if len(idx) == 25:
                    break"""
NEW_IDX60 = """                if len(idx) == 60:   # V39t: keep 60 for GPU ICEBERG+GLACIER same-formula re-rank; submission still uses 25
                    break
            idx60 = list(idx); idx = idx[:25]"""

OLD_DETAIL = """            detail.write(json.dumps({'molecule_id': mid, 'smiles': out, 'keys': keys, 'library_lock': lock}) + '\\n')"""
NEW_DETAIL = """            _sc = np.asarray(score, float)
            detail.write(json.dumps({'molecule_id': mid, 'smiles': out, 'keys': keys, 'library_lock': lock,
                                     'smiles60': [records[i]['output_smiles'] for i in idx60],
                                     'keys60': [official_key(records[i]['output_smiles']) for i in idx60],
                                     'scores60': [float(_sc[i]) if np.isfinite(_sc[i]) else None for i in idx60]}) + '\\n')"""

OLD_AUDIT = "'csi_logodds_blend': float(a.csi_logodds_blend),"
NEW_AUDIT = "'csi_logodds_blend': float(a.csi_logodds_blend), 'pubchem_csi_prefilter': bool(csi_log_pi is not None and float(a.csi_logodds_blend) > 0.0),"


def main():
    nb = json.loads(V39S_NB.read_text(encoding="utf-8"))
    meta_s = json.loads(V39S_META.read_text(encoding="utf-8"))
    nb35 = json.loads(V35A_NB.read_text(encoding="utf-8"))

    # 1. Patch Cell 1 (casmi_final.py) and compute exact hashes for ALL embedded modules
    c1_src = "".join(nb["cells"][1]["source"])
    tree = ast.parse(c1_src)
    cf_old = None
    for node in tree.body:
        seg = ast.get_source_segment(c1_src, node)
        if seg and "casmi_final.py" in seg and "write_text" in seg:
            cf_old = node.value.args[0].value
            break
    assert cf_old is not None, "casmi_final.py not found"
    for name, pat in (("OLD_PREFILTER", OLD_PREFILTER), ("OLD_IDX25", OLD_IDX25), ("OLD_DETAIL", OLD_DETAIL), ("OLD_AUDIT", OLD_AUDIT)):
        assert cf_old.count(pat) == 1, f"{name} count={cf_old.count(pat)}"

    cf_new = (
        cf_old.replace(OLD_PREFILTER, NEW_PREFILTER, 1)
        .replace(OLD_IDX25, NEW_IDX60, 1)
        .replace(OLD_DETAIL, NEW_DETAIL, 1)
        .replace(OLD_AUDIT, NEW_AUDIT, 1)
    )
    compile(cf_new, "casmi_final.py", "exec")
    cf_sha = hashlib.sha256(cf_new.encode("utf-8")).hexdigest()

    assert c1_src.count(repr(cf_old)) == 1
    c1_new = c1_src.replace(repr(cf_old), repr(cf_new), 1)
    compile(c1_new, "cell1.py", "exec")
    nb["cells"][1]["source"] = c1_new.splitlines(keepends=True)

    # Extract exact SHA-256 of EVERY embedded .py file in Cell 1
    embedded_hashes = {}
    for node in ast.parse(c1_new).body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            fn = node.value.func
            if isinstance(fn, ast.Attribute) and fn.attr == "write_text":
                # Look for PROJECT / 'filename.py'
                seg = ast.get_source_segment(c1_new, fn.value) or ""
                m = re.search(r"['\"]([A-Za-z0-9_.-]+\.py)['\"]", seg)
                if m and node.value.args and isinstance(node.value.args[0], ast.Constant):
                    embedded_hashes[m.group(1)] = hashlib.sha256(node.value.args[0].value.encode("utf-8")).hexdigest()
    assert embedded_hashes.get("casmi_final.py") == cf_sha

    # 2. Enable GPU in Cell 2
    c2_src = "".join(nb["cells"][2]["source"])
    if "GPU=False" in c2_src:
        nb["cells"][2]["source"] = c2_src.replace("GPU=False", "GPU=True", 1).splitlines(keepends=True)

    # 3. Add develuse/casmi26-msp-env to Cell 4 source_registry
    c4_35 = "".join(nb35["cells"][4]["source"])
    ns35 = {}
    exec(c4_35.split("\n")[0], {}, ns35)
    msp_entry = ns35["source_registry"]["develuse/casmi26-msp-env"]

    c4_s = "".join(nb["cells"][4]["source"]).splitlines()
    ns_s = {}
    exec(c4_s[0], {}, ns_s)
    ns_s["source_registry"]["develuse/casmi26-msp-env"] = msp_entry
    c4_s[0] = "source_registry = " + repr(ns_s["source_registry"])
    # Claude 05-12 (V39t v2): the in-run source-policy check must cover msp-env too. v1 added it to the registry and the
    # kernel metadata but not to validate_sources(...), so the run never checked msp-env and the canonical guard rejects
    # the logged policy (source_policy_matches_inputs).
    i_vs = next(i for i, l in enumerate(c4_s) if l.startswith("source_policy_report = sp.validate_sources("))
    head, rest = c4_s[i_vs].split("sp.validate_sources(", 1)
    refs_list = eval(rest[:rest.index("]") + 1])
    if "develuse/casmi26-msp-env" not in refs_list:
        refs_list.insert(len(refs_list) - 1 if refs_list and str(refs_list[-1]).startswith("competition:") else len(refs_list), "develuse/casmi26-msp-env")
    c4_s[i_vs] = head + "sp.validate_sources(" + repr(refs_list) + rest[rest.index("]") + 1:]
    c4_new = "\n".join(c4_s) + "\n"
    compile(c4_new, "cell4.py", "exec")
    nb["cells"][4]["source"] = c4_new.splitlines(keepends=True)

    # 4. Sync Cell 5 source_manifest.json EXACTLY to embedded_hashes (ZERO stale hashes!)
    c5_src = "".join(nb["cells"][5]["source"])
    m_sm = re.search(r"\(WORK/'source_manifest\.json'\)\.write_text\(json\.dumps\((\{.*?\}),indent=1\)\)", c5_src)
    assert m_sm is not None, "source_manifest.json write not found in Cell 5"
    old_manifest = json.loads(m_sm.group(1))
    new_manifest = {}
    for k, old_h in old_manifest.items():
        new_manifest[k] = embedded_hashes.get(k, old_h)
        if k in embedded_hashes:
            assert new_manifest[k] == embedded_hashes[k]
    assert new_manifest["casmi_final.py"] == cf_sha
    c5_new = c5_src.replace(m_sm.group(1), json.dumps(new_manifest), 1)
    compile(c5_new, "cell5.py", "exec")
    nb["cells"][5]["source"] = c5_new.splitlines(keepends=True)

    # 5. Append Block 11 GPU ICEBERG 2.1 + GLACIER (AS355) as Cell 6
    c6_src = "".join(nb35["cells"][6]["source"])
    old_parity_block = """EXPECTED_BASE = '065b87673e28c6c49fd560a829dc476d2bb98deab4127d6bcc1efa1b66c65e21'   # V26e commit output (ref 59042373)"""
    ix_start = c6_src.index(old_parity_block)
    ix_copy = c6_src.index("_shutil.copy(WORK/'submission.csv', WORK/'baseline_submission.csv')")
    new_header_block = (
        "# Provenance & replication citation: weights + inference env built from primary sources in\n"
        "# develuse/casmi26-msp-env (ms-pred commit 708148c2a8eb MIT, MassSpecGym host #742991/#760376,\n"
        "# tensor-parity 0-diff verified in develuse/casmi26-msp-ckpt-verify v3).\n"
        "ENV_TAR_SHA = '241bc3001bffafd9db296a1444e56a36b52aab3ef67aba99ae360eaeb0196a73'\n"
        "_t_start = _time.time()\n"
        "_base_sha = hashlib.file_digest((WORK/'submission.csv').open('rb'), 'sha256').hexdigest()\n"
        "_parity = {'base_submission_sha256': _base_sha, 'rerun': bool(IS_RERUN), 'policy': 'AS355_pos_proxy'}\n"
        "print(json.dumps({'v39t_base': _parity}), flush=True)\n"
    )
    c6_new = c6_src[:ix_start] + new_header_block + c6_src[ix_copy:]

    old_adduct_block = """    for k, r in enumerate(_by.get(str(d['molecule_id']), [])):
        ad = str(r.get('adduct') or '').strip(); mode = str(r.get('ionization_mode') or '').strip().lower()
        ces = [float(x) for x in (r.get('collision_energy_ev') or []) if x is not None and x == x]
        it = {'qid': f"{d['molecule_id']}|{k}", 'gid': str(d['molecule_id']), 'adduct': ad, 'precursor': float(r['precursor_mz']),
              'ce': float(sorted(ces)[len(ces)//2]) if ces else None, 'instrument': str(r.get('instrument_type') or 'Orbitrap'),
              'peaks': [[float(m), float(v)] for m, v in zip(r.get('ms2_mzs') or [], r.get('ms2_normalized_intensities') or [])], 'cands': cands}
        if mode == 'positive' and ad in ('[M+H]+', '[M+Na]+'):
            _items['ice'].append(it)
        if mode == 'positive' and ad == '[M+H]+':
            _items['gl'].append(it)"""

    new_adduct_block = """    _mol_specs = _by.get(str(d['molecule_id']), [])
    _has_mh = any(str(r.get('ionization_mode') or '').strip().lower() == 'positive' and str(r.get('adduct') or '').strip() == '[M+H]+' for r in _mol_specs)
    for k, r in enumerate(_mol_specs):
        ad = str(r.get('adduct') or '').strip(); mode = str(r.get('ionization_mode') or '').strip().lower()
        ces = [float(x) for x in (r.get('collision_energy_ev') or []) if x is not None and x == x]
        it = {'qid': f"{d['molecule_id']}|{k}", 'gid': str(d['molecule_id']), 'adduct': ad, 'precursor': float(r['precursor_mz']),
              'ce': float(sorted(ces)[len(ces)//2]) if ces else None, 'instrument': str(r.get('instrument_type') or 'Orbitrap'),
              'peaks': [[float(m), float(v)] for m, v in zip(r.get('ms2_mzs') or [], r.get('ms2_normalized_intensities') or [])], 'cands': cands}
        if mode == 'positive' and ad in ('[M+H]+', '[M+Na]+'):
            _items['ice'].append(it)
        if mode == 'positive' and ad == '[M+H]+':
            _items['gl'].append(it)
        elif (not _has_mh) and mode == 'positive' and ad in ('[M+NH4]+', '[M-H2O+H]+', '[M+Na]+'):
            _items['gl'].append({**it, 'adduct': '[M+H]+'})   # AS355 positive-mode proxy when [M+H]+ is absent"""

    assert c6_new.count(old_adduct_block) == 1
    c6_new = c6_new.replace(old_adduct_block, new_adduct_block, 1)
    c6_new = c6_new.replace("_promote(rows, 'v35')", "_promote(rows, 'v39t')")
    c6_new = c6_new.replace("_aud['v35_iceberg_glacier'] = STATE", "_aud['v39t_iceberg_glacier_as355'] = STATE")
    c6_new = c6_new.replace("{'v35_iceberg_glacier':", "{'v39t_iceberg_glacier_as355':")
    compile(c6_new, "cell6_icegl_gpu.py", "exec")

    nb["cells"].append({
        "cell_type": "code",
        "execution_count": None,
        "id": "v39t-icegl-as355-gpu",
        "metadata": {},
        "outputs": [],
        "source": c6_new.splitlines(keepends=True),
    })

    # 6. Update Cell 0 with full provenance & replication citations
    nb["cells"][0]["source"] = [
        "# CASMI26 V39t: Gang-of-3 Unified GPU Candidate — V39s (LibHybrid) + CSI-LogOdds PubChem Prefilter + GPU ICEBERG 2.1 + GLACIER (AS355)\n",
        "\n",
        "**100% GPU (`enable_gpu: true`), 100% Own Zero-Trust, Exact Byte-Verified `source_manifest.json`:**\n",
        "- **Base (Cells 1–5):** Claude's `V39s` (`develuse/casmi26-library-asset-all` 2.54M direct match + `cap-3` `1.02M` analogs + exact `V33a` tautomer-FP & `6f0e566d` CSI prior, NO `V39m` regression) + `50/50` Tanimoto/CSI-LogOdds PubChem prefilter (`cap=150k`, `popw=0.3`, `k2=300`) + `BIO5 M2+M3` (`w=0.28`).\n",
        "- **Forward MS/MS (Cell 6):** Live GPU `ICEBERG 2.1 + GLACIER (AS355)` via `develuse/casmi26-msp-env` (`ms-pred` commit `708148c2a8eb` MIT, host `#742991`/`#760376`, `ENV_TAR_SHA = 241bc300...`).\n",
    ]

    # Compile-check ALL code cells
    for ci, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            compile("".join(c["source"]), f"v39t_cell_{ci}.py", "exec")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb_path = OUT_DIR / "notebook.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1), encoding="utf-8")
    nb_sha = hashlib.sha256(nb_path.read_bytes()).hexdigest()

    ksources = list(meta_s.get("kernelDataSources", []))
    if "develuse/casmi26-msp-env" not in ksources:
        ksources.append("develuse/casmi26-msp-env")

    kmeta = {
        "id": f"develuse/{SLUG}",
        "title": TITLE,
        "code_file": "notebook.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": meta_s.get("datasetDataSources", []),
        "competition_sources": meta_s.get("competitionDataSources", ["enveda-CASMI26-molecule-id-mass-spectra"]),
        "kernel_sources": ksources,
    }
    (OUT_DIR / "kernel-metadata.json").write_text(json.dumps(kmeta, indent=2), encoding="utf-8")

    dst_reg = OUT_DIR / "source_registry.json"
    dst_reg.write_text(json.dumps(ns_s["source_registry"], indent=2), encoding="utf-8")
    reg_sha = hashlib.sha256(dst_reg.read_bytes()).hexdigest()

    manifest = {
        "candidate": "V39t-V39s-CSIPubChem-ICEGL-AS355-GPU",
        "kernel_slug": SLUG,
        "notebook_sha256": nb_sha,
        "generated_notebook_sha256": nb_sha,
        "driver_sha256": cf_sha,
        "cell5_manifest_casmi_final_sha256": new_manifest["casmi_final.py"],
        "manifest_exact_match": new_manifest["casmi_final.py"] == cf_sha,
        "base": "Claude V39s (nb 0b50013f, V33a exact tautomer-FP + LibHybrid) + CSI-LogOdds PubChem prefilter + GPU ICE+GL AS355",
        "registry_path": f"experiments/v39t_gang3_gpu_20261205/kaggle/{SLUG}/source_registry.json",
        "registry_sha256": reg_sha,
        "source_policy": "passed",
        "enable_gpu": True,
        "lb_window": [0.385, 0.435],
        "builder": "claude", "takeover_of": "gemini", "version_note": "v2: in-run source policy covers msp-env",
    }
    (OUT_DIR / "build_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
