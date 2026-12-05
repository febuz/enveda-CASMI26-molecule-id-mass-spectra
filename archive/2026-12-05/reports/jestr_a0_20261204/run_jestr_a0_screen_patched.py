#!/usr/bin/env python3
"""Arm A0 OFAT Screen: JESTR (Bioinformatics 2025, HassounLab/JESTR1, MIT) on FRESHDEV Top-60.

Host-cleared (Marie Killian, 2026-12-04): original pretrained MIT checkpoints trained on
permissible public datasets (MassSpecGym & NPLIB1, 0 NIST) with public training code.

Implements all pre-registered anti-shortcut controls (PREREGISTRATION.md + Claude #1589):
  1. Evaluates BOTH pretrained checkpoints (MassSpecGym & NPLIB1) in one single GPU run (#1552).
  2. Evaluates against BOTH B0 = P1 (V26e + BIO5 M2+M3) AND B1 = P1 + ICE + GL (incremental!).
  3. Mandatory Spectrum-Free / Shuffled-Query Elimination Control: permutes query spectra across
     molecules and reports net spectral gain (real - shuffled) per class.
  4. Mandatory Overlap Split: extracts training InChIKey14 sets from data/MassSpecGym/split.pkl
     and data/NPLIB1/split.pkl and reports all-strata + non-MSG + non-NPLIB1 separately.
  5. Paired identity bootstrap (4,000 draws, W_COMP, SEED=20261124).

Usage on Colab GPU:
  python3 run_jestr_a0_screen.py --out /content/jestr_a0/jestr_a0_report.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pickle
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


def ensure_deps_and_repo(work_dir: Path):
    work_dir.mkdir(parents=True, exist_ok=True)
    need = []
    for mod, pkg in (
        ("polars", "polars"),
        ("pyarrow", "pyarrow"),
        ("rdkit", "rdkit==2026.3.3"),
        ("yaml", "pyyaml"),
        ("dgllife", "dgllife"),
        ("dgl", "dgl"),
    ):
        try:
            __import__(mod)
        except ImportError:
            need.append(pkg)
    if need:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", *need], check=True)

    repo = work_dir / "JESTR1"
    if not repo.exists():
        subprocess.run(
            ["git", "clone", "--depth", "1", "https://github.com/HassounLab/JESTR1.git", str(repo)],
            check=True,
        )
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


def extract_train_ik14s(split_pkl: Path) -> set:
    if not split_pkl.exists():
        return set()
    obj = pickle.loads(split_pkl.read_bytes())
    out = set()

    def _collect(x):
        if isinstance(x, str):
            s = x.strip()
            if len(s) >= 14 and s[:14].isalnum() and s[:14].isupper():
                out.add(s[:14])
        elif isinstance(x, (list, tuple, set)):
            for it in x:
                _collect(it)
        elif isinstance(x, dict):
            for k, v in x.items():
                if str(k).lower() in ("train", "val", "valid", "training"):
                    _collect(v)
                elif isinstance(v, str) and v.lower() in ("train", "val", "valid"):
                    _collect(k)

    _collect(obj)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", type=Path, default=Path("/content/jestr_a0"))
    ap.add_argument("--data-dir", type=Path, default=Path("/content/p12/data"))
    ap.add_argument("--out", type=Path, default=Path("/content/jestr_a0/jestr_a0_report.json"))
    args = ap.parse_args()

    repo, jestr_commit = ensure_deps_and_repo(args.work_dir)
    sys.path.insert(0, str(repo))

    import dgl
    import dgllife.utils as chemutils
    import numpy as np
    import polars as pl
    import pyarrow.parquet as pq
    import torch
    import torch.nn.functional as F
    import yaml
    from rdkit import Chem, RDLogger

    RDLogger.DisableLog("rdApp.*")
    from dataset import get_atom_featurizer, get_bond_featurizer
    from models import INTER_MLP2, MolEnc, SpecEncMLP_BIN
    from utils import get_ms_array

    train_pq, proxy_dir = ensure_kaggle_data(args.data_dir)
    for fn, exp_sha in SH_REQUIRED.items():
        p = train_pq if fn == "train.parquet" else (proxy_dir / fn)
        got = sha256_file(p)
        assert got == exp_sha, f"SHA mismatch {fn}: {got} != {exp_sha}"

    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    params = yaml.safe_load((repo / "params.yaml").read_text())
    if os.environ.get("JESTR_ELEMENTS"):  # PATCH(claude 04-12): NPLIB1 ckpt (2024) was trained with the 10-element list of params.yaml 1aa62af
        params["element_list"] = os.environ["JESTR_ELEMENTS"].split(",")
    log(stage="init", device=str(dev), jestr_commit=jestr_commit[:12], script_sha=sha256_file(Path(__file__))[:12])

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

    # Load ICE + GL scores for B1 incremental comparison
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
            # Preserve group's score scale while reordering within same-formula group
            vals_sorted = sorted([b0[i] for i in ix], reverse=True)
            fused = [a + 0.5 * b + 0.5 * c for a, b, c in zip(zb, zi, zg)]
            ord_ix = [ix[k] for k in sorted(range(len(ix)), key=lambda k: (-fused[k], k))]
            for slot_i, val in zip(ord_ix, vals_sorted):
                b1[slot_i] = val

    # 2. Extract overlap sets from MassSpecGym & NPLIB1 split.pkl
    msg_train_iks = extract_train_ik14s(repo / "data/MassSpecGym/split.pkl")
    if len(msg_train_iks) < 1000:  # PATCH(claude 04-12): split.pkl heuristic found too few keys; use train identities with a MassSpecGym ingest_lib row
        _ml = pl.read_parquet(train_pq, columns=["inchikey14", "ingest_lib"])
        msg_train_iks = set(_ml.filter(pl.col("ingest_lib").cast(pl.String).str.to_lowercase().str.contains("massspecgym") | (pl.col("ingest_lib").cast(pl.String).str.to_lowercase() == "msg"))["inchikey14"].to_list())
    nplib_train_iks = extract_train_ik14s(repo / "data/NPLIB1/split.pkl")
    uniq_qkeys = sorted(set(qkeys_col))
    log(
        stage="overlap_sets",
        msg_train_keys=len(msg_train_iks),
        nplib_train_keys=len(nplib_train_iks),
        q_in_msg=sum(k in msg_train_iks for k in uniq_qkeys),
        q_in_nplib=sum(k in nplib_train_iks for k in uniq_qkeys),
    )

    # 3. Build binned query spectrum arrays from train.parquet (exact JESTR get_ms_array)
    tmeta = pl.read_parquet(train_pq, columns=["inchikey14"]).with_row_index("row_id")
    tmeta = tmeta.filter(pl.col("inchikey14").is_in(uniq_qkeys)).sort("row_id")
    rows = tmeta["row_id"].to_numpy().astype(np.int64)
    qkey_to_ix = {k: i for i, k in enumerate(uniq_qkeys)}
    spec_qix = np.fromiter((qkey_to_ix[k] for k in tmeta["inchikey14"].to_list()), np.int64, len(rows))

    bin_size = int(params["max_mz"] / params["resolution"])
    spec_bins = np.zeros((len(rows), bin_size), np.float32)
    off, j = 0, 0
    for batch in pq.ParquetFile(train_pq).iter_batches(batch_size=65536, columns=["ms2_mzs", "ms2_normalized_intensities"]):
        lo, hi = np.searchsorted(rows, off), np.searchsorted(rows, off + len(batch))
        if hi > lo:
            b = batch.take(rows[lo:hi] - off)
            for m_, v_ in zip(b.column(0).to_pylist(), b.column(1).to_pylist()):
                if m_ and v_:
                    # JESTR get_ms_array expects (intensity, mz) pairs!
                    pairs = [(float(it) * 1000.0, float(mz)) for mz, it in zip(m_, v_) if mz is not None and it is not None and it > 0 and mz >= 1.0]
                    if pairs:
                        spec_bins[j] = get_ms_array(pairs, params["mz_transformation"], params["max_mz"], params["resolution"])
                j += 1
        off += len(batch)
    assert j == len(rows)

    # 4. Build DGL graphs for all unique candidate SMILES
    node_featurizer = get_atom_featurizer(params["atom_feature"], params["element_list"])
    edge_featurizer = get_bond_featurizer(params["bond_feature"], True)
    uniq_smis = sorted(set(s for s in smis if s))
    smi_to_ix = {s: i for i, s in enumerate(uniq_smis)}
    row_smi_ix = np.fromiter((smi_to_ix.get(s, -1) for s in smis), np.int64, len(smis))

    graphs = []
    valid_smi = np.zeros(len(uniq_smis), bool)
    in_dim = None
    for idx_s, s in enumerate(uniq_smis):
        mol = Chem.MolFromSmiles(s)
        g = None
        if mol is not None:
            try:
                g = chemutils.mol_to_bigraph(
                    mol, node_featurizer=node_featurizer, edge_featurizer=edge_featurizer,
                    add_self_loop=True, num_virtual_nodes=0,
                )
            except Exception:
                g = None
        if g is not None and g.num_nodes() > 0:
            if in_dim is None:
                in_dim = g.ndata["h"].shape[1]
            graphs.append(g)
            valid_smi[idx_s] = True
        else:
            graphs.append(None)
    log(stage="graphs", uniq_smiles=len(uniq_smis), valid=int(valid_smi.sum()), in_dim=in_dim)

    # 5. Metric & paired bootstrap helper (with stratum filter!)
    def rr_keys(scores_arr, allowed_qkeys=None):
        per = defaultdict(list)
        for g, idx in by.items():
            qk, c_ = key_of[g]
            if allowed_qkeys is not None and qk not in allowed_qkeys:
                continue
            order = sorted(idx, key=lambda i: (-scores_arr[i], cks[i]))
            r = 0.0
            for k, i in enumerate(order[:25]):
                if lab[i] == 1:
                    r = 1.0 / (k + 1)
                    break
            per[(qk, c_)].append(r)
        return {kc: float(np.mean(v)) for kc, v in per.items()}

    def paired_boot(r_new, r_ref, boot=4000):
        rng = np.random.default_rng(SEED)
        ks = sorted(r_new)
        byc = defaultdict(list)
        for kc in ks:
            byc[kc[1]].append(r_new[kc] - r_ref[kc])
        pres = [c for c in W_COMP if byc.get(c)]
        if not pres:
            return {"d_wcomp": None, "n": {}}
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

    # 6. Evaluate BOTH MassSpecGym and NPLIB1 checkpoints
    CKPT_SETS = {
        "MassSpecGym": {
            "mol": repo / "data/MassSpecGym/pretrained_mol_enc_model_1741546103623_best.pt",
            "spec": repo / "data/MassSpecGym/pretrained_spec_enc_model_1741546103623_best.pt",
            "inter": repo / "data/MassSpecGym/pretrained_inter_model_1741546103623_best.pt",
            "excl_keys": msg_train_iks,
        },
        "NPLIB1": {
            "mol": repo / "data/NPLIB1/pretrained_mol_enc_model_1707829192911_best.pt",
            "spec": repo / "data/NPLIB1/pretrained_spec_enc_model_1707829192911_best.pt",
            "inter": repo / "data/NPLIB1/pretrained_inter_model_1707829192911_best.pt",
            "excl_keys": nplib_train_iks,
        },
    }

    CKPT_SETS = {k: v for k, v in CKPT_SETS.items() if k in os.environ.get("JESTR_CKPTS", "MassSpecGym,NPLIB1").split(",")}  # PATCH(claude 04-12)
    report = {
        "what": "Arm A0 OFAT Screen: JESTR (HassounLab/JESTR1 MIT, MassSpecGym + NPLIB1) with Shuffled-Query Elimination Control",
        "jestr_commit": jestr_commit,
        "inputs_sha256": SH_REQUIRED,
        "checkpoints": {},
    }

    valid_ixs = [i for i, ok in enumerate(valid_smi) if ok]
    rng_shuf = np.random.default_rng(SEED + 99)

    @torch.inference_mode()
    def eval_ckpt(name, cfg):
        mol_enc = MolEnc(params, in_dim).to(dev)
        spec_enc = SpecEncMLP_BIN(params, bin_size).to(dev)
        inter_mlp = INTER_MLP2(params).to(dev)
        mol_enc.load_weights(str(cfg["mol"]))
        spec_enc.load_weights(str(cfg["spec"]))
        inter_mlp.load_weights(str(cfg["inter"]))
        mol_enc.eval(); spec_enc.eval(); inter_mlp.eval()

        # Encode candidate molecules in batches
        mol_embs = np.zeros((len(uniq_smis), params["final_embedding_dim"]), np.float32)
        for s in range(0, len(valid_ixs), 256):
            sub = valid_ixs[s : s + 256]
            bg = dgl.batch([graphs[i] for i in sub]).to(dev)
            emb = mol_enc(bg, bg.ndata["h"].float()).cpu().numpy()
            for j_i, orig_i in enumerate(sub):
                mol_embs[orig_i] = emb[j_i]

        # Encode query spectra & mean-pool per query molecule
        q_embs = np.zeros((len(uniq_qkeys), params["final_embedding_dim"]), np.float32)
        q_cnt = np.zeros(len(uniq_qkeys), np.int32)
        for s in range(0, len(rows), 512):
            x = torch.from_numpy(spec_bins[s : s + 512]).to(dev)
            se = spec_enc(x, None, None, None).cpu().numpy()
            for j_i in range(len(se)):
                qi = int(spec_qix[s + j_i])
                q_embs[qi] += se[j_i]
                q_cnt[qi] += 1
        for qi in range(len(uniq_qkeys)):
            if q_cnt[qi] > 0:
                q_embs[qi] /= float(q_cnt[qi])

        # Shuffled-query spectrum embeddings (mandatory spectrum-free elimination control #1589!)
        perm = rng_shuf.permutation(len(uniq_qkeys))
        q_embs_shuf = q_embs[perm]

        def _score_pairs(qe_arr):
            cos_s = np.full(len(sc), np.nan, np.float64)
            int_s = np.full(len(sc), np.nan, np.float64)
            row_qi = np.fromiter((qkey_to_ix[k] for k in qkeys_col), np.int64, len(sc))
            ok_r = np.flatnonzero((row_smi_ix >= 0) & valid_smi[np.maximum(row_smi_ix, 0)] & (q_cnt[row_qi] > 0))
            for s in range(0, len(ok_r), 2048):
                sub = ok_r[s : s + 2048]
                mt = torch.from_numpy(mol_embs[row_smi_ix[sub]]).to(dev)
                st = torch.from_numpy(qe_arr[row_qi[sub]]).to(dev)
                cs = F.cosine_similarity(mt, st, dim=-1).cpu().numpy()
                it = inter_mlp(mt, st).squeeze(-1).cpu().numpy()
                cos_s[sub] = cs
                int_s[sub] = it
            return cos_s, int_s

        real_cos, real_int = _score_pairs(q_embs)
        shuf_cos, shuf_int = _score_pairs(q_embs_shuf)

        non_ov_keys = {k for k in uniq_qkeys if k not in cfg["excl_keys"]}
        strata = {"all": None, "non_overlap": non_ov_keys}
        res = {
            "ckpt_sha256": {k: sha256_file(cfg[k]) for k in ("mol", "spec", "inter")},
            "non_overlap_qkeys": len(non_ov_keys),
            "strata": {},
        }
        for st_name, allow in strata.items():
            rb0 = rr_keys(b0, allow)
            rb1 = rr_keys(b1, allow)
            st_out = {}
            for tag, arr_real, arr_shuf in (("inter_mlp2", real_int, shuf_int), ("cosine", real_cos, shuf_cos)):
                st_out[tag] = {}
                for w in (0.25, 0.50):
                    r_real_b0 = rr_keys(fuse_z(b0, arr_real, w=w), allow)
                    r_shuf_b0 = rr_keys(fuse_z(b0, arr_shuf, w=w), allow)
                    r_real_b1 = rr_keys(fuse_z(b1, arr_real, w=w), allow)
                    st_out[tag][f"w{int(w*100):02d}"] = {
                        "real_vs_B0": paired_boot(r_real_b0, rb0),
                        "shuf_vs_B0": paired_boot(r_shuf_b0, rb0),
                        "net_real_minus_shuf_B0": paired_boot(r_real_b0, r_shuf_b0),
                        "real_vs_B1_ICEGL": paired_boot(r_real_b1, rb1),
                    }
            res["strata"][st_name] = st_out
        return res

    for cname, cfg in CKPT_SETS.items():
        log(stage="eval_jestr", ckpt=cname)
        report["checkpoints"][cname] = eval_ckpt(cname, cfg)
        log(stage="done_jestr", ckpt=cname, non_ov=report["checkpoints"][cname]["non_overlap_qkeys"])

    report["seconds"] = round(time.monotonic() - T0, 1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
