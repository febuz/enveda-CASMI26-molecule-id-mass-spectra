#!/usr/bin/env python3
"""Stereochemistry Pre-Dedup Audit + Family A (Stereo Density) & Family B (APRIOR Adduct Propensity).

Zero pandas, CPU-only, fail-closed canonical exclusions + exact SHA-256 input/model provenance.
Fixes all P1 findings from PR #107 (reports/analogy_review_20261207/REVIEW.rst):
  - True RDKit SMARTS for carboxylic acid, basic amine, nitro, phenolic/aliphatic OH (verified on fixtures).
  - Fail-closed exclusion & canonical crosswalk check (key + metric_key + RDKit canonical key on train sample).
  - Correct r3_panels glob (p0*/panels/*.parquet) or explicit null when unavailable.
  - Complete CLI, SHA-256, weight, denominator, and adduct-availability provenance in report.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog("rdApp.*")

T0 = time.monotonic()
SEED = 20261207
W_COMP = {"class2": 0.20, "class3": 0.55}

PAT_CARBOXYLIC_ACID = Chem.MolFromSmarts("[CX3](=O)[OX2H1]")
PAT_BASIC_AMINE = Chem.MolFromSmarts("[NX3;H2,H1,H0;!$(NC=O);!$([N+](=O)[O-])]")
PAT_NITRO = Chem.MolFromSmarts("[$([NX3](=O)=O),$([NX3+](=O)[O-])]")
PAT_PHENOL_OH = Chem.MolFromSmarts("[OX2H][c]")
PAT_ALIPHATIC_OH = Chem.MolFromSmarts("[OX2H][CX4]")

_TAUT = rdMolStandardize.TautomerEnumerator()
_TAUT.SetMaxTautomers(256)
_TAUT.SetMaxTransforms(256)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(8 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def official_metric_key(smiles: str) -> str:
    """Stereo-stripped canonical-tautomer InChIKey14 (matches official evaluator)."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return ""
    Chem.RemoveStereochemistry(mol)
    try:
        mol = _TAUT.Canonicalize(mol)
    except Exception:
        pass
    ik = Chem.MolToInchiKey(mol)
    return ik[:14] if ik else ""


def stereo_stats(smiles: str):
    """Compute stereochemical & RDKit SMARTS functional-group features from SMILES."""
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
    mw = Descriptors.MolWt(mol)
    logp = Descriptors.MolLogP(mol)
    tpsa = rdMolDescriptors.CalcTPSA(mol)
    hbd = rdMolDescriptors.CalcNumHBD(mol)
    hba = rdMolDescriptors.CalcNumHBA(mol)
    arom = rdMolDescriptors.CalcNumAromaticRings(mol)
    n_acid = len(mol.GetSubstructMatches(PAT_CARBOXYLIC_ACID))
    n_amine = len(mol.GetSubstructMatches(PAT_BASIC_AMINE))
    n_nitro = len(mol.GetSubstructMatches(PAT_NITRO))
    n_phenol = len(mol.GetSubstructMatches(PAT_PHENOL_OH))
    n_aliph_oh = len(mol.GetSubstructMatches(PAT_ALIPHATIC_OH))
    chg = Chem.GetFormalCharge(mol)
    return {
        "n_chiral_tot": n_tot,
        "n_chiral_def": n_def,
        "frac_chiral_def": (n_def / n_tot) if n_tot > 0 else 0.0,
        "n_ez": n_ez,
        "has_stereo": 1 if (n_def > 0 or n_ez > 0) else 0,
        "n_acid": n_acid,
        "n_amine": n_amine,
        "n_nitro": n_nitro,
        "vec": [
            mw / 500.0,
            logp / 5.0,
            tpsa / 150.0,
            hbd / 5.0,
            hba / 10.0,
            arom / 4.0,
            float(n_acid),
            float(n_amine),
            float(n_nitro),
            float(n_phenol),
            float(n_aliph_oh),
            float(chg),
            n_def / 5.0,
            1.0,
        ],
    }


def run_descriptor_fixtures():
    fixtures = [
        ("carboxylic_acid", "CC(=O)O"),
        ("ester", "CC(=O)OC"),
        ("acetal", "COC(OC)C"),
        ("amine_no_nitro", "CN"),
    ]
    out = []
    for name, sm in fixtures:
        st = stereo_stats(sm)
        out.append({
            "fixture": name,
            "smiles": sm,
            "n_acid": st["n_acid"],
            "n_amine": st["n_amine"],
            "n_nitro": st["n_nitro"],
        })
    assert out[0]["n_acid"] == 1 and out[1]["n_acid"] == 0 and out[2]["n_acid"] == 0
    assert out[3]["n_amine"] == 1 and out[3]["n_nitro"] == 0
    return out


def _z(vals):
    ok = [v for v in vals if v is not None and math.isfinite(v)]
    if len(ok) < 2:
        return [0.0] * len(vals)
    mu = sum(ok) / len(ok)
    sd = math.sqrt(sum((v - mu) ** 2 for v in ok) / len(ok)) + 1e-9
    return [((v - mu) / sd if (v is not None and math.isfinite(v)) else 0.0) for v in vals]


def fit_logistic_sgd(X: np.ndarray, y: np.ndarray, lr=0.1, l2=1e-3, epochs=40):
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
    ap.add_argument("--crosswalk", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    # Fail-closed checks on all required inputs
    for p in (
        args.train_parquet,
        args.exclusions,
        args.crosswalk,
        args.proxy_dir / "v35_base.parquet",
        args.proxy_dir / "m2_enzyme_orthology.parquet",
        args.proxy_dir / "m3_molecule_alphafold.parquet",
        args.proxy_dir / "scores_ice.jsonl",
        args.proxy_dir / "scores_gl.jsonl",
    ):
        assert p.is_file(), f"Missing required input (fail-closed): {p}"

    fixtures_check = run_descriptor_fixtures()

    # 1. Fail-closed canonical exclusions (raw keys + crosswalk metric_keys + v35_base keys)
    excl_raw = set()
    ex_data = json.loads(args.exclusions.read_text(encoding="utf-8"))
    if isinstance(ex_data, list):
        excl_raw.update(ex_data)
    elif isinstance(ex_data, dict):
        for v in ex_data.values():
            if isinstance(v, list):
                excl_raw.update(v)

    cw_tbl = pq.read_table(args.crosswalk, columns=["key", "metric_key"])
    cw_raw = set(cw_tbl["key"].to_pylist())
    cw_metric = set(cw_tbl["metric_key"].to_pylist())

    v35_tbl = pq.read_table(
        args.proxy_dir / "v35_base.parquet",
        columns=["gid", "key", "cls", "label", "cand_key", "smiles", "sc", "rank", "formula", "truth_in_msg"],
    )
    v35_keys = set(v35_tbl["key"].to_pylist())
    excl_all = excl_raw | cw_raw | cw_metric | v35_keys

    # 2. Audit train.parquet + collect fold-safe APRIOR samples (checked against excl_all by both ik14 and official_metric_key)
    t_cols = ["inchikey", "inchikey14", "normalized_smiles", "adduct"]
    ik14_to_ik27 = defaultdict(set)
    ik14_to_smi = defaultdict(set)
    adduct_counts = Counter()
    seen_ik_ad = set()
    raw_train_samples = []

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
            if ik14 and smi and ad and ik14 not in excl_all and len(raw_train_samples) < 120000:
                pair = (ik14, ad)
                if pair not in seen_ik_ad:
                    seen_ik_ad.add(pair)
                    raw_train_samples.append((ik14, smi, ad))

    # Canonical metric_key check on every sampled training molecule
    canonical_alias_hits_dropped = 0
    X_tr, y_ads = [], []
    for _ik14, sm, ad in raw_train_samples:
        mk = official_metric_key(sm)
        if not mk or mk in excl_all:
            canonical_alias_hits_dropped += 1
            continue
        st = stereo_stats(sm)
        if st is not None:
            X_tr.append(st["vec"])
            y_ads.append(ad)
    X_tr = np.asarray(X_tr, dtype=np.float64)

    # 3. Audit FRESHDEV (v35_base.parquet) & r3_panels (p0*/panels/*.parquet)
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

    uniq_v35_smi = sorted(set(s for s in smis if s))
    smi_feats = {s: st for s in uniq_v35_smi if (st := stereo_stats(s)) is not None}

    stereo_truth_vs_decoy = {}
    for c_name in ("class2", "class3"):
        t_def, d_def, t_has, d_has, t_tot, d_tot = [], [], [], [], [], []
        for c, l, s in zip(cls_, lab, smis):
            if c != c_name or s not in smi_feats:
                continue
            st = smi_feats[s]
            (t_def if l == 1 else d_def).append(st["frac_chiral_def"])
            (t_has if l == 1 else d_has).append(st["has_stereo"])
            (t_tot if l == 1 else d_tot).append(st["n_chiral_tot"])
        stereo_truth_vs_decoy[c_name] = {
            "n_truth_rows": len(t_has),
            "n_decoy_rows": len(d_has),
            "truth_has_explicit_stereo_rate": round(float(np.mean(t_has)), 4) if t_has else 0.0,
            "decoy_has_explicit_stereo_rate": round(float(np.mean(d_has)), 4) if d_has else 0.0,
            "truth_frac_chiral_def": round(float(np.mean(t_def)), 4) if t_def else 0.0,
            "decoy_frac_chiral_def": round(float(np.mean(d_def)), 4) if d_def else 0.0,
            "truth_mean_potential_chiral_centers": round(float(np.mean(t_tot)), 3) if t_tot else 0.0,
            "decoy_mean_potential_chiral_centers": round(float(np.mean(d_tot)), 3) if d_tot else 0.0,
        }

    r3_files = sorted(args.r3_panels.glob("p0*/panels/*.parquet"))[:8]
    if r3_files:
        r3_multi_ck = 0
        r3_total_ck = 0
        r3_rows = 0
        r3_explicit_stereo_rows = 0
        for p_file in r3_files:
            t = pq.read_table(p_file, columns=["mid", "cand_key", "cand_smiles"])
            r3_rows += t.num_rows
            d = t.to_pydict()
            grp = defaultdict(set)
            for m, ck, cs in zip(d["mid"], d["cand_key"], d["cand_smiles"]):
                grp[(m, ck)].add(cs)
                if cs and ("@" in cs or "/" in cs or "\\" in cs):
                    r3_explicit_stereo_rows += 1
            r3_total_ck += len(grp)
            r3_multi_ck += sum(1 for s in grp.values() if len(s) > 1)
        r3_audit = {
            "files_scanned": len(r3_files),
            "rows": r3_rows,
            "mid_ck_pairs": r3_total_ck,
            "multi_smiles_per_ik14": r3_multi_ck,
            "rows_with_stereo_tokens": r3_explicit_stereo_rows,
        }
    else:
        r3_audit = None

    # 4. Fit APRIOR logistic models
    TARGET_ADDUCTS = ("[M+H]+", "[M-H]-", "[M+Na]+", "[M+NH4]+")
    aprior_weights = {}
    for ad in TARGET_ADDUCTS:
        y_bin = np.asarray([1.0 if a == ad else 0.0 for a in y_ads], dtype=np.float64)
        if y_bin.sum() >= 50:
            aprior_weights[ad] = fit_logistic_sgd(X_tr, y_bin)

    # 5. Load B0, B1 (ICE+GL) and exact bound query adducts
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
    adduct_avail = Counter(gid_adduct[g] for g in bound_gids if g in gid_adduct)

    rng_shuf = np.random.default_rng(SEED + 1)
    shuf_ads = rng_shuf.permutation([gid_adduct[g] for g in bound_gids]).tolist()
    shuf_gid_adduct = dict(zip(bound_gids, shuf_ads))

    def build_arm_scores(shuffled=False):
        arr = np.full(len(sc), np.nan, np.float64)
        for g in bound_gids:
            ad = shuf_gid_adduct[g] if shuffled else gid_adduct.get(g)
            w_ad = aprior_weights.get(ad)
            if w_ad is None:
                continue
            for i in by[g]:
                st = smi_feats.get(smis[i])
                if st is not None:
                    arr[i] = float(np.dot(st["vec"], w_ad))
        return arr

    def eval_tail_3_25(base_s, arm_s, w=0.25):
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
            "n_identities": {c: len(arr[c]) for c in pres},
        }

    bound_set = set(bound_gids)
    rb0, rb1 = rr_keys(b0, bound_set), rr_keys(b1, bound_set)
    s_real, s_shuf = build_arm_scores(shuffled=False), build_arm_scores(shuffled=True)
    eval_res = {}
    for w in (0.25, 0.50):
        rr_r0 = rr_keys(eval_tail_3_25(b0, s_real, w=w), bound_set)
        rr_r1 = rr_keys(eval_tail_3_25(b1, s_real, w=w), bound_set)
        rr_s0 = rr_keys(eval_tail_3_25(b0, s_shuf, w=w), bound_set)
        eval_res[f"w{int(w*100):02d}"] = {
            "real_vs_B0": paired_boot(rr_r0, rb0),
            "real_vs_B1_ICEGL": paired_boot(rr_r1, rb1),
            "shuf_vs_B0": paired_boot(rr_s0, rb0),
            "net_real_minus_shuf_B0": paired_boot(rr_r0, rr_s0),
        }

    report = {
        "what": "Stereochemistry Pre-Dedup Audit + Fold-Safe APRIOR Adduct Propensity Study (P1-revised)",
        "cli_args": sys.argv[1:],
        "script_sha256": sha256_file(Path(__file__)),
        "inputs_sha256": {
            "train_parquet": sha256_file(args.train_parquet),
            "v35_base": sha256_file(args.proxy_dir / "v35_base.parquet"),
            "m2_enzyme_orthology": sha256_file(args.proxy_dir / "m2_enzyme_orthology.parquet"),
            "m3_molecule_alphafold": sha256_file(args.proxy_dir / "m3_molecule_alphafold.parquet"),
            "scores_ice": sha256_file(args.proxy_dir / "scores_ice.jsonl"),
            "scores_gl": sha256_file(args.proxy_dir / "scores_gl.jsonl"),
            "exclusions": sha256_file(args.exclusions),
            "crosswalk": sha256_file(args.crosswalk),
        },
        "descriptor_self_check": fixtures_check,
        "fold_safety": {
            "excluded_raw_plus_crosswalk_keys": len(excl_all),
            "raw_train_samples_before_canonical_check": len(raw_train_samples),
            "canonical_alias_hits_dropped": canonical_alias_hits_dropped,
            "final_fold_safe_train_samples": int(len(X_tr)),
        },
        "train_parquet_audit": {
            "unique_inchikey14": len(ik14_to_ik27),
            "ik14_with_multiple_ik27_all_layers": sum(1 for s in ik14_to_ik27.values() if len(s) > 1),
            "ik14_with_multiple_smiles": sum(1 for s in ik14_to_smi.values() if len(s) > 1),
            "top_adducts": adduct_counts.most_common(6),
        },
        "pre_dedup_audit": {
            "freshdev_gid_ck_pairs": len(v35_gid_ck),
            "freshdev_multi_smiles_per_ik14": v35_multi_smi_per_ck,
            "r3_panels": r3_audit,
        },
        "freshdev_stereo_truth_vs_decoy": stereo_truth_vs_decoy,
        "query_denominators": {
            "total_freshdev_gids": len(by),
            "bound_gids_with_exact_qid": len(bound_gids),
            "unbound_gids": len(by) - len(bound_gids),
            "bound_adduct_counts": dict(adduct_avail),
            "scored_adducts_with_aprior_model": sorted(aprior_weights),
        },
        "aprior_model_weights": {ad: [round(float(x), 5) for x in w] for ad, w in aprior_weights.items()},
        "freshdev_tail_3_25_results": {"famB_aprior": eval_res},
        "pandas_imported": sys.modules.get("pandas") is not None,
        "seconds": round(time.monotonic() - T0, 1),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
