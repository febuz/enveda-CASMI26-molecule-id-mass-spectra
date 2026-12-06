#!/usr/bin/env python3
"""Arm A4 OFAT Screen: FIORA OS v1.0.0 (BAMeScience/fiora, MIT, MSnLib v7, 0 NIST) on FRESHDEV Top-60.

Pre-registered evaluation (experiments/five_atlases_ofat_20261204/PREREGISTRATION.md):
  - Evaluates FIORA OS v1.0.0 (forward MS/MS GNN, trained on MSnLib v7 CC-BY 4.0, 0 NIST)
    on FRESHDEV Top-60 (v35_base.parquet, sha fee11bf7..., 600 groups / 300 identities).
  - Exact panel query binding: binds each gid to its exact qid row indices in train.parquet
    as recorded in scores_ice.jsonl / scores_gl.jsonl (472 gids / 944 exact spectra).
  - Zero pandas in main process; isolated fiora venv invoked via CSV/MGF subprocess interface.
  - Pinned FIORA commit + explicit --model checkpoint + verified SHA-256 & params lineage.
  - Equal-coverage shuffled-query control (union of real + deranged query jobs).
  - Measures against B0 = P1 (V26e + BIO5) and B1 = P1 + 0.5*ICE + 0.5*GL, plus
    non-MSG (truth_in_msg == False) and non-MSnLib v7 (Zenodo 16984129) strata.

Usage:
  Colab GPU (full):
    python3 run_fiora_a4_screen.py --out /content/fiora_a4/fiora_a4_report.json
  Remote CPU interface/coverage smoke (e.g. 5 gids):
    python3 run_fiora_a4_screen.py --max-gids 5 --skip-msnlib-download --dev cpu \
      --data-dir /mnt/pmem1/casmi26/review_bio_ice_interaction_20261201 \
      --train-parquet /media/knight2/claude-data/knight1/casmi26_fgn/data/train.parquet \
      --work-dir /tmp/fiora_a4_smoke --out /tmp/fiora_a4_smoke/smoke_report.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

T0 = time.monotonic()

FIORA_REPO_URL = "https://github.com/BAMeScience/fiora.git"
FIORA_COMMIT = "e19ef82c9a6cb9dbac92bce23e914008f1aeb44e"
FIORA_MODEL_REL = "fiora/resources/models/fiora_OS_v1.0.0.pt"
FIORA_PARAMS_REL = "fiora/resources/models/fiora_OS_v1.0.0_params.json"
MSNLIB_ZENODO_ID = "16984129"

SH_REQUIRED = {
    "train.parquet": "9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98",
    "v35_base.parquet": "fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba",
    "m2_enzyme_orthology.parquet": "a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c",
    "m3_molecule_alphafold.parquet": "76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01",
    "scores_ice.jsonl": "21dc8591618a2a364b58452324ec833756a1212dcfbdda5dea8141a2e4721da9",
    "scores_gl.jsonl": "8503a311459e00e8476a0b5e922ce1b68baef0b124304601b245e110bdbc31c7",
}

W_COMP = {"class1": 0.25, "class2": 0.20, "class3": 0.55}
SEED = 20261124


def log(**kw):
    kw["t"] = round(time.monotonic() - T0, 1)
    print(json.dumps(kw), flush=True)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(8 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def ensure_main_deps():
    need = []
    for mod, pkg in (("numpy", "numpy"), ("pyarrow", "pyarrow")):
        try:
            __import__(mod)
        except ImportError:
            need.append(pkg)
    if need:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", *need], check=True)


def ensure_isolated_fiora(work_dir: Path):
    """Clone pinned BAMeScience/fiora and install into an isolated venv (no pandas in main)."""
    work_dir.mkdir(parents=True, exist_ok=True)
    repo = work_dir / "fiora"
    if not repo.exists():
        subprocess.run(["git", "init", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", FIORA_REPO_URL], check=True)
    subprocess.run(["git", "-C", str(repo), "fetch", "--depth", "1", "origin", FIORA_COMMIT], check=True)
    subprocess.run(["git", "-C", str(repo), "checkout", "-q", FIORA_COMMIT], check=True)
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    assert head == FIORA_COMMIT, f"FIORA commit mismatch: {head} != {FIORA_COMMIT}"

    model_pt = repo / FIORA_MODEL_REL
    params_json = repo / FIORA_PARAMS_REL
    assert model_pt.exists(), f"Missing FIORA checkpoint: {model_pt}"
    assert params_json.exists(), f"Missing FIORA params: {params_json}"
    model_sha = sha256_file(model_pt)
    params_sha = sha256_file(params_json)
    params_data = json.loads(params_json.read_text(encoding="utf-8"))

    venv_dir = work_dir / "fiora_venv"
    fiora_bin = venv_dir / "bin" / "fiora-predict"
    if not fiora_bin.exists():
        subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", str(venv_dir)], check=True)
        pip_bin = venv_dir / "bin" / "pip"
        subprocess.run([str(pip_bin), "install", "-q", "-e", str(repo)], check=True)
    assert fiora_bin.exists(), f"fiora-predict missing in {venv_dir}"

    lineage = {
        "repo_url": FIORA_REPO_URL,
        "pinned_commit": FIORA_COMMIT,
        "verified_head": head,
        "model_path": str(model_pt),
        "model_bytes": model_pt.stat().st_size,
        "model_sha256": model_sha,
        "params_sha256": params_sha,
        "params_summary": {
            k: params_data.get(k)
            for k in ("version", "training_data", "rt_supported", "ccs_supported", "disclaimer")
            if k in params_data
        },
    }
    return fiora_bin, model_pt, lineage


def ensure_kaggle_data(data_dir: Path, train_override: Path | None):
    data_dir.mkdir(parents=True, exist_ok=True)
    tok = Path.home() / ".kaggle/access_token"
    if tok.exists() and not os.environ.get("KAGGLE_API_TOKEN"):
        os.environ["KAGGLE_API_TOKEN"] = tok.read_text().strip()

    # Support flat proxy dir (e.g. /mnt/pmem1/casmi26/review_bio_ice_interaction_20261201) or nested proxy_bio_ice
    if (data_dir / "v35_base.parquet").exists():
        proxy_dir = data_dir
    else:
        proxy_dir = data_dir / "proxy_bio_ice"
        proxy_dir.mkdir(exist_ok=True)
    train_pq = train_override if train_override is not None else (data_dir / "train.parquet")

    need_train = not train_pq.exists()
    need_proxy = not all((proxy_dir / fn).exists() for fn in (
        "v35_base.parquet", "m2_enzyme_orthology.parquet", "m3_molecule_alphafold.parquet",
        "scores_ice.jsonl", "scores_gl.jsonl",
    ))
    if need_train or need_proxy:
        try:
            from kaggle.api.kaggle_api_extended import KaggleApi
        except ImportError:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "kaggle==2.2.5"], check=True)
            from kaggle.api.kaggle_api_extended import KaggleApi
        api = KaggleApi()
        api.authenticate()
        if need_train:
            api.competition_download_file(
                "enveda-CASMI26-molecule-id-mass-spectra", "train.parquet",
                path=str(train_pq.parent), quiet=True,
            )
            for z in train_pq.parent.glob("*.zip"):
                zipfile.ZipFile(z).extractall(train_pq.parent)
                z.unlink()
        if need_proxy:
            api.dataset_download_files(
                "develuse/casmi26-bio-ice-interaction-inputs-20261201",
                path=str(proxy_dir), unzip=True, quiet=True,
            )
    return train_pq, proxy_dir


def load_msnlib_ik14(cache_path: Path, skip_download: bool):
    """Fetch MSnLib v7 (Zenodo 16984129) InChIKey14 set from .mgf files for external generalization stratum."""
    if cache_path.exists():
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        return set(data["ik14"]), {"checked": True, "source": "cache", "sha256": sha256_file(cache_path), "n_ik14": len(data["ik14"])}
    if skip_download:
        return None, {"checked": False, "reason": "skip_msnlib_download"}

    req = urllib.request.Request(
        f"https://zenodo.org/api/records/{MSNLIB_ZENODO_ID}",
        headers={"User-Agent": "casmi26-a4-fiora-screen/1.0"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        rec = json.loads(resp.read().decode("utf-8"))

    mgf_files = [f for f in rec.get("files", []) if f["key"].endswith(".mgf")]
    ik14 = set()
    ik_re = re.compile(r"INCHIKEY=([A-Z]{14})")
    parsed_files = []
    for fmeta in mgf_files:
        url = fmeta["links"]["self"]
        f_req = urllib.request.Request(url, headers={"User-Agent": "casmi26-a4-fiora-screen/1.0"})
        with urllib.request.urlopen(f_req, timeout=300) as r:
            for raw in r:
                line = raw.decode("utf-8", errors="ignore")
                if "INCHIKEY=" in line:
                    m = ik_re.search(line)
                    if m:
                        ik14.add(m.group(1))
        parsed_files.append(fmeta["key"])
    payload = {"zenodo_id": MSNLIB_ZENODO_ID, "files": parsed_files, "ik14": sorted(ik14)}
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(payload), encoding="utf-8")
    return ik14, {"checked": True, "source": f"zenodo:{MSNLIB_ZENODO_ID}", "files": len(parsed_files), "sha256": sha256_file(cache_path), "n_ik14": len(ik14)}


def cosine_sim(p1, p2, tol=0.015) -> float:
    if not p1 or not p2:
        return 0.0
    import numpy as np
    a = np.asarray(p1, dtype=np.float64)
    b = np.asarray(p2, dtype=np.float64)
    na = math.sqrt(float((a[:, 1] ** 2).sum()))
    nb = math.sqrt(float((b[:, 1] ** 2).sum()))
    if na <= 0.0 or nb <= 0.0:
        return 0.0
    a = a[np.argsort(a[:, 0])]
    b = b[np.argsort(b[:, 0])]
    i = j = 0
    dot = 0.0
    while i < len(a) and j < len(b):
        dm = a[i, 0] - b[j, 0]
        if abs(dm) <= tol:
            dot += a[i, 1] * b[j, 1]
            i += 1
            j += 1
        elif dm < 0:
            i += 1
        else:
            j += 1
    return float(dot / (na * nb))


def parse_mgf(mgf_path: Path):
    out = {}
    title = None
    peaks = []
    with mgf_path.open("r", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            s = line.strip()
            if s == "BEGIN IONS":
                title = None
                peaks = []
            elif s.startswith("TITLE="):
                title = s.split("=", 1)[1].strip()
            elif s == "END IONS":
                if title is not None:
                    out[title] = peaks
            elif s and s[0].isdigit():
                parts = s.split()
                if len(parts) >= 2:
                    try:
                        peaks.append((float(parts[0]), math.sqrt(max(float(parts[1]), 0.0))))
                    except ValueError:
                        pass
    return out


def _z(vals):
    ok = [v for v in vals if v is not None and math.isfinite(v)]
    if len(ok) < 2:
        return [0.0] * len(vals)
    mu = sum(ok) / len(ok)
    sd = math.sqrt(sum((v - mu) ** 2 for v in ok) / len(ok)) + 1e-9
    return [((v - mu) / sd if (v is not None and math.isfinite(v)) else 0.0) for v in vals]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", type=Path, default=Path("/content/fiora_a4"))
    ap.add_argument("--data-dir", type=Path, default=Path("/content/p12/data"))
    ap.add_argument("--train-parquet", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=Path("/content/fiora_a4/fiora_a4_report.json"))
    ap.add_argument("--dev", type=str, default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--max-gids", type=int, default=0, help="If >0, restrict FIORA scoring to first N bound gids (CPU smoke)")
    ap.add_argument("--skip-msnlib-download", action="store_true")
    args = ap.parse_args()

    ensure_main_deps()
    import numpy as np
    import pyarrow.parquet as pq

    fiora_bin, model_pt, fiora_lineage = ensure_isolated_fiora(args.work_dir)
    train_pq, proxy_dir = ensure_kaggle_data(args.data_dir, args.train_parquet)
    for fn, exp_sha in SH_REQUIRED.items():
        p = train_pq if fn == "train.parquet" else (proxy_dir / fn)
        got = sha256_file(p)
        assert got == exp_sha, f"SHA mismatch {fn}: {got} != {exp_sha}"

    dev = args.dev
    if dev == "auto":
        try:
            import torch
            dev = "cuda" if torch.cuda.is_available() else "cpu"
        except Exception:
            dev = "cpu"
    log(stage="init", device=dev, fiora_commit=FIORA_COMMIT[:12], script_sha=sha256_file(Path(__file__))[:12])

    # 1. Load FRESHDEV proxy via pyarrow (zero pandas in main process)
    v35_tbl = pq.read_table(
        proxy_dir / "v35_base.parquet",
        columns=["gid", "key", "cls", "label", "cand_key", "smiles", "sc", "rank", "formula", "truth_in_msg"],
    )
    rows_raw = list(zip(
        v35_tbl["gid"].to_pylist(),
        v35_tbl["key"].to_pylist(),
        v35_tbl["cls"].to_pylist(),
        v35_tbl["label"].to_pylist(),
        v35_tbl["cand_key"].to_pylist(),
        v35_tbl["smiles"].to_pylist(),
        v35_tbl["sc"].to_pylist(),
        v35_tbl["rank"].to_pylist(),
        v35_tbl["formula"].to_pylist(),
        v35_tbl["truth_in_msg"].to_pylist(),
    ))
    rows_raw.sort(key=lambda r: (r[0], r[7]))
    gids = [r[0] for r in rows_raw]
    qkeys_col = [r[1] for r in rows_raw]
    cls_ = [r[2] for r in rows_raw]
    lab = np.asarray([r[3] for r in rows_raw], dtype=np.int64)
    cks = [r[4] for r in rows_raw]
    smis = [r[5] for r in rows_raw]
    sc = np.asarray([r[6] for r in rows_raw], dtype=np.float64)
    fms = [r[8] for r in rows_raw]
    t_in_msg = [bool(r[9]) for r in rows_raw]

    m2, m3 = {}, {}
    m2_tbl = pq.read_table(proxy_dir / "m2_enzyme_orthology.parquet")
    for ik14, hub, ne, sec_b in zip(
        m2_tbl["ik14"].to_pylist(),
        m2_tbl["is_hub_cofactor"].to_pylist(),
        m2_tbl["n_sprot_enzymes"].to_pylist(),
        m2_tbl["is_secondary_metab_ec"].to_pylist(),
    ):
        hub = bool(hub)
        ne = int(ne)
        sec = 1.0 if sec_b else 0.0
        m2[ik14] = (math.tanh(0.30 * math.log1p(ne) + 0.35 * sec) if not hub else 0.10) * (
            (0.85 if ne > 0 else 0.55) if not hub else 0.15
        )
    m3_tbl = pq.read_table(proxy_dir / "m3_molecule_alphafold.parquet")
    for ik14, mgp, mfvh, has_af, rmsd, clash in zip(
        m3_tbl["ik14"].to_pylist(),
        m3_tbl["max_global_plddt"].to_pylist(),
        m3_tbl["max_frac_plddt_very_high"].to_pylist(),
        m3_tbl["has_afill_pocket"].to_pylist(),
        m3_tbl["min_afill_local_rmsd"].to_pylist(),
        m3_tbl["min_afill_clash_count"].to_pylist(),
    ):
        sq = float(mgp) / 100.0 * (0.5 + 0.5 * float(mfvh))
        pb = 0.0
        if has_af and rmsd is not None:
            pb = 0.35 * math.exp(-max(float(rmsd), 0.0)) / (1.0 + 0.25 * max(int(clash or 0), 0))
        m3[ik14] = min(max(sq * 0.65 + pb, 0.0), 1.0) * (0.90 if has_af else 0.65)

    by = defaultdict(list)
    for i, g in enumerate(gids):
        by[g].append(i)
    key_of = {g: (qkeys_col[idx[0]], cls_[idx[0]]) for g, idx in by.items()}
    in_msg_of = {g: t_in_msg[idx[0]] for g, idx in by.items()}

    bio = np.zeros(len(sc), np.float64)
    for g, idx in by.items():
        for i in sorted(idx, key=lambda i: (-sc[i], cks[i]))[:150]:
            bio[i] = 0.28 * (m2.get(cks[i], 0.0) + m3.get(cks[i], 0.0))
    b0 = sc + bio

    # Load ICE & GL AND extract exact gid -> qid row indices for panel query binding
    gid_to_qids = defaultdict(set)
    def _load_s(p):
        acc = defaultdict(lambda: defaultdict(list))
        with p.open("r", encoding="utf-8") as fh:
            for line in fh:
                x = json.loads(line)
                gid_to_qids[x["gid"]].add(int(x["qid"].split("|")[-1]))
                if x.get("cos") is not None:
                    acc[x["gid"]][x["smiles"]].append(float(x["cos"]))
        return {g: {s: float(np.mean(v)) for s, v in dd.items()} for g, dd in acc.items()}

    s_ice = _load_s(proxy_dir / "scores_ice.jsonl")
    s_gl = _load_s(proxy_dir / "scores_gl.jsonl")

    b1 = b0.copy()
    for g, idx in by.items():
        grp = defaultdict(list)
        for i in idx:
            if fms[i]:
                grp[fms[i]].append(i)
        ice_g, gl_g = s_ice.get(g, {}), s_gl.get(g, {})
        for f, ix in grp.items():
            if len(ix) < 2:
                continue
            vi = [ice_g.get(smis[i]) for i in ix]
            vg = [gl_g.get(smis[i]) for i in ix]
            if sum(v is not None for v in vi) + sum(v is not None for v in vg) < 2:
                continue
            zb, zi, zg = _z([b0[i] for i in ix]), _z(vi), _z(vg)
            vals_sorted = sorted([b0[i] for i in ix], reverse=True)
            fused = [a + 0.5 * b + 0.5 * c for a, b, c in zip(zb, zi, zg)]
            ord_ix = [ix[k] for k in sorted(range(len(ix)), key=lambda k: (-fused[k], k))]
            for slot_i, val in zip(ord_ix, vals_sorted):
                b1[slot_i] = val

    # 2. Extract exact bound qid spectra from train.parquet (never all spectra of an identity)
    bound_gids = sorted(g for g in by if gid_to_qids.get(g))
    if args.max_gids > 0:
        bound_gids = bound_gids[:args.max_gids]
    target_qids = sorted({qid for g in bound_gids for qid in gid_to_qids[g]})
    target_arr = np.asarray(target_qids, dtype=np.int64)

    SUPPORTED = {"[M+H]+", "[M-H]-", "[M]+", "[M]-"}
    qid_specs = {}  # qid -> (adduct, ce, instrument_type, peaks)
    off = 0
    cols = ["inchikey14", "adduct", "ionization_mode", "instrument_type", "collision_energy_ev", "ms2_mzs", "ms2_normalized_intensities"]
    for batch in pq.ParquetFile(train_pq).iter_batches(batch_size=65536, columns=cols):
        lo = int(np.searchsorted(target_arr, off))
        hi = int(np.searchsorted(target_arr, off + len(batch)))
        if hi > lo:
            rel = target_arr[lo:hi] - off
            sub = batch.take(rel)
            d_sub = sub.to_pydict()
            for k, qid in enumerate(target_arr[lo:hi].tolist()):
                ad = str(d_sub["adduct"][k] or "").strip()
                md = str(d_sub["ionization_mode"][k] or "").strip().lower()
                if ad not in SUPPORTED:
                    ad = "[M+H]+" if md.startswith("pos") else "[M-H]-"
                ce_v = d_sub["collision_energy_ev"][k]
                if isinstance(ce_v, list):
                    vals = [float(x) for x in ce_v if x is not None and math.isfinite(float(x))]
                    ce = sum(vals) / len(vals) if vals else 25.0
                elif ce_v is not None and math.isfinite(float(ce_v)):
                    ce = float(ce_v)
                else:
                    ce = 25.0
                ce = round(min(max(ce, 5.0), 80.0), 1)
                inst = str(d_sub["instrument_type"][k] or "HCD").strip() or "HCD"
                mzs = d_sub["ms2_mzs"][k]
                ints = d_sub["ms2_normalized_intensities"][k]
                if mzs and ints:
                    pks = [(float(mz), math.sqrt(max(float(it), 0.0))) for mz, it in zip(mzs, ints) if mz is not None and it is not None and it > 0]
                    if len(pks) >= 3:
                        qid_specs[qid] = (ad, ce, inst, pks)
        off += len(batch)
    log(stage="query_spectra_bound", bound_gids=len(bound_gids), target_qids=len(target_qids), loaded_qids=len(qid_specs))

    # 3. Deterministic derangement for equal-coverage shuffled-query control
    rng_shuf = np.random.default_rng(SEED + 99)
    perm_idx = rng_shuf.permutation(len(bound_gids)).tolist()
    for i in range(len(perm_idx)):
        if perm_idx[i] == i and len(perm_idx) > 1:
            j = (i + 1) % len(perm_idx)
            perm_idx[i], perm_idx[j] = perm_idx[j], perm_idx[i]
    shuf_gid_map = {bound_gids[i]: bound_gids[perm_idx[i]] for i in range(len(bound_gids))}

    # Collect COMPLETE UNION of (smiles, adduct, ce) jobs across BOTH real AND shuffled queries
    uniq_jobs = {}
    for g in bound_gids:
        idx = by[g]
        grp_cnt = defaultdict(int)
        for i in idx:
            if fms[i]:
                grp_cnt[fms[i]] += 1
        cands = [smis[i] for i in idx if fms[i] and grp_cnt[fms[i]] >= 2 and smis[i]]
        for q_src in (g, shuf_gid_map[g]):
            for qid in sorted(gid_to_qids[q_src]):
                sp = qid_specs.get(qid)
                if not sp:
                    continue
                ad, ce, _inst, _pks = sp
                for sm in cands:
                    job_key = (sm, ad, ce)
                    if job_key not in uniq_jobs:
                        uniq_jobs[job_key] = f"f{len(uniq_jobs)}"
    log(stage="fiora_jobs_union", unique_predictions=len(uniq_jobs))

    # 3b. Pre-filter SMILES via isolated fiora_venv Metabolite.fragment_MOL(depth=1)
    # so disconnected salts / edge-case SMILES do not crash fiora-predict batch-wide.
    uniq_smiles = sorted({sm for sm, _ad, _ce in uniq_jobs})
    sm_in_json = args.work_dir / "fiora_smiles_in.json"
    sm_out_json = args.work_dir / "fiora_smiles_valid.json"
    sm_in_json.write_text(json.dumps(uniq_smiles), encoding="utf-8")
    fiora_py = fiora_bin.parent / "python"
    prefilter_code = (
        "import json, sys; from fiora.MOL.Metabolite import Metabolite; "
        "sms = json.load(open(sys.argv[1])); ok = []; "
        "\nfor sm in sms:\n"
        "  try:\n"
        "    m = Metabolite(sm); m.create_molecular_structure_graph(); "
        "m.compute_graph_attributes(); m.fragment_MOL(depth=1); ok.append(sm)\n"
        "  except Exception: pass\n"
        "json.dump(ok, open(sys.argv[2], 'w'))"
    )
    subprocess.run([str(fiora_py), "-c", prefilter_code, str(sm_in_json), str(sm_out_json)], check=True)
    valid_smiles = set(json.loads(sm_out_json.read_text(encoding="utf-8")))
    filtered_jobs = {k: v for k, v in uniq_jobs.items() if k[0] in valid_smiles}
    log(stage="fiora_prefilter", unique_smiles=len(uniq_smiles), valid_smiles=len(valid_smiles), filtered_jobs=len(filtered_jobs))

    # 4. Run isolated fiora-predict with explicit --model
    in_csv = args.work_dir / "fiora_in.csv"
    out_mgf = args.work_dir / "fiora_out.mgf"
    with in_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Name", "SMILES", "Precursor_type", "CE", "Instrument_type"])
        for (sm, ad, ce), nm in filtered_jobs.items():
            w.writerow([nm, sm, ad, ce, "HCD"])

    t_pred = time.monotonic()
    subprocess.run(
        [str(fiora_bin), "--model", str(model_pt), "-i", str(in_csv), "-o", str(out_mgf), "--dev", dev, "--no-rt", "--no-ccs"],
        check=True,
    )
    preds = parse_mgf(out_mgf)
    log(stage="fiora_predict_done", requested=len(filtered_jobs), predicted=len(preds), seconds=round(time.monotonic() - t_pred, 1))

    # 5. Score real and shuffled queries + enforce equal-coverage check
    def score_arm(use_shuffled: bool):
        out = np.full(len(sc), np.nan, np.float64)
        missing_jobs = 0
        total_jobs = 0
        for g in bound_gids:
            q_src = shuf_gid_map[g] if use_shuffled else g
            specs = [qid_specs[qid] for qid in sorted(gid_to_qids[q_src]) if qid in qid_specs]
            if not specs:
                continue
            for i in by[g]:
                sm = smis[i]
                if not sm:
                    continue
                sims = []
                for ad, ce, _inst, qpks in specs:
                    total_jobs += 1
                    nm = uniq_jobs.get((sm, ad, ce))
                    if nm and nm in preds:
                        sims.append(cosine_sim(qpks, preds[nm]))
                    else:
                        missing_jobs += 1
                if sims:
                    out[i] = float(np.mean(sims))
        return out, total_jobs, missing_jobs

    real_s, real_tot_jobs, real_miss_jobs = score_arm(False)
    shuf_s, shuf_tot_jobs, shuf_miss_jobs = score_arm(True)
    # Mask to common finite rows if any SMILES failed for one adduct/CE so control cannot measure missingness
    both_ok = np.isfinite(real_s) & np.isfinite(shuf_s)
    real_eq = np.where(both_ok, real_s, np.nan)
    shuf_eq = np.where(both_ok, shuf_s, np.nan)

    # 6. Paired evaluation + strata (all_600, bound_gids, non_msg, non_msnlib)
    msnlib_ik14, msnlib_meta = load_msnlib_ik14(args.work_dir / "msnlib_v7_ik14.json", args.skip_msnlib_download)

    def rr_keys(scores_arr, allowed_gids=None):
        per = defaultdict(list)
        for g, idx in by.items():
            if allowed_gids is not None and g not in allowed_gids:
                continue
            order = sorted(idx, key=lambda i: (-scores_arr[i], cks[i]))
            r = 0.0
            for k, i in enumerate(order[:25]):
                if lab[i] == 1:
                    r = 1.0 / (k + 1)
                    break
            per[key_of[g]].append(r)
        return {kc: float(np.mean(v)) for kc, v in per.items()}

    def paired_boot(r_new, r_ref, boot=4000):
        rng = np.random.default_rng(SEED)
        ks = sorted(r_new)
        if not ks:
            return {"d_wcomp": 0.0, "lo90": 0.0, "hi90": 0.0, "d_class": {}, "n": {}}
        byc = defaultdict(list)
        for kc in ks:
            byc[kc[1]].append(r_new[kc] - r_ref[kc])
        pres = [c for c in W_COMP if byc.get(c)]
        w_sum = sum(W_COMP[c] for c in pres) or 1.0
        arr = {c: np.asarray(byc[c]) for c in pres}
        bt = np.asarray([sum((W_COMP[c] / w_sum) * rng.choice(arr[c], len(arr[c])).mean() for c in pres) for _ in range(boot)])
        return {
            "d_wcomp": round(sum((W_COMP[c] / w_sum) * float(arr[c].mean()) for c in pres), 5),
            "lo90": round(float(np.quantile(bt, 0.05)), 5),
            "hi90": round(float(np.quantile(bt, 0.95)), 5),
            "d_class": {c: round(float(arr[c].mean()), 5) for c in pres},
            "n": {c: len(arr[c]) for c in pres},
        }

    def fuse_z(base_s, arm_s, w=0.50):
        out = base_s.copy()
        for g in bound_gids:
            idx = by[g]
            if not np.isfinite(arm_s[idx]).any():
                continue
            grp = defaultdict(list)
            for i in idx:
                if fms[i]:
                    grp[fms[i]].append(i)
            for f, ix in grp.items():
                if len(ix) < 2:
                    continue
                va = [float(arm_s[i]) if np.isfinite(arm_s[i]) else None for i in ix]
                if sum(v is not None for v in va) < 2:
                    continue
                zb, za = _z([base_s[i] for i in ix]), _z(va)
                vals_sorted = sorted([base_s[i] for i in ix], reverse=True)
                fused = [a + w * b for a, b in zip(zb, za)]
                ord_ix = [ix[k] for k in sorted(range(len(ix)), key=lambda k: (-fused[k], k))]
                for slot_i, val in zip(ord_ix, vals_sorted):
                    out[slot_i] = val
        return out

    bound_set = set(bound_gids)
    strata = {
        "all_600": None,
        "bound_gids": bound_set,
        "bound_non_msg": {g for g in bound_set if not in_msg_of[g]},
    }
    if msnlib_ik14 is not None:
        strata["bound_non_msnlib"] = {g for g in bound_set if key_of[g][0] not in msnlib_ik14}
        strata["bound_non_msg_non_msnlib"] = {g for g in bound_set if (not in_msg_of[g]) and (key_of[g][0] not in msnlib_ik14)}

    res = {}
    for w in (0.25, 0.50):
        w_key = f"w{int(w*100):02d}"
        res[w_key] = {}
        f_real_b0 = fuse_z(b0, real_eq, w=w)
        f_shuf_b0 = fuse_z(b0, shuf_eq, w=w)
        f_real_b1 = fuse_z(b1, real_eq, w=w)
        for st_name, st_gids in strata.items():
            rb0, rb1 = rr_keys(b0, st_gids), rr_keys(b1, st_gids)
            rr0 = rr_keys(f_real_b0, st_gids)
            rs0 = rr_keys(f_shuf_b0, st_gids)
            rr1 = rr_keys(f_real_b1, st_gids)
            res[w_key][st_name] = {
                "real_vs_B0": paired_boot(rr0, rb0),
                "shuf_vs_B0": paired_boot(rs0, rb0),
                "net_real_minus_shuf_B0": paired_boot(rr0, rs0),
                "real_vs_B1_ICEGL": paired_boot(rr1, rb1),
            }

    report = {
        "what": "Arm A4 OFAT Screen: FIORA OS v1.0.0 (MIT, MSnLib v7, 0 NIST) on FRESHDEV Top-60",
        "scope": "exact_qid_bound_panel (472 gids / 944 qids matching scores_ice/gl)" if args.max_gids == 0 else f"cpu_smoke_max_gids_{args.max_gids}",
        "fiora_lineage": fiora_lineage,
        "msnlib_overlap": msnlib_meta,
        "inputs_sha256": SH_REQUIRED,
        "coverage": {
            "total_v35_gids": len(by),
            "bound_gids": len(bound_gids),
            "bound_qids": len(target_qids),
            "loaded_qids": len(qid_specs),
            "unique_smiles": len(uniq_smiles),
            "valid_fiora_smiles": len(valid_smiles),
            "invalid_fiora_smiles": len(uniq_smiles) - len(valid_smiles),
            "real_scored_rows": int(np.isfinite(real_s).sum()),
            "shuf_scored_rows": int(np.isfinite(shuf_s).sum()),
            "equal_scored_rows": int(both_ok.sum()),
            "real_total_jobs": real_tot_jobs,
            "real_missing_jobs": real_miss_jobs,
            "shuf_total_jobs": shuf_tot_jobs,
            "shuf_missing_jobs": shuf_miss_jobs,
        },
        "results": res,
        "seconds": round(time.monotonic() - T0, 1),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
