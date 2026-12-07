#!/usr/bin/env python3
"""Stereochemistry Pre-Dedup Audit + Family A (Stereo Density) & Family B (APRIOR Adduct Propensity).

Zero pandas, CPU-only, strictly fold-safe against FRESHDEV / NP-DEV / FPNet exclusions.
Evaluates:
  1. Pre-dedup stereochemistry & InChIKey14-vs-InChIKey27 audit on train.parquet, r3_panels, and FRESHDEV.
  2. Family A (stereochemical definition features) & Family B (APRIOR adduct propensity trained ONLY on
     fold-safe train.parquet) on FRESHDEV Top-60 (ranks 3-25, top-2 frozen) vs B0 and B1 (ICE+GL)
     with 4,000-draw paired bootstrap and mandatory shuffled-adduct control.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, rdMolDescriptors

RDLogger.DisableLog("rdApp.*")

T0 = time.monotonic()
SEED = 20261207
W_COMP = {"class2": 0.20, "class3": 0.55}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(8 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def stereo_stats(smiles: str):
    """Compute exact stereochemical & functional-group features from full isomeric SMILES."""
    if not smiles:
        return None
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    chiral = Chem.FindMolChiralCenters(mol, includeUnassigned=True, useLegacyImplementation=False)
    n_tot = len(chiral)
    n_def = sum(1 for _idx, tag in chiral if tag in ("R", "S"))
    n_ez = sum(
        1
        for b in mol.GetBonds()
        if b.GetBondType() == Chem.rdchem.BondType.DOUBLE
        and b.GetStereo() in (Chem.rdchem.BondStereo.STEREOE, Chem.rdchem.BondStereo.STEREOZ)
    )
    # Functional-group & physicochemical features for APRIOR adduct propensity
    mw = Descriptors.MolWt(mol)
    logp = Descriptors.MolLogP(mol)
    tpsa = rdMolDescriptors.CalcTPSA(mol)
    hbd = rdMolDescriptors.CalcNumHBD(mol)
    hba = rdMolDescriptors.CalcNumHBA(mol)
    arom = rdMolDescriptors.CalcNumAromaticRings(mol)
    # Simple SMARTS counts for ionization propensity
    n_acid = sum(1 for a in mol.GetAtoms() if a.GetAtomicNum() == 6 and any(
        n.GetAtomicNum() == 8 for n in a.GetNeighbors()
    ) and sum(1 for n in a.GetNeighbors() if n.GetAtomicNum() == 8) >= 2)
    n_nitro = sum(1 for a in mol.GetAtoms() if a.GetAtomicNum() == 7)
    n_oxy = sum(1 for a in mol.GetAtoms() if a.GetAtomicNum() == 8)
    chg = Chem.GetFormalCharge(mol)
    return {
        "n_chiral_tot": n_tot,
        "n_chiral_def": n_def,
        "frac_chiral_def": (n_def / n_tot) if n_tot > 0 else 0.0,
        "n_ez": n_ez,
        "has_stereo": 1 if (n_def > 0 or n_ez > 0) else 0,
        "vec": [
            mw / 500.0,
            logp / 5.0,
            tpsa / 150.0,
            hbd / 5.0,
            hba / 10.0,
            arom / 4.0,
            n_acid / 2.0,
            n_nitro / 5.0,
            n_oxy / 8.0,
            float(chg),
            n_def / 5.0,
            1.0,
        ],
    }


def _z(vals):
    ok = [v for v in vals if v is not None and math.isfinite(v)]
    if len(ok) < 2:
        return [0.0] * len(vals)
    mu = sum(ok) / len(ok)
    sd = math.sqrt(sum((v - mu) ** 2 for v in ok) / len(ok)) + 1e-9
    return [((v - mu) / sd if (v is not None and math.isfinite(v)) else 0.0) for v in vals]


def fit_logistic_sgd(X: np.ndarray, y: np.ndarray, lr=0.1, l2=1e-3, epochs=40):
    """Pure-numpy L2-regularized logistic regression (zero pandas/sklearn dependency)."""
    w = np.zeros(X.shape[1], dtype=np.float64)
    rng = np.random.default_rng(SEED)
    n = len(X)
    bs = 4096
    for _ in range(epochs):
        perm = rng.permutation(n)
        for start in range(0, n, bs):
            idx = perm[start : start + bs]
            xb, yb = X[idx], y[idx]
            logits = np.clip(xb @ w, -20.0, 20.0)
            p = 1.0 / (1.0 + np.exp(-logits))
            grad = (xb.T @ (p - yb)) / len(idx) + l2 * w
            w -= lr * grad
    return w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-parquet", type=Path, required=True)
    ap.add_argument("--proxy-dir", type=Path, required=True)
    ap.add_argument("--r3-panels", type=Path, required=True)
    ap.add_argument("--exclusions", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    # 1. Load exclusion InChIKey14 set (fold-safety)
    excl = set()
    if args.exclusions.exists():
        ex_data = json.loads(args.exclusions.read_text(encoding="utf-8"))
        if isinstance(ex_data, list):
            excl.update(ex_data)
        elif isinstance(ex_data, dict):
            for v in ex_data.values():
                if isinstance(v, list):
                    excl.update(v)

    v35_tbl = pq.read_table(
        args.proxy_dir / "v35_base.parquet",
        columns=["gid", "key", "cls", "label", "cand_key", "smiles", "sc", "rank", "formula", "truth_in_msg"],
    )
    v35_keys = set(v35_tbl["key"].to_pylist())
    excl |= v35_keys

    # 2. Audit train.parquet stereochemistry (InChIKey14 vs InChIKey27) + build fold-safe APRIOR dataset
    t_cols = ["inchikey", "inchikey14", "normalized_smiles", "adduct"]
    ik14_to_ik27 = defaultdict(set)
    ik14_to_smi = defaultdict(set)
    adduct_counts = Counter()
    # Sample 1 row per (inchikey14, adduct) for fold-safe APRIOR training (max 120k rows)
    seen_ik_ad = set()
    train_samples = []  # (smiles, adduct)

    for batch in pq.ParquetFile(args.train_parquet).iter_batches(batch_size=131072, columns=t_cols):
        d = batch.to_pydict()
        for ik27, ik14, smi, ad in zip(d["inchikey"], d["inchikey14"], d["normalized_smiles"], d["adduct"]):
            if ik14:
                if ik27:
                    ik14_to_ik27[ik14].add(ik27)
                if smi:
                    ik14_to_smi[ik14].add(smi)
            if ad:
                adduct_counts[ad] += 1
            if ik14 and smi and ad and ik14 not in excl and len(train_samples) < 120000:
                pair = (ik14, ad)
                if pair not in seen_ik_ad:
                    seen_ik_ad.add(pair)
                    train_samples.append((smi, ad))

    n_ik14_train = len(ik14_to_ik27)
    n_multi_ik27 = sum(1 for s in ik14_to_ik27.values() if len(s) > 1)
    n_multi_smi = sum(1 for s in ik14_to_smi.values() if len(s) > 1)

    # 3. Audit FRESHDEV (v35_base.parquet) & r3_panels (p00..p07) pre-dedup stereochemistry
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

    v35_gid_ck = defaultdict(set)
    for g, ck, sm in zip(gids, cks, smis):
        v35_gid_ck[(g, ck)].add(sm)
    v35_multi_smi_per_ck = sum(1 for s in v35_gid_ck.values() if len(s) > 1)

    # Compute RDKit stereo stats on unique FRESHDEV candidate SMILES
    uniq_v35_smi = sorted(set(s for s in smis if s))
    smi_feats = {}
    for s in uniq_v35_smi:
        st = stereo_stats(s)
        if st is not None:
            smi_feats[s] = st

    # Compare truth (label==1) vs decoys (label==0) per class in FRESHDEV
    stereo_truth_vs_decoy = {}
    for c_name in ("class2", "class3"):
        t_def, d_def, t_has, d_has, t_tot, d_tot = [], [], [], [], [], []
        for c, l, s in zip(cls_, lab, smis):
            if c != c_name or s not in smi_feats:
                continue
            st = smi_feats[s]
            if l == 1:
                t_def.append(st["frac_chiral_def"])
                t_has.append(st["has_stereo"])
                t_tot.append(st["n_chiral_tot"])
            else:
                d_def.append(st["frac_chiral_def"])
                d_has.append(st["has_stereo"])
                d_tot.append(st["n_chiral_tot"])
        stereo_truth_vs_decoy[c_name] = {
            "n_truth_rows": len(t_has),
            "n_decoy_rows": len(d_has),
            "truth_has_stereo_rate": round(float(np.mean(t_has)), 4) if t_has else 0.0,
            "decoy_has_stereo_rate": round(float(np.mean(d_has)), 4) if d_has else 0.0,
            "truth_frac_chiral_def": round(float(np.mean(t_def)), 4) if t_def else 0.0,
            "decoy_frac_chiral_def": round(float(np.mean(d_def)), 4) if d_def else 0.0,
            "truth_mean_chiral_tot": round(float(np.mean(t_tot)), 3) if t_tot else 0.0,
            "decoy_mean_chiral_tot": round(float(np.mean(d_tot)), 3) if d_tot else 0.0,
        }

    # Check r3_panels (p00..p07) pre-dedup cand_key vs cand_smiles multiplicity
    r3_multi_ck = 0
    r3_total_ck = 0
    r3_rows = 0
    for p_file in sorted(args.r3_panels.glob("p0*/p*.parquet"))[:8]:
        t = pq.read_table(p_file, columns=["mid", "cand_key", "cand_smiles"])
        r3_rows += t.num_rows
        d = t.to_pydict()
        grp = defaultdict(set)
        for m, ck, cs in zip(d["mid"], d["cand_key"], d["cand_smiles"]):
            grp[(m, ck)].add(cs)
        r3_total_ck += len(grp)
        r3_multi_ck += sum(1 for s in grp.values() if len(s) > 1)

    # 4. Fit fold-safe APRIOR adduct propensity models on train_samples
    TARGET_ADDUCTS = ("[M+H]+", "[M-H]-", "[M+Na]+", "[M+NH4]+")
    X_tr, y_ads = [], []
    for sm, ad in train_samples:
        st = stereo_stats(sm)
        if st is not None:
            X_tr.append(st["vec"])
            y_ads.append(ad)
    X_tr = np.asarray(X_tr, dtype=np.float64)
    aprior_weights = {}
    for ad in TARGET_ADDUCTS:
        y_bin = np.asarray([1.0 if a == ad else 0.0 for a in y_ads], dtype=np.float64)
        if y_bin.sum() >= 50:
            aprior_weights[ad] = fit_logistic_sgd(X_tr, y_bin)

    # 5. Load B0, B1 (ICE+GL) and exact query adducts from train.parquet via scores_ice/gl qids
    m2, m3 = {}, {}
    m2_tbl = pq.read_table(args.proxy_dir / "m2_enzyme_orthology.parquet")
    for ik14, hub, ne, sec_b in zip(
        m2_tbl["ik14"].to_pylist(), m2_tbl["is_hub_cofactor"].to_pylist(),
        m2_tbl["n_sprot_enzymes"].to_pylist(), m2_tbl["is_secondary_metab_ec"].to_pylist(),
    ):
        hub, ne, sec = bool(hub), int(ne), (1.0 if sec_b else 0.0)
        m2[ik14] = (math.tanh(0.30 * math.log1p(ne) + 0.35 * sec) if not hub else 0.10) * (
            (0.85 if ne > 0 else 0.55) if not hub else 0.15
        )
    m3_tbl = pq.read_table(args.proxy_dir / "m3_molecule_alphafold.parquet")
    for ik14, mgp, mfvh, has_af, rmsd, clash in zip(
        m3_tbl["ik14"].to_pylist(), m3_tbl["max_global_plddt"].to_pylist(),
        m3_tbl["max_frac_plddt_very_high"].to_pylist(), m3_tbl["has_afill_pocket"].to_pylist(),
        m3_tbl["min_afill_local_rmsd"].to_pylist(), m3_tbl["min_afill_clash_count"].to_pylist(),
    ):
        sq = float(mgp) / 100.0 * (0.5 + 0.5 * float(mfvh))
        pb = 0.35 * math.exp(-max(float(rmsd), 0.0)) / (1.0 + 0.25 * max(int(clash or 0), 0)) if (has_af and rmsd is not None) else 0.0
        m3[ik14] = min(max(sq * 0.65 + pb, 0.0), 1.0) * (0.90 if has_af else 0.65)

    by = defaultdict(list)
    for i, g in enumerate(gids):
        by[g].append(i)
    key_of = {g: (qkeys_col[idx[0]], cls_[idx[0]]) for g, idx in by.items()}

    bio = np.zeros(len(sc), np.float64)
    for g, idx in by.items():
        for i in sorted(idx, key=lambda i: (-sc[i], cks[i]))[:150]:
            bio[i] = 0.28 * (m2.get(cks[i], 0.0) + m3.get(cks[i], 0.0))
    b0 = sc + bio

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

    s_ice = _load_s(args.proxy_dir / "scores_ice.jsonl")
    s_gl = _load_s(args.proxy_dir / "scores_gl.jsonl")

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

    bound_gids = sorted(g for g in by if gid_to_qids.get(g))
    target_qids = sorted({qid for g in bound_gids for qid in gid_to_qids[g]})
    target_arr = np.asarray(target_qids, dtype=np.int64)
    qid_adduct = {}
    off = 0
    for batch in pq.ParquetFile(args.train_parquet).iter_batches(batch_size=65536, columns=["adduct"]):
        lo = int(np.searchsorted(target_arr, off))
        hi = int(np.searchsorted(target_arr, off + len(batch)))
        if hi > lo:
            sub = batch.take(target_arr[lo:hi] - off)
            for k, qid in enumerate(target_arr[lo:hi].tolist()):
                qid_adduct[qid] = str(sub.column(0)[k].as_py() or "").strip()
        off += len(batch)

    gid_adduct = {}
    for g in bound_gids:
        ads = [qid_adduct[q] for q in gid_to_qids[g] if q in qid_adduct]
        if ads:
            gid_adduct[g] = Counter(ads).most_common(1)[0][0]

    # 6. Score Family A (stereo_def) and Family B (APRIOR adduct logit) + shuffled adduct control on ranks 3-25
    rng_shuf = np.random.default_rng(SEED + 1)
    shuf_ads = rng_shuf.permutation([gid_adduct[g] for g in bound_gids]).tolist()
    shuf_gid_adduct = dict(zip(bound_gids, shuf_ads))

    def build_arm_scores(use_aprior=False, use_stereo=False, shuffled=False):
        arr = np.full(len(sc), np.nan, np.float64)
        for g in bound_gids:
            ad = shuf_gid_adduct[g] if shuffled else gid_adduct.get(g)
            w_ad = aprior_weights.get(ad) if use_aprior else None
            for i in by[g]:
                st = smi_feats.get(smis[i])
                if st is None:
                    continue
                val = 0.0
                if use_stereo:
                    val += float(st["has_stereo"]) + 0.5 * float(st["frac_chiral_def"])
                if use_aprior and w_ad is not None:
                    val += float(np.dot(st["vec"], w_ad))
                arr[i] = val
        return arr

    def eval_tail_3_25(base_s, arm_s, w=0.25):
        """Freeze ranks 1-2 (top-2 locked), reorder ranks 3-25 by z(base) + w*z(arm)."""
        out = base_s.copy()
        for g in bound_gids:
            idx = sorted(by[g], key=lambda i: (-base_s[i], cks[i]))
            if len(idx) <= 2:
                continue
            tail = idx[2:25]
            va = [float(arm_s[i]) if np.isfinite(arm_s[i]) else None for i in tail]
            if sum(v is not None for v in va) < 2:
                continue
            zb, za = _z([base_s[i] for i in tail]), _z(va)
            vals_sorted = sorted([base_s[i] for i in tail], reverse=True)
            fused = [a + w * b for a, b in zip(zb, za)]
            ord_ix = [tail[k] for k in sorted(range(len(tail)), key=lambda k: (-fused[k], k))]
            for slot_i, val in zip(ord_ix, vals_sorted):
                out[slot_i] = val
        return out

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
        byc = defaultdict(list)
        for kc in sorted(r_new):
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
        }

    bound_set = set(bound_gids)
    rb0, rb1 = rr_keys(b0, bound_set), rr_keys(b1, bound_set)
    arms = {
        "famA_stereo": (build_arm_scores(use_stereo=True), None),
        "famB_aprior": (build_arm_scores(use_aprior=True, shuffled=False), build_arm_scores(use_aprior=True, shuffled=True)),
        "famAB_combined": (build_arm_scores(use_aprior=True, use_stereo=True, shuffled=False), build_arm_scores(use_aprior=True, use_stereo=True, shuffled=True)),
    }
    eval_res = {}
    for name, (s_real, s_shuf) in arms.items():
        eval_res[name] = {}
        for w in (0.25, 0.50):
            rr_r0 = rr_keys(eval_tail_3_25(b0, s_real, w=w), bound_set)
            rr_r1 = rr_keys(eval_tail_3_25(b1, s_real, w=w), bound_set)
            entry = {
                "real_vs_B0": paired_boot(rr_r0, rb0),
                "real_vs_B1_ICEGL": paired_boot(rr_r1, rb1),
            }
            if s_shuf is not None:
                rr_s0 = rr_keys(eval_tail_3_25(b0, s_shuf, w=w), bound_set)
                entry["shuf_vs_B0"] = paired_boot(rr_s0, rb0)
                entry["net_real_minus_shuf_B0"] = paired_boot(rr_r0, rr_s0)
            eval_res[name][f"w{int(w*100):02d}"] = entry

    report = {
        "what": "Stereochemistry Pre-Dedup Audit + Family A & Family B (APRIOR) Panel Study",
        "train_parquet_audit": {
            "unique_inchikey14": n_ik14_train,
            "ik14_with_multiple_ik27_stereoisomers": n_multi_ik27,
            "frac_ik14_multi_ik27": round(n_multi_ik27 / max(n_ik14_train, 1), 4),
            "ik14_with_multiple_smiles": n_multi_smi,
            "top_adducts": adduct_counts.most_common(6),
            "aprior_train_samples_fold_safe": len(X_tr),
        },
        "pre_dedup_audit": {
            "freshdev_gid_ck_pairs": len(v35_gid_ck),
            "freshdev_multi_smiles_per_ik14": v35_multi_smi_per_ck,
            "r3_panels_sample_rows": r3_rows,
            "r3_panels_mid_ck_pairs": r3_total_ck,
            "r3_panels_multi_smiles_per_ik14": r3_multi_ck,
        },
        "freshdev_stereo_truth_vs_decoy": stereo_truth_vs_decoy,
        "freshdev_tail_3_25_results": eval_res,
        "seconds": round(time.monotonic() - T0, 1),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
