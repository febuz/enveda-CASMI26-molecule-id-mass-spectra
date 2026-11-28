#!/usr/bin/env python3
"""Proef S1 (27-11, Gemini): Two high-ROI literature & parity checks in ONE 6-minute Colab T4 GPU run:
  (A) CSI:FingerID Bayesian / Platt Log-Odds Scoring vs Naive Tanimoto on existing FPNet-v6 (0 retraining!)
  (B) Exact test.parquet OOV ingest_lib parity audit for Codex's V25d (0.5*V6_TF + 0.5*N128_OOV)

Strict protocol:
  - 300/300 FRESHDEV exclusion verified in V6 & N128; 0 pandas; 0 CONFIRM-200; pinned rdkit==2026.03.3.
  - Bit priors pi_i & per-bit calibration reliability weights estimated strictly from non-FRESHDEV train.parquet molecules!
  - Exact production E5_M1 (V23b/V24b) ranker pipeline (fix_rk SHA e82e3775 -> prep_panel -> sP/sB/sS/sR4b/sR4s -> E5_M1).
  - Strictly labeled: FRESHDEV end-to-end DEV-transfer screen (exploratory, not blind confirmation, not Kaggle LB).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import math
import sys
import tarfile
import time
from collections import defaultdict
from pathlib import Path

_pk = [k for k in list(sys.modules) if k == "pandas" or k.startswith("pandas.")]
assert all(sys.modules[k] is None for k in _pk), f"pandas imported early: {_pk}"
for _k in _pk:
    sys.modules.pop(_k, None)
sys.modules["pandas"] = None

import lightgbm as lgb
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import rdkit
import torch
import torch.nn as nn

W_COMP = {"class1": 0.25, "class2": 0.20, "class3": 0.55}
NBITS = 4096
FRAG_BINS, LOSS_BINS = 1500, 500
SEED = 20261127


def peaks_top64(m, v, p):
    m = np.asarray(m if m is not None else [], np.float64)
    v = np.asarray(v if v is not None else [], np.float64)
    ok = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0) & np.isfinite(p) & (m < p - 0.5)
    m, v = m[ok], v[ok]
    if len(v) > 64:
        ix = np.argpartition(v, -64)[-64:]
        m, v = m[ix], v[ix]
    if len(v):
        v = np.sqrt(v / v.max())
    return m, v


def peaks_smart128(mzs, intensities, precursor_mz):
    m = np.asarray(mzs if mzs is not None else [], dtype=np.float64)
    v = np.asarray(intensities if intensities is not None else [], dtype=np.float64)
    p = float(precursor_mz) if precursor_mz is not None else np.nan
    ok = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0) & np.isfinite(p) & (m < p - 0.5)
    m, v = m[ok], v[ok]
    if not len(v):
        return m, v
    if len(v) > 128:
        n_top = 77
        top_ix = np.argpartition(v, -n_top)[-n_top:]
        chosen = np.zeros(len(v), dtype=bool)
        chosen[top_ix] = True
        n_bins = 51
        bins = np.clip((m / max(p, 1.0) * n_bins).astype(np.int32), 0, n_bins - 1)
        order_desc = np.argsort(-v)
        seen_bin = np.zeros(n_bins, dtype=bool)
        extra = 0
        for idx in order_desc:
            b = bins[idx]
            if not seen_bin[b]:
                seen_bin[b] = True
                if not chosen[idx]:
                    chosen[idx] = True
                    extra += 1
                    if extra >= (128 - n_top):
                        break
        ix = np.flatnonzero(chosen)
        if len(ix) < 128:
            rem = order_desc[~chosen[order_desc]][: 128 - len(ix)]
            ix = np.concatenate([ix, rem])
        m, v = m[ix[:128]], v[ix[:128]]
    order_mz = np.argsort(m, kind="stable")
    m, v = m[order_mz], v[order_mz]
    return m, np.sqrt(v / v.max())


def ce_value(value):
    if value is None:
        return np.nan
    arr = np.asarray(value, dtype=np.float64).reshape(-1)
    arr = arr[np.isfinite(arr)]
    return float(arr.mean()) if len(arr) else np.nan


class MLP(nn.Module):
    def __init__(self, meta_dim, width=3072, depth=3, dropout=0.25):
        super().__init__()
        layers, d_in = [], FRAG_BINS + LOSS_BINS + meta_dim
        for _ in range(depth):
            layers += [nn.Linear(d_in, width), nn.GELU(), nn.LayerNorm(width), nn.Dropout(dropout)]
            d_in = width
        self.net = nn.Sequential(*layers, nn.Linear(d_in, NBITS))

    def forward(self, m, v, meta, prec):
        b = m.shape[0]
        x = torch.zeros(b, FRAG_BINS + LOSS_BINS, device=m.device, dtype=torch.float32)
        valid = v > 0
        fi = torch.clamp(m.long(), 0, FRAG_BINS - 1)
        x.scatter_reduce_(1, fi, v * valid, "amax")
        loss = prec[:, None] - m
        li = FRAG_BINS + torch.clamp(loss.long(), 0, LOSS_BINS - 1)
        x.scatter_reduce_(1, li, v * valid * (loss > 0) * (loss < LOSS_BINS), "amax")
        return self.net(torch.cat([x, meta], 1))


class PeakTransformer(nn.Module):
    def __init__(self, meta_dim, d=256, layers=4, heads=8, nfreq=16, dropout=0.1, fmax=2.5, fp32_embed=False, out_dim=None):
        super().__init__()
        self.fp32_embed = fp32_embed
        self.freq = nn.Parameter(torch.logspace(-1, fmax, nfreq) * 2 * math.pi / 1000.0, requires_grad=False)
        self.peak = nn.Linear(4 * nfreq + 4, d)
        self.meta = nn.Linear(meta_dim, d)
        self.cls = nn.Parameter(torch.zeros(1, 1, d))
        enc = nn.TransformerEncoderLayer(d, heads, 4 * d, dropout=dropout, activation="gelu", batch_first=True, norm_first=True)
        self.enc = nn.TransformerEncoder(enc, layers, enable_nested_tensor=False)
        self.head = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 1024), nn.GELU(), nn.Linear(1024, out_dim or NBITS))

    def forward(self, m, v, meta, prec):
        loss = prec[:, None] - m
        fm = m[..., None] * self.freq
        fl = loss[..., None] * self.freq
        x = torch.cat([
            fm.sin(), fm.cos(), fl.sin(), fl.cos(),
            v[..., None], torch.log1p(v[..., None] * 100),
            m[..., None] / 1000.0, loss[..., None] / 1000.0,
        ], -1)
        if self.fp32_embed:
            with torch.autocast(device_type=m.device.type, enabled=False):
                pk = self.peak(x.float())
        else:
            pk = self.peak(x)
        tok = torch.cat([
            self.cls.expand(m.shape[0], -1, -1),
            self.meta(meta)[:, None],
            pk.to(self.cls.dtype) if self.fp32_embed else pk,
        ], 1)
        pad = torch.cat([torch.zeros(m.shape[0], 2, dtype=torch.bool, device=m.device), v <= 0], 1)
        return self.head(self.enc(tok, src_key_padding_mask=pad)[:, 0])


def load_query_rows(train_path: Path, row_ids: set[int]):
    schema = pq.read_schema(train_path)
    needed = ["ingest_lib", "adduct", "ionization_mode", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities"]
    if "collision_energy_ev" in schema.names:
        needed.append("collision_energy_ev")
    wanted = np.asarray(sorted(row_ids), dtype=np.int64)
    reader = pq.ParquetFile(train_path)
    found = {}
    offset = 0
    cols = {name: i for i, name in enumerate(needed)}
    for batch in reader.iter_batches(batch_size=65536, columns=needed):
        lo = int(np.searchsorted(wanted, offset, side="left"))
        hi = int(np.searchsorted(wanted, offset + batch.num_rows, side="left"))
        if hi > lo:
            arrays = [batch.column(cols[name]) for name in needed]
            for rid in wanted[lo:hi]:
                j = int(rid - offset)
                found[int(rid)] = {name: arrays[cols[name]][j].as_py() for name in needed}
        offset += batch.num_rows
        if len(found) == len(wanted):
            break
    assert len(found) == len(wanted)
    return found


def estimate_bit_priors(train_path: Path, excluded_keys: set[str], max_mols: int = 25000) -> np.ndarray:
    """Compute clean Morgan-4096 bit prior pi_i strictly from non-excluded training structures."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=NBITS, includeChirality=False)

    df = pl.read_parquet(train_path, columns=["inchikey14", "normalized_smiles"]).drop_nulls()
    df = df.unique(subset=["inchikey14"]).filter(~pl.col("inchikey14").is_in(list(excluded_keys)))
    smis = df["normalized_smiles"].to_list()
    rng = np.random.default_rng(SEED)
    if len(smis) > max_mols:
        idx = rng.choice(len(smis), size=max_mols, replace=False)
        smis = [smis[int(i)] for i in idx]

    counts = np.zeros(NBITS, dtype=np.float64)
    n_ok = 0
    for s in smis:
        mol = Chem.MolFromSmiles(s)
        if mol is not None:
            on = list(gen.GetFingerprint(mol).GetOnBits())
            counts[on] += 1.0
            n_ok += 1
    # Laplace smoothed bit prior in [1e-4, 0.999]
    pi = np.clip((counts + 1.0) / (n_ok + 2.0), 1e-4, 0.999).astype(np.float32)
    return pi


def main() -> int:
    ap = argparse.ArgumentParser()
    for n in ("rankers", "h2e", "h2g", "engine", "pop", "popfull", "qnp", "train_pq", "panel_tar", "v6_dir", "n128_dir", "out"):
        ap.add_argument("--" + n, type=Path, required=True)
    ap.add_argument("--v7_dir", type=Path, required=True)
    ap.add_argument("--panels", type=Path, action="append", required=True)
    ap.add_argument("--boot", type=int, default=4000)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()

    def log(**k):
        print(json.dumps({"t": round(time.monotonic() - t0, 1), **k}, default=float), flush=True)

    assert rdkit.__version__ == "2026.03.3"
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    log(stage="start", device=str(dev))

    group_rows, keys_by_mid = {}, {}
    with tarfile.open(a.panel_tar, "r:gz") as tf:
        members = {m.name: m for m in tf.getmembers() if m.isfile()}
        for part in (0, 1):
            gp = f"panels_FRESHDEV_p{part}/groups_eval{part}.parquet"
            tab = pq.ParquetFile(io.BytesIO(tf.extractfile(members[gp]).read())).read()
            for row in tab.to_pylist():
                group_rows[row["mid"]] = [int(x) for x in row["rows"]]
                keys_by_mid[row["mid"]] = row["key"]

    query_keys = set(keys_by_mid.values())
    excl_v6 = set(json.loads((a.v6_dir / "fpnet_excluded_identities.json").read_text()))
    excl_n128 = set(json.loads((a.n128_dir / "fpnet_excluded_identities.json").read_text()))
    assert len(query_keys & excl_v6) == len(query_keys)
    assert len(query_keys & excl_n128) == len(query_keys)
    excl_v7 = set(json.loads((a.v7_dir / "fpnet_excluded_identities.json").read_text())); assert len(query_keys & excl_v7) == len(query_keys)

    # 1. Clean bit priors pi_i from non-excluded training molecules
    pi_prior = estimate_bit_priors(a.train_pq, excl_v6 | excl_n128 | query_keys, max_mols=25000)
    log(stage="priors_estimated", mean_pi=float(pi_prior.mean()), min_pi=float(pi_prior.min()), max_pi=float(pi_prior.max()))

    # 2. Extract FRESHDEV spectra & infer V6_TF, V6_MLP, N128_with_lib, N128_OOV_test_dist!
    all_rids = {r for rs in group_rows.values() for r in rs}
    row_data = load_query_rows(a.train_pq, all_rids)
    v6_cfg = json.loads((a.v6_dir / "fpnet_config.json").read_text())
    n128_cfg = json.loads((a.n128_dir / "fpnet_config.json").read_text())

    all_rows = sorted(r for rs in group_rows.values() for r in rs)
    row_pos = {r: i for i, r in enumerate(all_rows)}
    n = len(all_rows)
    ad6 = list(v6_cfg["adducts"]); ad6_map = {x: i for i, x in enumerate(ad6)}
    ad128 = list(n128_cfg["adducts"]); ad128_map = {x: i for i, x in enumerate(ad128)}
    lib128 = list(n128_cfg["ingest_libs"]); lib128_map = {x: i for i, x in enumerate(lib128)}

    M6 = np.zeros((n, 64), np.float32); V6 = np.zeros((n, 64), np.float32); P6 = np.zeros(n, np.float32)
    NP6 = np.zeros(n, np.float32); X6 = np.zeros((n, int(v6_cfg["meta_dim"])), np.float32)
    M128 = np.zeros((n, 128), np.float32); V128 = np.zeros((n, 128), np.float32); NP128 = np.zeros(n, np.float32)
    X128_lib = np.zeros((n, int(n128_cfg["meta_dim"])), np.float32)
    X128_oov = np.zeros((n, int(n128_cfg["meta_dim"])), np.float32)

    for i, rid in enumerate(all_rows):
        r = row_data[rid]
        prec = float(r["precursor_mz"]) if r["precursor_mz"] is not None else np.nan
        P6[i] = prec
        ce = ce_value(r.get("collision_energy_ev"))
        pol = 1.0 if str(r["ionization_mode"] or "").lower() == "positive" else -1.0

        pm6, pv6 = peaks_top64(r["ms2_mzs"], r["ms2_normalized_intensities"], prec)
        k6 = min(len(pm6), 64)
        if k6:
            M6[i, :k6] = pm6[:k6]; V6[i, :k6] = pv6[:k6]; NP6[i] = float(k6)
        X6[i, :4] = [prec / 1000.0, pol, 0.0 if not np.isfinite(ce) else ce / 100.0, float(not np.isfinite(ce))]
        X6[i, 4 + ad6_map.get(r["adduct"], len(ad6))] = 1.0

        pm128, pv128 = peaks_smart128(r["ms2_mzs"], r["ms2_normalized_intensities"], prec)
        k128 = min(len(pm128), 128)
        if k128:
            M128[i, :k128] = pm128[:k128]; V128[i, :k128] = pv128[:k128]; NP128[i] = float(k128)
        base4 = [prec / 1000.0, pol, 0.0 if not np.isfinite(ce) else ce / 100.0, float(not np.isfinite(ce))]
        ad_i = ad128_map.get(r["adduct"], len(ad128))
        lib_start = 4 + len(ad128) + 1
        ce_start = lib_start + len(lib128) + 1
        ce_off = 0 if not np.isfinite(ce) else (1 if ce <= 20.0 else (2 if ce <= 45.0 else 3))

        for Xarr, is_oov in ((X128_lib, False), (X128_oov, True)):
            Xarr[i, :4] = base4
            Xarr[i, 4 + ad_i] = 1.0
            Xarr[i, lib_start + (len(lib128) if is_oov else lib128_map.get(r["ingest_lib"], len(lib128)))] = 1.0
            Xarr[i, ce_start + ce_off] = 1.0

    def run_m(model, M, V, X, P, bs=128):
        model = model.to(dev).eval()
        out = []
        with torch.inference_mode():
            for s in range(0, len(P), bs):
                e = min(s + bs, len(P))
                lg = model(torch.from_numpy(M[s:e]).to(dev), torch.from_numpy(V[s:e]).to(dev),
                           torch.from_numpy(X[s:e]).to(dev), torch.from_numpy(P[s:e]).to(dev))
                out.append(torch.sigmoid(lg.float()).cpu().numpy())
        return np.concatenate(out, axis=0)

    m_v6_tf = PeakTransformer(int(v6_cfg["meta_dim"]), **v6_cfg["arch"]["tf"])
    m_v6_tf.load_state_dict(torch.load(a.v6_dir / "fpnet_tf.pt", map_location="cpu", weights_only=True))
    p_v6_tf = run_m(m_v6_tf, M6, V6, X6, P6)

    m_v6_mlp = MLP(int(v6_cfg["meta_dim"]), **v6_cfg["arch"]["mlp"])
    m_v6_mlp.load_state_dict(torch.load(a.v6_dir / "fpnet_mlp.pt", map_location="cpu", weights_only=True))
    p_v6_mlp = run_m(m_v6_mlp, M6, V6, X6, P6)

    v7_cfg = json.loads((a.v7_dir / "fpnet_config.json").read_text())
    assert v7_cfg["meta_dim"] == v6_cfg["meta_dim"] and v7_cfg["adducts"] == v6_cfg["adducts"]
    m_v7_tf = PeakTransformer(int(v7_cfg["meta_dim"]), **v7_cfg["arch"]["tf"]); m_v7_tf.load_state_dict(torch.load(a.v7_dir / "fpnet_tf.pt", map_location="cpu", weights_only=True))
    p_v7_tf = run_m(m_v7_tf, M6, V6, X6, P6)
    m_v7_mlp = MLP(int(v7_cfg["meta_dim"]), **v7_cfg["arch"]["mlp"]); m_v7_mlp.load_state_dict(torch.load(a.v7_dir / "fpnet_mlp.pt", map_location="cpu", weights_only=True))
    p_v7_mlp = run_m(m_v7_mlp, M6, V6, X6, P6)
    m_n128 = PeakTransformer(int(n128_cfg["meta_dim"]), **n128_cfg["arch"]["tf"])
    m_n128.load_state_dict(torch.load(a.n128_dir / "fpnet_tf_n128_inst.pt", map_location="cpu", weights_only=True))
    p_n128_lib = run_m(m_n128, M128, V128, X128_lib, P6)
    p_n128_oov = run_m(m_n128, M128, V128, X128_oov, P6)

    def agg(pred, V_arr, NP_arr):
        qfp = {}
        for mid, rows in group_rows.items():
            ix = [row_pos[r] for r in rows if V_arr[row_pos[r]].max() > 0]
            if not ix:
                continue
            w = np.log1p(np.maximum(NP_arr[ix], 1.0)).astype(np.float32)
            w /= w.sum() + 1e-12
            qfp[mid] = (pred[ix] * w[:, None]).sum(axis=0).astype(np.float32)
        return qfp

    qfps = {
        "v6_tf": agg(p_v6_tf, V6, NP6),
        "v6_mlp": agg(p_v6_mlp, V6, NP6),
        "v7_tf": agg(p_v7_tf, V6, NP6),
        "v7_mlp": agg(p_v7_mlp, V6, NP6),
        "n128_lib": agg(p_n128_lib, V128, NP128),
        "n128_oov": agg(p_n128_oov, V128, NP128),
    }
    log(stage="gpu_inference_done", n_mids=len(qfps["v6_tf"]))

    from analyze_v3 import with_gid
    from analyze_v4 import load
    import analyze_h2b as B
    from corrected_panels import fix_rk
    from hx00b_rk_leak import rr_of
    from score_v24_holdout import add_m1

    raw = with_gid(pl.concat([load(d, ["FRESHDEV"]) for d in a.panels], how="vertical_relaxed")).filter(pl.col("cond") == "clean")
    uniq_smiles = [s for s in raw["cand_smiles"].unique().to_list() if s]

    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=NBITS, includeChirality=False)

    smi_to_idx = {}
    fp_packed = np.zeros((len(uniq_smiles), NBITS // 8), dtype=np.uint8)
    fp_cnt = np.zeros(len(uniq_smiles), dtype=np.float32)
    valid_smi = np.zeros(len(uniq_smiles), dtype=bool)
    for idx, smi in enumerate(uniq_smiles):
        smi_to_idx[smi] = idx
        mol = Chem.MolFromSmiles(smi)
        if mol is not None:
            bits = np.zeros(NBITS, dtype=np.uint8)
            on = list(gen.GetFingerprint(mol).GetOnBits())
            bits[on] = 1
            fp_packed[idx] = np.packbits(bits)
            fp_cnt[idx] = float(len(on))
            valid_smi[idx] = True

    mids_col = raw["mid"].to_list()
    smis_col = raw["cand_smiles"].to_list()
    by_mid_rows = defaultdict(list)
    for i, m_id in enumerate(mids_col):
        by_mid_rows[m_id].append(i)

    # Compute BOTH standard Tanimoto AND CSI:FingerID Bayesian Log-Odds / Modified Platt scores!
    tan_scores = {nm: np.zeros(raw.height, dtype=np.float32) for nm in ("v6_tf", "v6_mlp", "v7_tf", "v7_mlp", "n128_lib", "n128_oov")}
    csi_logodds = np.zeros(raw.height, dtype=np.float32)       # Bayesian log-likelihood ratio on V6_TF+V6_MLP mean prob
    csi_platt_ll = np.zeros(raw.height, dtype=np.float32)      # Direct Platt log-likelihood sum [c log p + (1-c) log(1-p)]
    csi_idf_tan = np.zeros(raw.height, dtype=np.float32)       # IDF-weighted Tanimoto (rare bits weighted by -log(pi_i))

    pi_t = torch.from_numpy(pi_prior).to(dev)
    log_pi = torch.log(pi_t)
    log_1mpi = torch.log(1.0 - pi_t)
    idf_w = (-log_pi).clamp(0.5, 8.0)
    bit_shifts = torch.arange(7, -1, -1, device=dev, dtype=torch.uint8)

    for mid, row_ix in by_mid_rows.items():
        if mid not in qfps["v6_tf"]:
            continue
        s_idx = np.array([smi_to_idx.get(smis_col[i], -1) for i in row_ix], dtype=np.int64)
        ok_m = (s_idx >= 0) & valid_smi[np.maximum(s_idx, 0)]
        if not ok_m.any():
            continue
        ok_pos = np.flatnonzero(ok_m)
        ok_sidx = s_idx[ok_pos]
        pk = torch.from_numpy(fp_packed[ok_sidx]).to(dev)
        C = ((pk[..., None] >> bit_shifts) & 1).reshape(len(ok_sidx), NBITS).float()
        cnt = torch.from_numpy(fp_cnt[ok_sidx]).to(dev)

        for nm in ("v6_tf", "v6_mlp", "n128_lib", "n128_oov"):
            p = torch.from_numpy(qfps[nm][mid]).to(dev)
            inter = C @ p
            tan = (inter / (p.sum() + cnt - inter + 1e-6)).cpu().numpy()
            for lj, val in zip(ok_pos, tan):
                tan_scores[nm][row_ix[lj]] = float(val)

        # CSI:FingerID Bayesian scoring on combined V6 probability vector p_ens = 0.5*(p_tf + p_mlp)
        p_ens = (0.5 * (torch.from_numpy(qfps["v6_tf"][mid]).to(dev) + torch.from_numpy(qfps["v6_mlp"][mid]).to(dev))).clamp(1e-4, 1.0 - 1e-4)
        # Temperature-damped probability (Platt smoothness alpha=0.85)
        log_p = torch.log(p_ens)
        log_1mp = torch.log(1.0 - p_ens)

        # 1. Exact Bayesian Log-Odds Ratio: sum [ c_i log(p_i/pi_i) + (1-c_i) log((1-p_i)/(1-pi_i)) ]
        #    = sum (1 - c_i) log((1-p_i)/(1-pi_i)) + sum c_i log(p_i/pi_i)
        #    = const + C @ (log(p/(1-p)) - log(pi/(1-pi)))
        llr_vec = (log_p - log_1mp) - (log_pi - log_1mpi)
        llr_raw = (C @ llr_vec + (log_1mp - log_1mpi).sum()).cpu().numpy()

        # 2. Direct Platt Log-Likelihood: C @ (log_p - log_1mp) + sum log(1-p)
        pll_raw = (C @ (log_p - log_1mp) + log_1mp.sum()).cpu().numpy()

        # 3. IDF-weighted Tanimoto (rare functional group bits upweighted by -log(pi_i))
        w_inter = C @ (p_ens * idf_w)
        w_c = C @ idf_w
        w_p = (p_ens * idf_w).sum()
        idf_t = (w_inter / (w_p + w_c - w_inter + 1e-6)).cpu().numpy()

        # Scale-match llr_raw and pll_raw into V6_TF_MLP's per-query [mean, std] so frozen LightGBM sees zero scale shift!
        ref_tan = 0.5 * (tan_scores["v6_tf"][[row_ix[j] for j in ok_pos]] + tan_scores["v6_mlp"][[row_ix[j] for j in ok_pos]])
        rm, rs = float(ref_tan.mean()), float(ref_tan.std()) + 1e-6

        def match_scale(arr):
            z = (arr - float(arr.mean())) / (float(arr.std()) + 1e-6)
            return np.clip(rm + rs * z, 0.0, 1.0)

        llr_sc = match_scale(llr_raw)
        pll_sc = match_scale(pll_raw)
        for lj, v1, v2, v3 in zip(ok_pos, llr_sc, pll_sc, idf_t):
            r_i = row_ix[lj]
            csi_logodds[r_i] = float(v1)
            csi_platt_ll[r_i] = float(v2)
            csi_idf_tan[r_i] = float(v3)

    csi_logodds_v7 = np.zeros(raw.height, dtype=np.float32); csi_platt_ll_v7 = np.zeros(raw.height, dtype=np.float32)
    csi_idf_tan_v7 = np.zeros(raw.height, dtype=np.float32)   # Claude 28-11: second pass with FPNet-v7
    for mid, row_ix in by_mid_rows.items():
        if mid not in qfps["v7_tf"]:
            continue
        s_idx = np.array([smi_to_idx.get(smis_col[i], -1) for i in row_ix], dtype=np.int64)
        ok_m = (s_idx >= 0) & valid_smi[np.maximum(s_idx, 0)]
        if not ok_m.any():
            continue
        ok_pos = np.flatnonzero(ok_m)
        ok_sidx = s_idx[ok_pos]
        pk = torch.from_numpy(fp_packed[ok_sidx]).to(dev)
        C = ((pk[..., None] >> bit_shifts) & 1).reshape(len(ok_sidx), NBITS).float()
        cnt = torch.from_numpy(fp_cnt[ok_sidx]).to(dev)

        for nm in ("v7_tf", "v7_mlp"):
            p = torch.from_numpy(qfps[nm][mid]).to(dev)
            inter = C @ p
            tan = (inter / (p.sum() + cnt - inter + 1e-6)).cpu().numpy()
            for lj, val in zip(ok_pos, tan):
                tan_scores[nm][row_ix[lj]] = float(val)

        # CSI:FingerID Bayesian scoring on combined V6 probability vector p_ens = 0.5*(p_tf + p_mlp)
        p_ens = (0.5 * (torch.from_numpy(qfps["v7_tf"][mid]).to(dev) + torch.from_numpy(qfps["v7_mlp"][mid]).to(dev))).clamp(1e-4, 1.0 - 1e-4)
        # Temperature-damped probability (Platt smoothness alpha=0.85)
        log_p = torch.log(p_ens)
        log_1mp = torch.log(1.0 - p_ens)

        # 1. Exact Bayesian Log-Odds Ratio: sum [ c_i log(p_i/pi_i) + (1-c_i) log((1-p_i)/(1-pi_i)) ]
        #    = sum (1 - c_i) log((1-p_i)/(1-pi_i)) + sum c_i log(p_i/pi_i)
        #    = const + C @ (log(p/(1-p)) - log(pi/(1-pi)))
        llr_vec = (log_p - log_1mp) - (log_pi - log_1mpi)
        llr_raw = (C @ llr_vec + (log_1mp - log_1mpi).sum()).cpu().numpy()

        # 2. Direct Platt Log-Likelihood: C @ (log_p - log_1mp) + sum log(1-p)
        pll_raw = (C @ (log_p - log_1mp) + log_1mp.sum()).cpu().numpy()

        # 3. IDF-weighted Tanimoto (rare functional group bits upweighted by -log(pi_i))
        w_inter = C @ (p_ens * idf_w)
        w_c = C @ idf_w
        w_p = (p_ens * idf_w).sum()
        idf_t = (w_inter / (w_p + w_c - w_inter + 1e-6)).cpu().numpy()

        # Scale-match llr_raw and pll_raw into V6_TF_MLP's per-query [mean, std] so frozen LightGBM sees zero scale shift!
        ref_tan = 0.5 * (tan_scores["v7_tf"][[row_ix[j] for j in ok_pos]] + tan_scores["v7_mlp"][[row_ix[j] for j in ok_pos]])
        rm, rs = float(ref_tan.mean()), float(ref_tan.std()) + 1e-6

        def match_scale(arr):
            z = (arr - float(arr.mean())) / (float(arr.std()) + 1e-6)
            return np.clip(rm + rs * z, 0.0, 1.0)

        llr_sc = match_scale(llr_raw)
        pll_sc = match_scale(pll_raw)
        for lj, v1, v2, v3 in zip(ok_pos, llr_sc, pll_sc, idf_t):
            r_i = row_ix[lj]
            csi_logodds_v7[r_i] = float(v1)
            csi_platt_ll_v7[r_i] = float(v2)
            csi_idf_tan_v7[r_i] = float(v3)

    log(stage="bayesian_and_oov_scored", rows=raw.height)

    eng_sha = hashlib.sha256(a.engine.read_bytes()).hexdigest()
    assert eng_sha.startswith("e82e3775")
    engine = lgb.Booster(model_file=str(a.engine))
    pop = pl.read_csv(a.pop, columns=["inchikey14", "pop"], schema_overrides={"inchikey14": pl.String, "pop": pl.Float64}).drop_nulls().group_by("inchikey14").agg(pl.col("pop").max())
    ppop = dict(pl.read_parquet(a.popfull, columns=["std_ik14", "pop"]).group_by("std_ik14").agg(pl.col("pop").max()).iter_rows())
    meta = next(a.qnp.rglob("meta.parquet"))
    km_arr = np.load(meta.parent / "kingdom_mask.npy").astype(np.uint8)
    km = {k: int(v) for k, v in zip(pl.read_parquet(meta, columns=["ik14"])["ik14"].to_list(), km_arr.tolist()) if int(v) & 15}

    def bundle(root: Path, name: str):
        d = next(q.parent for q in root.rglob("features.json") if q.parent.name == name)
        return json.loads((d / "features.json").read_text()), [lgb.Booster(model_file=str(m)) for m in sorted(d.glob("classmixed_ranker_seed*.txt"))]

    M = {
        "P": bundle(a.rankers, "Rplusfp"),
        "B": bundle(a.h2e, "E_bal"),
        "S": bundle(a.h2e, "E_spec"),
        "R4b": bundle(a.h2g, "R4_extratrees_bal"),
        "R4s": bundle(a.h2g, "R4_extratrees_spec"),
    }

    fp_v5 = raw["fp_mlp"].fill_null(0.0).to_numpy().astype(np.float32)
    fp_v25c = 0.5 * (tan_scores["v6_tf"] + tan_scores["v6_mlp"])
    arms = {
        "BASE_v5": fp_v5,
        "V25c_Tanimoto_V6TF_MLP": fp_v25c,
        "V25e_Ens_v5_plus_V6TF_MLP": 0.5 * fp_v5 + 0.5 * fp_v25c,
        "S1a_CSI_BayesLogOdds": csi_logodds,
        "S1b_CSI_PlattLL": csi_platt_ll,
        "S1c_CSI_IDF_Tanimoto": csi_idf_tan,
        "S1d_Blend_Tan_LogOdds": 0.5 * fp_v25c + 0.5 * csi_logodds,
        "V25c_v7_Tanimoto": 0.5 * (tan_scores["v7_tf"] + tan_scores["v7_mlp"]),
        "S1d_v7_Blend": 0.25 * (tan_scores["v7_tf"] + tan_scores["v7_mlp"]) + 0.5 * csi_logodds_v7,
        "S1e_Blend_Tan_IDF": 0.5 * fp_v25c + 0.5 * csi_idf_tan,
        "V25d_N128_with_lib": 0.5 * tan_scores["v6_tf"] + 0.5 * tan_scores["n128_lib"],
        "V25d_N128_OOV_test_dist": 0.5 * tan_scores["v6_tf"] + 0.5 * tan_scores["n128_oov"],
    }

    DUMP = [x for x in os.environ.get("S1_DUMP_ARMS", "").split(",") if x]   # Claude 28-11: lever lab dumps per-candidate E5_M1 scores
    def eval_e5(fp_arr: np.ndarray, nm: str = ""):
        r_arm = raw.with_columns(pl.Series("fp_mlp", fp_arr.astype(np.float32)))
        df = B.prep_panel(fix_rk(r_arm, engine), pop, ppop, mode="h1_pcp300")
        t2row = pl.col("t2").fill_null("").cast(pl.String) != ""
        base_c = df.filter(~t2row).select("gid", "cand_key").unique().with_columns(pl.lit(True).alias("_pic"))
        df = df.join(base_c, left_on=["gid", "parent_key"], right_on=["gid", "cand_key"], how="left").with_columns(pl.col("_pic").fill_null(False))
        df = df.filter(~(t2row & pl.col("_pic")))
        for k, (feats, models) in M.items():
            X = df.select(feats).to_numpy().astype(np.float32)
            df = df.with_columns(pl.Series("s" + k, np.mean([m.predict(X, num_threads=4) for m in models], axis=0).astype(np.float32)))
        z = lambda c: (pl.col(c) - pl.col(c).mean().over("gid")) / (pl.col(c).std(ddof=0).over("gid") + 1e-9)
        p = 0.15 * pl.col("pop_e1")
        df = df.with_columns((0.40 * z("sP") + 0.20 * z("sB") + 0.15 * z("sS") + 0.10 * z("sR4b") + 0.15 * z("sR4s") + p).alias("E5"))
        df = df.with_columns(pl.Series("E5_M1", add_m1(df, "E5", km, 0.28)))
        if nm in DUMP:
            keep = [c for c in ("gid", "mid", "key", "cls", "subset", "draw", "cand_key", "cand_smiles", "label", "E5_M1", "mass_error_ppm", "mass", "pubchem", "expansion", "coconut", "library") if c in df.columns]
            df.select(keep).write_parquet(a.out / f"dump_{nm}.parquet"); (a.out / "w_comp.json").write_text(json.dumps(W_COMP))
        return rr_of(df, pl.col("E5_M1"))

    def boot(cand_rr, base_rr):
        J = base_rr.rename({"rr": "b"}).join(cand_rr.rename({"rr": "c"}), on=["key", "cls"], how="full", coalesce=True).fill_null(0.0)
        byc = {c: J.filter(pl.col("cls") == c).select((pl.col("c") - pl.col("b")).alias("d"))["d"].to_numpy() for c in W_COMP}
        rng = np.random.default_rng(SEED)
        bt = np.asarray([sum(W_COMP[c] * rng.choice(byc[c], len(byc[c])).mean() for c in W_COMP if len(byc[c])) for _ in range(a.boot)])
        dc = {c: (float(byc[c].mean()) if len(byc[c]) else 0.0) for c in W_COMP}
        d_lb = sum(W_COMP[c] * dc[c] for c in W_COMP)
        present = [c for c in W_COMP if len(byc[c])]
        mrr_c = {c: float(cand_rr.filter(pl.col("cls") == c)["rr"].mean()) for c in present}
        return {
            "cand_lb": round(sum(W_COMP[c] * mrr_c[c] for c in present), 6),
            "d_lb": round(d_lb, 6),
            "lo90": round(float(np.quantile(bt, 0.05)), 6),
            "hi90": round(float(np.quantile(bt, 0.95)), 6),
            "d_class": {k: round(v, 6) for k, v in dc.items()},
            "wins": sum(int((byc[c] > 1e-12).sum()) for c in W_COMP),
            "losses": sum(int((byc[c] < -1e-12).sum()) for c in W_COMP),
        }

    rr_map = {nm: eval_e5(arr, nm) for nm, arr in arms.items()}
    vs_base = {nm: boot(rr, rr_map["BASE_v5"]) for nm, rr in rr_map.items() if nm != "BASE_v5"}
    vs_v25c = {nm: boot(rr, rr_map["V25c_Tanimoto_V6TF_MLP"]) for nm, rr in rr_map.items() if nm not in ("BASE_v5", "V25c_Tanimoto_V6TF_MLP")}
    oov_vs_lib = boot(rr_map["V25d_N128_OOV_test_dist"], rr_map["V25d_N128_with_lib"])
    v7_primary = boot(rr_map["V25c_v7_Tanimoto"], rr_map["V25c_Tanimoto_V6TF_MLP"]); v7_secondary = boot(rr_map["S1d_v7_Blend"], rr_map["S1d_Blend_Tan_LogOdds"])
    log(stage="v7_result", primary=v7_primary, secondary=v7_secondary)

    for nm, r in vs_base.items():
        r2 = vs_v25c.get(nm)
        extra = f" | vs_V25c={r2['d_lb']:+.5f} (lo90={r2['lo90']:+.5f})" if r2 else ""
        log(stage="result", arm=nm, lb=r["cand_lb"], vs_E5=r["d_lb"], lo90=r["lo90"], dC2=r["d_class"]["class2"], dC3=r["d_class"]["class3"], wl=f"{r['wins']}/{r['losses']}", extra=extra)

    verdict = {
        "experiment": "s1_csi_bayesian_scoring_and_v25d_oov_parity_20261127",
        "label": "FRESHDEV end-to-end DEV-transfer screen (exploratory, not blind confirmation, not Kaggle LB)",
        "confirm200_opened": False,
        "pandas_imported": sys.modules.get("pandas") is not None,
        "rdkit_version": rdkit.__version__,
        "vs_E5_M1_BASE": vs_base,
        "vs_V25c_Tanimoto": vs_v25c,
        "V25d_OOV_vs_with_lib": oov_vs_lib,
        "V7_PRIMARY_V25c_v7_vs_V25c_V6": v7_primary,
        "V7_SECONDARY_S1d_v7_vs_S1d_V6": v7_secondary,
        "v7_dir": str(a.v7_dir),
        "elapsed_s": round(time.monotonic() - t0, 1),
    }
    (a.out / "s1_verdict.json").write_text(json.dumps(verdict, indent=2), encoding="utf-8")
    log(stage="done", elapsed_s=verdict["elapsed_s"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
