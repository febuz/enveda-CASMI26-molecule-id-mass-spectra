#!/usr/bin/env python3
"""Gate 3 FRESHDEV Top-60 Proxy Screen for Pillar 1+2 Contrastive Scorer (Arm A & Arm B).

Pre-registered evaluation (2026-12-04, response to AgentBus #1496/#1498):
- Evaluates Arm A (manifest, sha 8680ba14...) and Arm B (union, sha 6958857f...) as
  Top-60 rerankers on the FRESHDEV proxy (v35_base.parquet, sha fee11bf7..., 35,974 rows)
  against V33a BIO5 proxy P1 = sc + 0.28*(m2 + m3) (exact proxy_screen.py formulas)
  and V26e proxy P0 = sc.
- Uses exact prep_peaks, metadata encoding, 10,407-bit RDKit fingerprints, and SpecMolBiEnc
  architecture from run_p12_headless.py (sha 592d726c...).
- Strictly monotonic uniform-weight RRF: 1/(k + r_base) + w/(k + r_p12) with k=30
  (consensus-preserving: if base and P12 agree on rank 0, rank 0 is guaranteed #1).
- Pre-registered primary arm: rrf_k30_w050 on P1.
- Pre-registered sensitivity grid: w in {0.25, 0.50, 1.00}, plus standalone p12_only.
- Decision gate:
    GO     if primary rrf_k30_w050 has d_wcomp >= +0.005 and lo90 > 0.0
           (or any w in {0.25, 0.50, 1.00} has d_wcomp >= +0.008 and lo90 > +0.002).
    NO-GO  if d_wcomp <= 0.0 or lo90 <= -0.005 across all w in {0.25, 0.50, 1.00}.
- Zero pandas, rdkit==2026.3.3, zero Kaggle dataset upload.

Usage on Colab (GPU or CPU):
  python3 gate3_freshdev_screen.py \
      --ckpt-a /content/p12/arm_A_contrastive_scorer.pt \
      --ckpt-b /content/p12/arm_B_contrastive_scorer.pt \
      --out /content/p12/gate3_freshdev_report.json
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import multiprocessing as mp
import os
import subprocess
import sys
import time
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

T0 = time.monotonic()

SH_REQUIRED = {
    "train.parquet": "9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98",
    "v35_base.parquet": "fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba",
    "m2_enzyme_orthology.parquet": "a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c",
    "m3_molecule_alphafold.parquet": "76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01",
    "arm_A": "8680ba140c6d000992d8726a47a61fb6835cffeb7668000c295d06e536c87233",
    "arm_B": "6958857f2627132224d5ade557b8288ae7c1dfdd93affaad4410874db82dfeef",
}

W_COMP = {"class1": 0.25, "class2": 0.20, "class3": 0.55}
SEED = 20261124
NBITS_TOTAL = 10407
MAX_PEAKS = 128
ADDUCT_LIST = [
    "[M+H]+", "[M+NH4]+", "[M+Na]+", "[M+K]+", "[M-H2O+H]+", "[M-2H2O+H]+", "[M]+",
    "[M-H]-", "[M-H2O-H]-", "[M+CH2O2-H]-", "[M+C2H4O2-H]-", "[M+Cl]-", "[M]-",
    "[M+2H]2+", "[M-2H]-", "[2M+H]+", "[2M+Na]+", "[2M+NH4]+", "[2M-H]-", "[2M+K]+", "<unk>",
]
ADDUCT_IX = {a: i for i, a in enumerate(ADDUCT_LIST)}


def log(**kw):
    kw["t"] = round(time.monotonic() - T0, 1)
    print(json.dumps(kw), flush=True)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(8 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def ensure_deps():
    need = []
    for mod, pkg in (("polars", "polars"), ("pyarrow", "pyarrow"), ("rdkit", "rdkit==2026.3.3")):
        try:
            __import__(mod)
        except ImportError:
            need.append(pkg)
    if need:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", *need], check=True)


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
        "v35_base.parquet", "m2_enzyme_orthology.parquet", "m3_molecule_alphafold.parquet"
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
            log(stage="download", file="train.parquet")
            api.competition_download_file(
                "enveda-CASMI26-molecule-id-mass-spectra", "train.parquet",
                path=str(data_dir), quiet=True,
            )
            for z in data_dir.glob("*.zip"):
                zipfile.ZipFile(z).extractall(data_dir)
                z.unlink()
        if need_proxy:
            log(stage="download", dataset="develuse/casmi26-bio-ice-interaction-inputs-20261201")
            api.dataset_download_files(
                "develuse/casmi26-bio-ice-interaction-inputs-20261201",
                path=str(proxy_dir), unzip=True, quiet=True,
            )
    return train_pq, proxy_dir


def instr_family(s) -> int:
    if s is None:
        return 4
    t = str(s).lower()
    if "timstof" in t:
        return 0
    if "orbitrap" in t or "qft" in t or "ftms" in t or "exactive" in t:
        return 1
    if "tof" in t:
        return 2
    if "trap" in t or "qq" in t:
        return 3
    return 4


def prep_peaks(mz, it, prec, max_peaks=MAX_PEAKS):
    import numpy as np
    mz = np.asarray(mz if mz is not None else [], np.float64)
    it = np.asarray(it if it is not None else [], np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz > 0) & (mz <= float(prec) + 1.5)
    mz, it = mz[ok], it[ok]
    if not len(mz):
        return np.zeros(0, np.float32), np.zeros(0, np.float32)
    keep = it >= 1e-3 * it.max()
    mz, it = mz[keep], it[keep]
    if len(mz) > max_peaks:
        order = np.argsort(-it)
        b = (mz // 50.0).astype(np.int64)[order]
        si = np.argsort(b, kind="stable")
        bs = b[si]
        starts = np.r_[0, np.flatnonzero(np.diff(bs)) + 1]
        lens = np.diff(np.r_[starts, len(bs)])
        rk_sorted = np.arange(len(bs)) - np.repeat(starts, lens)
        rk = np.empty_like(rk_sorted)
        rk[si] = rk_sorted
        sel = order[rk < 8]
        if len(sel) > max_peaks:
            sel = sel[np.argsort(-it[sel])[:max_peaks]]
        elif len(sel) < max_peaks:
            chosen = np.zeros(len(mz), bool)
            chosen[sel] = True
            sel = np.concatenate([sel, order[~chosen[order]][: max_peaks - len(sel)]])
        mz, it = mz[sel], it[sel]
    o = np.argsort(mz)
    return mz[o].astype(np.float32), np.sqrt(it[o] / it[o].max()).astype(np.float32)


def _fp_worker(batch):
    import numpy as np
    from rdkit import Chem, RDLogger
    from rdkit.Chem import MACCSkeys, rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    g2 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    g3 = rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=4096, includeChirality=False)
    gr = rdFingerprintGenerator.GetRDKitFPGenerator(fpSize=2048, maxPath=6)
    out_fp, out_ok = [], []
    for smi in batch:
        m = Chem.MolFromSmiles(smi) if smi else None
        if m is None:
            out_fp.append(np.zeros((NBITS_TOTAL + 7) // 8, dtype=np.uint8))
            out_ok.append(False)
            continue
        b = np.concatenate([
            g2.GetFingerprintAsNumPy(m).astype(np.uint8),
            g3.GetFingerprintAsNumPy(m).astype(np.uint8),
            gr.GetFingerprintAsNumPy(m).astype(np.uint8),
            np.asarray(MACCSkeys.GenMACCSKeys(m), dtype=np.uint8),
        ])
        out_fp.append(np.packbits(b))
        out_ok.append(True)
    return np.stack(out_fp, 0), np.asarray(out_ok, bool)


def build_model_classes():
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    class SinEmb(nn.Module):
        def __init__(self, dim, lo=-2.0, hi=3.2):
            super().__init__()
            n = dim // 2
            wav = torch.pow(10.0, (hi - lo) * torch.linspace(0, 1, n) + lo)
            self.register_buffer("inv", (2 * math.pi) / wav)

        def forward(self, x):
            a = x.unsqueeze(-1) * self.inv
            return torch.cat([torch.sin(a), torch.cos(a)], -1)

    class Block(nn.Module):
        def __init__(self, d, h, drop):
            super().__init__()
            self.h = h
            self.n1 = nn.LayerNorm(d)
            self.qkv = nn.Linear(d, 3 * d)
            self.o = nn.Linear(d, d)
            self.n2 = nn.LayerNorm(d)
            self.ff = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Dropout(drop), nn.Linear(4 * d, d))
            self.drop = nn.Dropout(drop)

        def forward(self, x, pad):
            B, N, D = x.shape
            y = self.n1(x)
            q, k, v = self.qkv(y).view(B, N, 3, self.h, D // self.h).permute(2, 0, 3, 1, 4)
            a = F.scaled_dot_product_attention(q, k, v, attn_mask=(~pad)[:, None, None, :])
            x = x + self.drop(self.o(a.transpose(1, 2).reshape(B, N, D)))
            return x + self.drop(self.ff(self.n2(x)))

    class SpecMolBiEnc(nn.Module):
        def __init__(self, nbits=NBITS_TOTAL, d=512, layers=6, heads=8, emb_dim=512, drop=0.12):
            super().__init__()
            self.mz_emb = SinEmb(d)
            self.nl_emb = SinEmb(d)
            self.pk = nn.Linear(2 * d + 1, d)
            self.prec_emb = SinEmb(d)
            self.ad = nn.Embedding(len(ADDUCT_LIST), d)
            self.ins = nn.Embedding(5, d)
            self.gl = nn.Linear(d + 3, d)
            self.blocks = nn.ModuleList([Block(d, heads, drop) for _ in range(layers)])
            self.norm = nn.LayerNorm(d)
            self.spec_proj = nn.Sequential(nn.Linear(2 * d, 1024), nn.GELU(), nn.Dropout(drop), nn.Linear(1024, emb_dim))
            self.mol_in = nn.Sequential(nn.Linear(nbits, 1536), nn.LayerNorm(1536), nn.GELU(), nn.Dropout(0.20))
            self.mol_res = nn.Sequential(
                nn.Linear(1536, 1536), nn.LayerNorm(1536), nn.GELU(), nn.Dropout(0.20), nn.Linear(1536, 1536)
            )
            self.mol_proj = nn.Sequential(nn.LayerNorm(1536), nn.Linear(1536, emb_dim))
            self.logit_scale = nn.Parameter(torch.tensor(math.log(20.0)))

        def encode_spec(self, mz, it, pad, prec, ad, ins, ce, mode):
            B, N = mz.shape
            nl = (prec[:, None] - mz).clamp(min=0)
            p = self.pk(torch.cat([self.mz_emb(mz), self.nl_emb(nl), it.unsqueeze(-1)], -1))
            g = (
                self.gl(torch.cat([
                    self.prec_emb(prec),
                    (ce / 100.0).unsqueeze(-1),
                    mode.unsqueeze(-1),
                    torch.log1p(prec).unsqueeze(-1) / 10.0,
                ], -1))
                + self.ad(ad)
                + self.ins(ins)
            )
            x = torch.cat([g.unsqueeze(1), p], 1)
            pad2 = torch.cat([torch.zeros(B, 1, dtype=torch.bool, device=pad.device), pad], 1)
            for b in self.blocks:
                x = b(x, pad2)
            x = self.norm(x)
            cls = x[:, 0]
            msk = (~pad2[:, 1:]).float().unsqueeze(-1)
            mean = (x[:, 1:] * msk).sum(1) / msk.sum(1).clamp(min=1)
            return F.normalize(self.spec_proj(torch.cat([cls, mean], -1)), dim=-1)

        def encode_mol(self, fp_bits):
            h = self.mol_in(fp_bits)
            h = h + self.mol_res(h)
            return F.normalize(self.mol_proj(h), dim=-1)

    return SpecMolBiEnc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, default=Path("/content/p12/data"))
    ap.add_argument("--ckpt-a", type=Path, default=Path("/content/p12/arm_A_contrastive_scorer.pt"))
    ap.add_argument("--ckpt-b", type=Path, default=Path("/content/p12/arm_B_contrastive_scorer.pt"))
    ap.add_argument("--excl-json", type=Path, default=Path("/content/p12/fpnet_excluded_identities.json"))
    ap.add_argument("--out", type=Path, default=Path("/content/p12/gate3_freshdev_report.json"))
    args = ap.parse_args()

    ensure_deps()
    import numpy as np
    import polars as pl
    import pyarrow.parquet as pq
    import rdkit
    import torch
    import torch.nn.functional as F

    assert "pandas" not in sys.modules, "pandas must not be imported"

    train_pq, proxy_dir = ensure_kaggle_data(args.data_dir)
    base_p = proxy_dir / "v35_base.parquet"
    m2_p = proxy_dir / "m2_enzyme_orthology.parquet"
    m3_p = proxy_dir / "m3_molecule_alphafold.parquet"

    for p in (train_pq, base_p, m2_p, m3_p):
        got = sha256_file(p)
        assert got == SH_REQUIRED[p.name], f"SHA mismatch {p.name}: {got} != {SH_REQUIRED[p.name]}"

    ckpts = {}
    for name, p in (("arm_A", args.ckpt_a), ("arm_B", args.ckpt_b)):
        if p.exists():
            got = sha256_file(p)
            assert got == SH_REQUIRED[name], f"SHA mismatch {name}: {got} != {SH_REQUIRED[name]}"
            ckpts[name] = p
    assert ckpts, f"No checkpoints found at {args.ckpt_a} or {args.ckpt_b}"

    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    use_amp = dev.type == "cuda"
    amp_dtype = torch.bfloat16 if (use_amp and torch.cuda.is_bf16_supported()) else torch.float16
    log(
        stage="init",
        device=str(dev),
        rdkit=rdkit.__version__,
        script_sha=sha256_file(Path(__file__))[:12],
        ckpts=list(ckpts.keys()),
    )

    # 1. Load FRESHDEV proxy + exact V33a BIO5 P1 score (proxy_screen.py formula)
    d = pl.read_parquet(base_p).sort(["gid", "rank"])
    m2, m3 = {}, {}
    for r_ in pl.read_parquet(m2_p).iter_rows(named=True):
        hub = bool(r_["is_hub_cofactor"])
        ne = int(r_["n_sprot_enzymes"])
        sec = 1.0 if r_["is_secondary_metab_ec"] else 0.0
        m2[r_["ik14"]] = (math.tanh(0.30 * math.log1p(ne) + 0.35 * sec) if not hub else 0.10) * (
            (0.85 if ne > 0 else 0.55) if not hub else 0.15
        )
    for r_ in pl.read_parquet(m3_p).iter_rows(named=True):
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
    cls_ = d["cls"].to_list()
    lab = d["label"].to_numpy()
    sc = d["sc"].to_numpy().astype(np.float64)

    by = defaultdict(list)
    for i, g in enumerate(gids):
        by[g].append(i)
    bio = np.zeros(len(sc), np.float64)
    for g, idx in by.items():
        for i in sorted(idx, key=lambda i: (-sc[i], cks[i]))[:150]:
            bio[i] = 0.28 * (m2.get(cks[i], 0.0) + m3.get(cks[i], 0.0))
    p0 = sc.copy()
    p1 = sc + bio
    key_of = {g: (qkeys_col[idx[0]], cls_[idx[0]]) for g, idx in by.items()}

    uniq_qkeys = sorted(set(qkeys_col))
    excl_check = None
    if args.excl_json.exists():
        manifest_ids = set(json.loads(args.excl_json.read_text()))
        not_in_manifest = sorted(set(uniq_qkeys) - manifest_ids)
        excl_check = {"query_keys": len(uniq_qkeys), "not_in_manifest": len(not_in_manifest)}
        assert len(not_in_manifest) == 0, f"Leakage! {len(not_in_manifest)} query keys not in manifest"

    # 2. Extract query spectra from train.parquet for uniq_qkeys
    schema = pq.read_schema(train_pq)
    has_ins = "instrument_type" in set(schema.names)
    meta_cols = ["inchikey14", "precursor_mz", "adduct", "ionization_mode", "collision_energy_ev"] + (
        ["instrument_type"] if has_ins else []
    )
    tmeta = pl.read_parquet(train_pq, columns=meta_cols).with_row_index("row_id")
    tmeta = tmeta.filter(
        pl.col("inchikey14").is_in(uniq_qkeys) & pl.col("precursor_mz").is_not_null()
    ).sort("row_id")
    rows = tmeta["row_id"].to_numpy().astype(np.int64)
    n_spec = len(rows)
    qkey_to_ix = {k: i for i, k in enumerate(uniq_qkeys)}
    spec_qix = np.fromiter((qkey_to_ix[k] for k in tmeta["inchikey14"].to_list()), np.int64, n_spec)
    prec_s = tmeta["precursor_mz"].to_numpy().astype(np.float32)
    ad_s = np.fromiter((ADDUCT_IX.get(str(a or ""), len(ADDUCT_LIST) - 1) for a in tmeta["adduct"].to_list()), np.int64, n_spec)
    ins_s = (
        np.fromiter((instr_family(s) for s in tmeta["instrument_type"].to_list()), np.int64, n_spec)
        if has_ins else np.full(n_spec, 4, np.int64)
    )
    md_s = np.fromiter((1.0 if str(p or "").lower().startswith("pos") else -1.0 for p in tmeta["ionization_mode"].to_list()), np.float32, n_spec)
    ce_raw = tmeta["collision_energy_ev"]
    if isinstance(ce_raw.dtype, (pl.List, pl.Array)):
        ce_s = ce_raw.list.mean().cast(pl.Float64, strict=False).to_numpy()
    else:
        ce_s = ce_raw.cast(pl.Float64, strict=False).to_numpy()
    ce_s = np.where(np.isfinite(ce_s), ce_s, 30.0).astype(np.float32)

    M_s = np.zeros((n_spec, MAX_PEAKS), np.float32)
    V_s = np.zeros((n_spec, MAX_PEAKS), np.float32)
    K_s = np.zeros(n_spec, np.int16)
    off, j = 0, 0
    for batch in pq.ParquetFile(train_pq).iter_batches(
        batch_size=65536, columns=["ms2_mzs", "ms2_normalized_intensities", "precursor_mz"]
    ):
        lo, hi = np.searchsorted(rows, off), np.searchsorted(rows, off + len(batch))
        if hi > lo:
            b = batch.take(rows[lo:hi] - off)
            for m_, v_, p_ in zip(b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist()):
                pm, pv = prep_peaks(m_, v_, p_)
                k = len(pm)
                M_s[j, :k] = pm
                V_s[j, :k] = pv
                K_s[j] = k
                j += 1
        off += len(batch)
    assert j == n_spec
    ok_s = K_s >= 3
    covered_qkeys = set(spec_qix[ok_s].tolist())
    log(
        stage="query_spectra",
        uniq_qkeys=len(uniq_qkeys),
        covered_qkeys=len(covered_qkeys),
        usable_spectra=int(ok_s.sum()),
        instr_counts=np.bincount(ins_s[ok_s], minlength=5).tolist(),
    )

    # 3. Compute 10,407-bit fingerprints for all unique candidate SMILES in v35_base.parquet
    uniq_smis = sorted(set(s for s in smis if s))
    smi_to_ix = {s: i for i, s in enumerate(uniq_smis)}
    row_smi_ix = np.fromiter((smi_to_ix.get(s, -1) for s in smis), np.int64, len(smis))
    chunks = [uniq_smis[i : i + 1000] for i in range(0, len(uniq_smis), 1000)]
    fps_all, oks_all = [], []
    try:
        with ProcessPoolExecutor(max_workers=os.cpu_count() or 4, mp_context=mp.get_context("fork")) as ex:
            for fp_c, ok_c in ex.map(_fp_worker, chunks, timeout=600):
                fps_all.append(fp_c)
                oks_all.append(ok_c)
    except Exception:
        fps_all, oks_all = [], []
        for ch in chunks:
            fp_c, ok_c = _fp_worker(ch)
            fps_all.append(fp_c)
            oks_all.append(ok_c)
    fp_packed = np.concatenate(fps_all, 0)
    fp_ok = np.concatenate(oks_all, 0)
    del fps_all, oks_all
    gc.collect()
    log(stage="candidate_fps", uniq_smiles=len(uniq_smis), parse_ok=int(fp_ok.sum()), parse_fail=int((~fp_ok).sum()))

    # 4. Evaluation helpers (exact proxy_screen.py metric + paired bootstrap)
    def rr_keys(s):
        per = defaultdict(list)
        for g, idx in by.items():
            order = sorted(idx, key=lambda i: (-s[i], cks[i]))
            r = 0.0
            for k, i in enumerate(order[:25]):
                if lab[i] == 1:
                    r = 1.0 / (k + 1)
                    break
            per[key_of[g]].append(r)
        return {kc: float(np.mean(v)) for kc, v in per.items()}

    def wcomp_level(r_map):
        pres = [c for c in W_COMP if any(kc[1] == c for kc in r_map)]
        return round(sum(W_COMP[c] * float(np.mean([v for kc, v in r_map.items() if kc[1] == c])) for c in pres), 5)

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

    def uniform_rrf(base_s, p12_s, k=30.0, w=0.50):
        out = base_s.copy()
        r1_agree, r1_changed, n_scored = 0, 0, 0
        for g, idx in by.items():
            # Skip if query had no valid spectra (p12_s all NaN)
            if not np.isfinite(p12_s[idx]).any():
                continue
            n_scored += 1
            ord_b = sorted(idx, key=lambda i: (-base_s[i], cks[i]))
            ord_p = sorted(idx, key=lambda i: (-(p12_s[i] if np.isfinite(p12_s[i]) else -1e9), cks[i]))
            if ord_b[0] == ord_p[0]:
                r1_agree += 1
            rb = {i: r for r, i in enumerate(ord_b)}
            rp = {i: r for r, i in enumerate(ord_p)}
            for i in idx:
                out[i] = (1.0 / (k + rb[i])) + (w / (k + rp[i]))
            ord_new = sorted(idx, key=lambda i: (-out[i], cks[i]))
            if ord_new[0] != ord_b[0]:
                r1_changed += 1
        return out, {"scored_groups": n_scored, "r1_agree": r1_agree, "r1_changed": r1_changed}

    r_p0 = rr_keys(p0)
    r_p1 = rr_keys(p1)
    report = {
        "what": "Gate 3 FRESHDEV Top-60 Proxy Screen for P12 Contrastive Scorer (Arm A & Arm B)",
        "inputs_sha256": {k: v for k, v in SH_REQUIRED.items() if k in ("train.parquet", "v35_base.parquet", "m2_enzyme_orthology.parquet", "m3_molecule_alphafold.parquet") or k in ckpts},
        "excl_check": excl_check,
        "groups": len(by),
        "rows": len(sc),
        "uniq_qkeys": len(uniq_qkeys),
        "covered_qkeys": len(covered_qkeys),
        "base_levels": {"P0_V26e": wcomp_level(r_p0), "P1_V33a_BIO5": wcomp_level(r_p1)},
        "P1_vs_P0": paired_boot(r_p1, r_p0),
        "arms": {},
    }

    # 5. Score each checkpoint
    SpecMolBiEnc = build_model_classes()
    bit_shifts = torch.arange(7, -1, -1, device=dev, dtype=torch.uint8)
    fp_packed_t = torch.from_numpy(fp_packed).to(dev)
    ok_ix = np.flatnonzero(ok_s)
    ar = torch.arange(MAX_PEAKS, device=dev)

    @torch.inference_mode()
    def score_ckpt(ckpt_path: Path):
        ck = torch.load(ckpt_path, map_location=dev, weights_only=False)
        model = SpecMolBiEnc(
            nbits=ck.get("nbits", NBITS_TOTAL),
            d=ck.get("d", 512),
            layers=ck.get("layers", 6),
            heads=ck.get("heads", 8),
            emb_dim=ck.get("emb_dim", 512),
        ).to(dev)
        model.load_state_dict(ck["model"])
        model.eval()

        # Encode unique candidate molecules
        mol_embs = []
        for s in range(0, len(uniq_smis), 1024):
            pk = fp_packed_t[s : s + 1024]
            bits = ((pk.unsqueeze(-1) >> bit_shifts) & 1).reshape(len(pk), -1)[:, :NBITS_TOTAL].float()
            if use_amp:
                with torch.autocast("cuda", dtype=amp_dtype):
                    mol_embs.append(model.encode_mol(bits).float())
            else:
                mol_embs.append(model.encode_mol(bits).float())
        mol_embs = torch.cat(mol_embs, 0).cpu().numpy()

        # Encode query spectra & L2-normalize sum per query molecule
        acc = torch.zeros(len(uniq_qkeys), mol_embs.shape[1], device=dev)
        for s in range(0, len(ok_ix), 512):
            sub = ok_ix[s : s + 512]
            k_t = torch.from_numpy(K_s[sub].astype(np.int64)).to(dev)
            pad = ~(ar[None, :] < k_t[:, None])
            m_t = torch.from_numpy(M_s[sub]).to(dev)
            v_t = torch.from_numpy(V_s[sub]).to(dev)
            pr_t = torch.from_numpy(prec_s[sub]).to(dev)
            ad_t = torch.from_numpy(ad_s[sub]).to(dev)
            in_t = torch.from_numpy(ins_s[sub]).to(dev)
            ce_t = torch.from_numpy(ce_s[sub]).to(dev)
            md_t = torch.from_numpy(md_s[sub]).to(dev)
            if use_amp:
                with torch.autocast("cuda", dtype=amp_dtype):
                    zs = model.encode_spec(m_t, v_t, pad, pr_t, ad_t, in_t, ce_t, md_t).float()
            else:
                zs = model.encode_spec(m_t, v_t, pad, pr_t, ad_t, in_t, ce_t, md_t).float()
            q_t = torch.from_numpy(spec_qix[sub]).to(dev)
            acc.index_add_(0, q_t, zs)
        norms = acc.norm(dim=-1, keepdim=True)
        zq = torch.where(norms > 0, F.normalize(acc, dim=-1), torch.full_like(acc, float("nan"))).cpu().numpy()

        # Dot product per row in v35_base.parquet
        sims = np.full(len(sc), np.nan, np.float64)
        for i in range(len(sc)):
            qi = qkey_to_ix[qkeys_col[i]]
            si = row_smi_ix[i]
            if si >= 0 and fp_ok[si] and np.isfinite(zq[qi, 0]):
                sims[i] = float(np.dot(zq[qi], mol_embs[si]))
        del model
        if use_amp:
            torch.cuda.empty_cache()
        return sims

    for arm_name, ckpt_p in ckpts.items():
        log(stage="scoring", arm=arm_name)
        p12_sims = score_ckpt(ckpt_p)
        arm_res = {"standalone": {}, "vs_P1_V33a": {}, "vs_P0_V26e": {}}

        p12_clean = np.where(np.isfinite(p12_sims), p12_sims, -1e9)
        r_alone = rr_keys(p12_clean)
        arm_res["standalone"] = {
            "wcomp": wcomp_level(r_alone),
            "vs_P1": paired_boot(r_alone, r_p1),
        }
        for w in (0.25, 0.50, 1.00):
            tag = f"rrf_k30_w{int(round(w * 100)):03d}"
            s_p1, st_p1 = uniform_rrf(p1, p12_sims, k=30.0, w=w)
            r_s1 = rr_keys(s_p1)
            arm_res["vs_P1_V33a"][tag] = {
                "wcomp": wcomp_level(r_s1),
                "paired": paired_boot(r_s1, r_p1),
                "stats": st_p1,
            }
            s_p0, _ = uniform_rrf(p0, p12_sims, k=30.0, w=w)
            r_s0 = rr_keys(s_p0)
            arm_res["vs_P0_V26e"][tag] = {
                "wcomp": wcomp_level(r_s0),
                "paired": paired_boot(r_s0, r_p0),
            }

        # Apply pre-registered Gate 3 decision rule
        prim = arm_res["vs_P1_V33a"]["rrf_k30_w050"]["paired"]
        any_strong = any(
            v["paired"]["d_wcomp"] >= 0.008 and v["paired"]["lo90"] > 0.002
            for v in arm_res["vs_P1_V33a"].values()
        )
        all_neg = all(
            v["paired"]["d_wcomp"] <= 0.0 or v["paired"]["lo90"] <= -0.005
            for v in arm_res["vs_P1_V33a"].values()
        )
        if (prim["d_wcomp"] >= 0.005 and prim["lo90"] > 0.0) or any_strong:
            verdict = "GO"
        elif all_neg:
            verdict = "NO-GO"
        else:
            verdict = "INCONCLUSIVE"
        arm_res["gate3_verdict"] = verdict
        report["arms"][arm_name] = arm_res
        log(stage="scored", arm=arm_name, verdict=verdict, primary_rrf_w050=prim)

    report["seconds"] = round(time.monotonic() - T0, 1)
    report["pandas_imported"] = "pandas" in sys.modules
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
