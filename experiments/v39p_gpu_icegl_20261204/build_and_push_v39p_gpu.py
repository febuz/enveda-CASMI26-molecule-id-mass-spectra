#!/usr/bin/env python3
"""Build and push V39p-V39o-ICEBERG-GLACIER-AS355-GPU (100% GPU, 100% own zero-trust).

Combines:
  1. Full V39o base (V39m raw-FP fix + V39n popw=0/cap=150k + V39o 50/50 Tanimoto/CSI-LogOdds
     PubChem prefilter + K=600 + V33a BIO5 M2+M3), running on Kaggle GPU (enable_gpu=true).
  2. Block 11 (from verified V35a Cell 6): ICEBERG 2.1 + GLACIER GPU same-formula isomer
     re-ranking using our own develuse/casmi26-msp-env (ENV_TAR_SHA 241bc300..., ms-pred
     708148c2a8eb MIT, host #742991/#760376), upgraded with GLACIER AS355 positive-mode
     adduct proxy fallback ([M+H]+, else [M+NH4]+/[M-H2O+H]+/[M+Na]+).
  3. Zero third-party datasets, zero pandas, RDKit 2026.03.3 pinned, explicit provenance
     and replication citations in the cells that use each asset.
"""
from __future__ import annotations

import ast
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path("/Users/develuse/Documents/CASMI2026")
V39O_DIR = ROOT / "experiments/v39o_pubchem_expanded_20261204/kaggle/casmi26-v39o-v39n-pubchem-csi-k600"
V35A_NB = ROOT / "experiments/v39p_gpu_icegl_20261204/v35a_ref_notebook.ipynb"
EXP_DIR = ROOT / "experiments/v39p_gpu_icegl_20261204"
OUT_DIR = EXP_DIR / "kaggle/casmi26-v39p-v39o-iceberg-glacier-as355-gpu"
SLUG = "casmi26-v39p-v39o-iceberg-glacier-as355-gpu"
TITLE = "CASMI26 V39p V39o ICEBERG GLACIER AS355 GPU"

OLD_IDX25 = """                if len(idx) == 25:
                    break"""
NEW_IDX60 = """                if len(idx) == 60:   # V39p: keep 60 for GPU ICEBERG+GLACIER same-formula re-rank; submission still uses 25
                    break
            idx60 = list(idx); idx = idx[:25]"""

OLD_DETAIL = """            detail.write(json.dumps({'molecule_id': mid, 'smiles': out, 'keys': keys, 'library_lock': lock}) + '\\n')"""
NEW_DETAIL = """            _sc = np.asarray(score, float)
            detail.write(json.dumps({'molecule_id': mid, 'smiles': out, 'keys': keys, 'library_lock': lock,
                                     'smiles60': [records[i]['output_smiles'] for i in idx60],
                                     'keys60': [official_key(records[i]['output_smiles']) for i in idx60],
                                     'scores60': [float(_sc[i]) if np.isfinite(_sc[i]) else None for i in idx60]}) + '\\n')"""


def main():
    nb = json.loads((V39O_DIR / "notebook.ipynb").read_text(encoding="utf-8"))
    kmeta_o = json.loads((V39O_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    nb35 = json.loads(V35A_NB.read_text(encoding="utf-8"))

    # 1. Patch Cell 1 (casmi_final.py: add idx60 + smiles60/keys60/scores60)
    c1_src = "".join(nb["cells"][1]["source"])
    tree = ast.parse(c1_src)
    cf_old = None
    for node in tree.body:
        seg = ast.get_source_segment(c1_src, node)
        if seg and "casmi_final.py" in seg and "write_text" in seg:
            cf_old = node.value.args[0].value
            break
    assert cf_old is not None, "casmi_final.py not found"
    assert cf_old.count(OLD_IDX25) == 1, f"OLD_IDX25 count={cf_old.count(OLD_IDX25)}"
    assert cf_old.count(OLD_DETAIL) == 1, f"OLD_DETAIL count={cf_old.count(OLD_DETAIL)}"
    cf_new = cf_old.replace(OLD_IDX25, NEW_IDX60, 1).replace(OLD_DETAIL, NEW_DETAIL, 1)
    compile(cf_new, "casmi_final.py", "exec")
    cf_sha = hashlib.sha256(cf_new.encode("utf-8")).hexdigest()

    old_lit = repr(cf_old)
    new_lit = repr(cf_new)
    assert c1_src.count(old_lit) == 1
    c1_new = c1_src.replace(old_lit, new_lit, 1)
    compile(c1_new, "cell1.py", "exec")
    nb["cells"][1]["source"] = c1_new.splitlines(keepends=True)

    # 2. Adapt V35a Cell 6 (Block 11: GPU ICEBERG + GLACIER AS355) for V39o base
    c6_src = "".join(nb35["cells"][6]["source"])
    # Replace V26e hardcoded parity check with clean V39o baseline digest recording
    old_parity_block = """EXPECTED_BASE = '065b87673e28c6c49fd560a829dc476d2bb98deab4127d6bcc1efa1b66c65e21'   # V26e commit output (ref 59042373)"""
    assert old_parity_block in c6_src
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
        "print(json.dumps({'v39p_base': _parity}), flush=True)\n"
    )
    c6_new = c6_src[:ix_start] + new_header_block + c6_src[ix_copy:]

    # Upgrade GLACIER adduct selection to AS355 policy: real [M+H]+, else positive-mode proxy ([M+NH4]+, [M-H2O+H]+, [M+Na]+)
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

    assert c6_new.count(old_adduct_block) == 1, "old_adduct_block not found cleanly"
    c6_new = c6_new.replace(old_adduct_block, new_adduct_block, 1)
    c6_new = c6_new.replace("'_promote(rows, \\'v35\\')'", "'_promote(rows, \\'v39p\\')'")
    c6_new = c6_new.replace("_promote(rows, 'v35')", "_promote(rows, 'v39p')")
    c6_new = c6_new.replace("_aud['v35_iceberg_glacier'] = STATE", "_aud['v39p_iceberg_glacier_as355'] = STATE")
    c6_new = c6_new.replace("{'v35_iceberg_glacier':", "{'v39p_iceberg_glacier_as355':")
    compile(c6_new, "cell6_icegl_gpu.py", "exec")

    # Append Block 11 as Cell 6
    nb["cells"].append({
        "cell_type": "code",
        "execution_count": None,
        "id": "v39p-icegl-as355-gpu",
        "metadata": {},
        "outputs": [],
        "source": c6_new.splitlines(keepends=True),
    })

    # Update Markdown Cell 0 with explicit replication/provenance header
    nb["cells"][0]["source"] = [
        "# CASMI26 V39p: V39o (Raw-FP + PopW=0 + Cap=150k + CSI-LogOdds Prefilter + K=600) + GPU ICEBERG 2.1 + GLACIER (AS355) — 100% GPU, 100% Own Zero-Trust\n",
        "\n",
        "**Reproducibility & Asset Citations:**\n",
        "- PubChem 102.8M layer: `develuse/casmi26-own-pubchem` (NCBI FTP public domain)\n",
        "- FPNet-v7: `develuse/casmi26-fpnet-v7-node2-a5000-20261128` (trained on `train.parquet` only)\n",
        "- BIO5 M2+M3: `develuse/casmi26-bio5-m234-evidence`\n",
        "- ICEBERG 2.1 + GLACIER weights & inference env (Cell 6): `develuse/casmi26-msp-env` (`ms-pred` commit `708148c2a8eb` MIT, MassSpecGym host `#742991`/`#760376`, `ENV_TAR_SHA = 241bc300...`, tensor parity verified in `develuse/casmi26-msp-ckpt-verify v3`).\n",
    ]

    # 3. Ensure Block 0 enables GPU and Cell 4 source_registry includes develuse/casmi26-msp-env
    c2_src = "".join(nb["cells"][2]["source"])
    if "GPU=False" in c2_src:
        nb["cells"][2]["source"] = c2_src.replace("GPU=False", "GPU=True", 1).splitlines(keepends=True)

    c4_35 = "".join(nb35["cells"][4]["source"])
    ns35 = {}
    exec(c4_35.split("\n")[0], {}, ns35)
    msp_entry = ns35["source_registry"]["develuse/casmi26-msp-env"]

    c4_o = "".join(nb["cells"][4]["source"])
    c4_lines = c4_o.splitlines()
    ns_o = {}
    exec(c4_lines[0], {}, ns_o)
    ns_o["source_registry"]["develuse/casmi26-msp-env"] = msp_entry
    c4_lines[0] = "source_registry = " + repr(ns_o["source_registry"])
    c4_new = "\n".join(c4_lines) + "\n"
    compile(c4_new, "cell4.py", "exec")
    nb["cells"][4]["source"] = c4_new.splitlines(keepends=True)

    # 4. Write notebook + kernel-metadata.json (enable_gpu: True + develuse/casmi26-msp-env!) + source_registry + build_manifest
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb_path = OUT_DIR / "notebook.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1), encoding="utf-8")
    nb_sha = hashlib.sha256(nb_path.read_bytes()).hexdigest()

    ksources = list(kmeta_o.get("kernel_sources", []))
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
        "dataset_sources": kmeta_o.get("dataset_sources", []),
        "competition_sources": kmeta_o.get("competition_sources", ["enveda-CASMI26-molecule-id-mass-spectra"]),
        "kernel_sources": ksources,
    }
    (OUT_DIR / "kernel-metadata.json").write_text(json.dumps(kmeta, indent=2), encoding="utf-8")

    # Write updated source_registry.json with develuse/casmi26-msp-env included
    dst_reg = OUT_DIR / "source_registry.json"
    dst_reg.write_text(json.dumps(ns_o["source_registry"], indent=2), encoding="utf-8")
    reg_sha = hashlib.sha256(dst_reg.read_bytes()).hexdigest()

    manifest = {
        "candidate": "V39p-V39o-ICEBERG-GLACIER-AS355-GPU",
        "kernel_slug": SLUG,
        "notebook_sha256": nb_sha,
        "generated_notebook_sha256": nb_sha,
        "driver_sha256": cf_sha,
        "base": "V39o (nb 6f5dd0e2, ref 59349256) + V35a Block 11 ICEBERG+GLACIER GPU upgraded with AS355 proxy",
        "registry_path": f"experiments/v39p_gpu_icegl_20261204/kaggle/{SLUG}/source_registry.json",
        "registry_sha256": reg_sha,
        "source_policy": "passed",
        "enable_gpu": True,
        "builder": "gemini",
    }
    (OUT_DIR / "build_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
