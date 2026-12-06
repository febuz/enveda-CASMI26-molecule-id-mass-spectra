#!/usr/bin/env python3
"""Arm A4 OFAT Screen: FIORA OS v1.0.0 (BAMeScience/fiora, MIT, MSnLib v7, 0 NIST) on FRESHDEV Top-60.

Pre-registered evaluation (experiments/five_atlases_ofat_20261204/PREREGISTRATION.md):
  - Evaluates FIORA OS v1.0.0 (forward MS/MS GNN, trained on MSnLib v7 CC-BY 4.0, 0 NIST)
    on FRESHDEV Top-60 (v35_base.parquet, sha fee11bf7..., 600 groups / 300 identities).
  - Measures against BOTH B0 = P1 (V26e + BIO5) AND B1 = P1 + 0.5*ICE + 0.5*GL (incremental!).
  - Includes mandatory shuffled-query control (net_real_minus_shuf_B0) and 4,000-draw paired
    identity bootstrap (W_COMP = {class1: 0.25, class2: 0.20, class3: 0.55}, SEED=20261124).
  - Pre-registered promotion gate: d_wcomp >= +0.004 (lo90 > 0) vs B0 AND >= +0.002 vs B1
    AND net_real_minus_shuf > +0.002.

Usage on Colab GPU (or Kaggle GPU):
  python3 run_fiora_a4_screen.py --out /content/fiora_a4/fiora_a4_report.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import subprocess
import sys
import time
import zipfile
from collections import defaultdict
from pathlib import Path

T0 = time.monotonic()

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


def ensure_fiora_and_deps(work_dir: Path):
    work_dir.mkdir(parents=True, exist_ok=True)
    need = []
    for mod, pkg in (("polars", "polars"), ("pyarrow", "pyarrow"), ("rdkit", "rdkit==2026.3.3")):
        try:
            __import__(mod)
        except ImportError:
            need.append(pkg)
    if need:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", *need], check=True)

    repo = work_dir / "fiora"
    if not repo.exists():
        subprocess.run(
            ["git", "clone", "--depth", "1", "https://github.com/BAMeScience/fiora.git", str(repo)],
            check=True,
        )
    try:
        __import__("fiora")
    except ImportError:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "-e", str(repo), "--no-deps"],
            check=True,
        )
        # Ensure torch_geometric / dependencies if missing
        for mod, pkg in (("torch_geometric", "torch_geometric"), ("scipy", "scipy"), ("pandas", "pandas")):
            try:
                __import__(mod)
            except ImportError:
                subprocess.run([sys.executable, "-m", "pip", "install", "-q", pkg], check=True)
    commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    return repo, commit


def ensure_kaggle_data(data_dir: Path):
    data_dir.mkdir(parents=True, exist_ok=True)
    tok = Path.home() / ".kaggle/access_token"
    if tok.exists() and not os.environ.get("KAGGLE_API_TOKEN"):
        os.environ["KAGGLE_API_TOKEN"] = tok.read_text().strip()

    train_pq = data_dir / "train.parquet"
    proxy_dir = data_dir / "proxy_bio_ice"
    proxy_dir.mkdir(exist_ok=True)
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
                path=str(data_dir), quiet=True,
            )
            for z in data_dir.glob("*.zip"):
                zipfile.ZipFile(z).extractall(data_dir)
                z.unlink()
        if need_proxy:
            api.dataset_download_files(
                "develuse/casmi26-bio-ice-interaction-inputs-20261201",
                path=str(proxy_dir), unzip=True, quiet=True,
            )
    return train_pq, proxy_dir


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
    # Greedy matched-peak dot product within tol Da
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
    for line in mgf_path.read_text(encoding="utf-8", errors="ignore").splitlines():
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", type=Path, default=Path("/content/fiora_a4"))
    ap.add_argument("--data-dir", type=Path, default=Path("/content/p12/data"))
    ap.add_argument("--out", type=Path, default=Path("/content/fiora_a4/fiora_a4_report.json"))
    args = ap.parse_args()

    repo, fiora_commit = ensure_fiora_and_deps(args.work_dir)
    import numpy as np
    import polars as pl
    import pyarrow.parquet as pq
    import torch

    train_pq, proxy_dir = ensure_kaggle_data(args.data_dir)
    for fn, exp_sha in SH_REQUIRED.items():
        p = train_pq if fn == "train.parquet" else (proxy_dir / fn)
        got = sha256_file(p)
        assert got == exp_sha, f"SHA mismatch {fn}: {got} != {exp_sha}"

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    log(stage="init", device=dev, fiora_commit=fiora_commit[:12], script_sha=sha256_file(Path(__file__))[:12])

    # 1. Load FRESHDEV proxy + B0 (P1 = V26e + BIO5) + B1 (P1 + 0.5*ICE + 0.5*GL)
    d = pl.read_parquet(proxy_dir / "v35_base.parquet").sort(["gid", "rank"])
    m2, m3 = {}, {}
    for r_ in pl.read_parquet(proxy_dir / "m2_enzyme_orthology.parquet").iter_rows(named=True):
        hub = bool(r_["is_hub_cofactor"])
        ne = int(r_["n_sprot_enzymes"])
        sec = 1.0 if r_["is_secondary_metab_ec"] else 0.0
        m2[r_["ik14"]] = (math.tanh(0.30 * math.log1p(ne) + 0.35 * sec) if not hub else 0.10) * (
            (0.85 if ne > 0 else 0.55) if not hub else 0.15
        )
    for r_ in pl.read_parquet(proxy_dir / "m3_molecule_alphafold.parquet").iter_rows(named=True):
        sq = float(r_["max_global_plddt"]) / 100.0 * (0.5 + 0.5 * float(r_["max_frac_plddt_very_high"]))
        pb = 0.0
        if r_["has_afill_pocket"] and r_["min_afill_local_rmsd"] is not None:
            pb = 0.35 * math.exp(-max(float(r_["min_afill_local_rmsd"]), 0.0)) / (
                1.0 + 0.25 * max(int(r_["min_afill_clash_count"] or 0), 0)
            )
        m3[r_["ik14"]] = min(max(sq * 0.65 + pb, 0.0), 1.0) * (0.90 if r_["has_afill_pocket"] else 0.65)

    gids = d["gid"].to_list()
    qkeys_col = d["key"].to_list()
    cks = d["cand_key"].to_list()
    smis = d["smiles"].to_list()
    fms = d["formula"].to_list()
    cls_ = d["cls"].to_list()
    lab = d["label"].to_numpy()
    sc = d["sc"].to_numpy().astype(np.float64)
    by = defaultdict(list)
    for i, g in enumerate(gids):
        by[g].append(i)
    key_of = {g: (qkeys_col[idx[0]], cls_[idx[0]]) for g, idx in by.items()}

    bio = np.zeros(len(sc), np.float64)
    for g, idx in by.items():
        for i in sorted(idx, key=lambda i: (-sc[i], cks[i]))[:150]:
            bio[i] = 0.28 * (m2.get(cks[i], 0.0) + m3.get(cks[i], 0.0))
    b0 = sc + bio

    def _load_s(p):
        acc = defaultdict(lambda: defaultdict(list))
        for line in p.open():
            x = json.loads(line)
            if x.get("cos") is not None:
                acc[x["gid"]][x["smiles"]].append(float(x["cos"]))
        return {g: {s: float(np.mean(v)) for s, v in dd.items()} for g, dd in acc.items()}

    s_ice = _load_s(proxy_dir / "scores_ice.jsonl")
    s_gl = _load_s(proxy_dir / "scores_gl.jsonl")

    def _z(vals):
        ok = [v for v in vals if v is not None and math.isfinite(v)]
        if len(ok) < 2:
            return [0.0] * len(vals)
        mu = sum(ok) / len(ok)
        sd = math.sqrt(sum((v - mu) ** 2 for v in ok) / len(ok)) + 1e-9
        return [((v - mu) / sd if (v is not None and math.isfinite(v)) else 0.0) for v in vals]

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

    # 2. Extract query spectra from train.parquet for uniq_qkeys
    uniq_qkeys = sorted(set(qkeys_col))
    tmeta = pl.read_parquet(
        train_pq,
        columns=["inchikey14", "adduct", "ionization_mode", "collision_energy_ev"],
    ).with_row_index("row_id")
    tmeta = tmeta.filter(pl.col("inchikey14").is_in(uniq_qkeys)).sort("row_id")
    rows = tmeta["row_id"].to_numpy().astype(np.int64)
    q_specs = defaultdict(list)  # qk -> [(precursor_mode, ce, peaks), ...]

    ce_raw = tmeta["collision_energy_ev"]
    if isinstance(ce_raw.dtype, (pl.List, pl.Array)):
        ce_arr = ce_raw.list.mean().cast(pl.Float64, strict=False).to_numpy()
    else:
        ce_arr = ce_raw.cast(pl.Float64, strict=False).to_numpy()
    ik_list = tmeta["inchikey14"].to_list()
    ad_list = tmeta["adduct"].to_list()
    md_list = tmeta["ionization_mode"].to_list()

    SUPPORTED = {"[M+H]+", "[M-H]-", "[M]+", "[M]-"}
    off, j = 0, 0
    for batch in pq.ParquetFile(train_pq).iter_batches(batch_size=65536, columns=["ms2_mzs", "ms2_normalized_intensities"]):
        lo, hi = np.searchsorted(rows, off), np.searchsorted(rows, off + len(batch))
        if hi > lo:
            b = batch.take(rows[lo:hi] - off)
            for m_, v_ in zip(b.column(0).to_pylist(), b.column(1).to_pylist()):
                ad = str(ad_list[j] or "").strip()
                md = str(md_list[j] or "").strip().lower()
                if ad not in SUPPORTED:
                    ad = "[M+H]+" if md.startswith("pos") else "[M-H]-"
                ce = float(ce_arr[j]) if np.isfinite(ce_arr[j]) else 25.0
                ce = min(max(ce, 5.0), 80.0)
                if m_ and v_:
                    pks = [(float(mz), math.sqrt(max(float(it), 0.0))) for mz, it in zip(m_, v_) if mz is not None and it is not None and it > 0]
                    if len(pks) >= 3:
                        q_specs[ik_list[j]].append((ad, round(ce, 1), pks))
                j += 1
        off += len(batch)
    assert j == len(rows)
    log(stage="query_spectra", uniq_qkeys=len(uniq_qkeys), covered=len(q_specs))

    # 3. Collect unique (smiles, precursor_mode, ce) prediction jobs for same-formula candidates
    uniq_jobs = {}
    for g, idx in by.items():
        qk = key_of[g][0]
        specs = q_specs.get(qk, [])
        if not specs:
            continue
        grp_cnt = defaultdict(int)
        for i in idx:
            if fms[i]:
                grp_cnt[fms[i]] += 1
        cands = [smis[i] for i in idx if fms[i] and grp_cnt[fms[i]] >= 2 and smis[i]]
        for ad, ce, _ in specs:
            for sm in cands:
                key = (sm, ad, ce)
                if key not in uniq_jobs:
                    uniq_jobs[key] = f"f{len(uniq_jobs)}"
    log(stage="fiora_jobs", unique_predictions=len(uniq_jobs))

    # 4. Run fiora-predict (MIT, MSnLib v7, --dev cuda)
    in_csv = args.work_dir / "fiora_in.csv"
    out_mgf = args.work_dir / "fiora_out.mgf"
    with in_csv.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Name", "SMILES", "Precursor_type", "CE", "Instrument_type"])
        for (sm, ad, ce), nm in uniq_jobs.items():
            w.writerow([nm, sm, ad, ce, "HCD"])

    t_pred = time.monotonic()
    subprocess.run(
        ["fiora-predict", "-i", str(in_csv), "-o", str(out_mgf), "--dev", dev, "--no-rt", "--no-ccs"],
        check=True,
    )
    preds = parse_mgf(out_mgf)
    log(stage="fiora_predict_done", predicted=len(preds), seconds=round(time.monotonic() - t_pred, 1))

    # 5. Score cosine per row (plus shuffled-query control!)
    rng_shuf = np.random.default_rng(SEED + 99)
    shuf_map = dict(zip(uniq_qkeys, rng_shuf.permutation(uniq_qkeys).tolist()))

    def score_all(use_shuffled=False):
        out = np.full(len(sc), np.nan, np.float64)
        for g, idx in by.items():
            qk = shuf_map[key_of[g][0]] if use_shuffled else key_of[g][0]
            specs = q_specs.get(qk, [])
            if not specs:
                continue
            for i in idx:
                sm = smis[i]
                if not sm:
                    continue
                sims = []
                for ad, ce, qpks in specs:
                    nm = uniq_jobs.get((sm, ad, ce))
                    if nm and nm in preds:
                        sims.append(cosine_sim(qpks, preds[nm]))
                if sims:
                    out[i] = float(np.mean(sims))
        return out

    real_s = score_all(False)
    shuf_s = score_all(True)

    # 6. Paired evaluation against B0 and B1 (ICE+GL)
    def rr_keys(scores_arr):
        per = defaultdict(list)
        for g, idx in by.items():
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
        byc = defaultdict(list)
        for kc in ks:
            byc[kc[1]].append(r_new[kc] - r_ref[kc])
        pres = [c for c in W_COMP if byc.get(c)]
        arr = {c: np.asarray(byc[c]) for c in pres}
        bt = np.asarray([sum(W_COMP[c] * rng.choice(arr[c], len(arr[c])).mean() for c in pres) for _ in range(boot)])
        return {
            "d_wcomp": round(sum(W_COMP[c] * float(arr[c].mean()) for c in pres), 5),
            "lo90": round(float(np.quantile(bt, 0.05)), 5),
            "hi90": round(float(np.quantile(bt, 0.95)), 5),
            "d_class": {c: round(float(arr[c].mean()), 5) for c in pres},
            "n": {c: len(arr[c]) for c in pres},
        }

    def fuse_z(base_s, arm_s, w=0.50):
        out = base_s.copy()
        for g, idx in by.items():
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

    rb0, rb1 = rr_keys(b0), rr_keys(b1)
    res = {}
    for w in (0.25, 0.50):
        r_real_b0 = rr_keys(fuse_z(b0, real_s, w=w))
        r_shuf_b0 = rr_keys(fuse_z(b0, shuf_s, w=w))
        r_real_b1 = rr_keys(fuse_z(b1, real_s, w=w))
        res[f"w{int(w*100):02d}"] = {
            "real_vs_B0": paired_boot(r_real_b0, rb0),
            "shuf_vs_B0": paired_boot(r_shuf_b0, rb0),
            "net_real_minus_shuf_B0": paired_boot(r_real_b0, r_shuf_b0),
            "real_vs_B1_ICEGL": paired_boot(r_real_b1, rb1),
        }

    report = {
        "what": "Arm A4 OFAT Screen: FIORA OS v1.0.0 (MIT, MSnLib v7, 0 NIST) on FRESHDEV Top-60",
        "fiora_commit": fiora_commit,
        "inputs_sha256": SH_REQUIRED,
        "scored_rows": int(np.isfinite(real_s).sum()),
        "total_rows": len(sc),
        "results": res,
        "seconds": round(time.monotonic() - T0, 1),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
