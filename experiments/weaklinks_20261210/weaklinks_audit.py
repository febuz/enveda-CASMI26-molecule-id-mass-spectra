#!/usr/bin/env python3
"""Weak-link audit of Finalist-1-Safe (v3 / PopW weights), Claude lane2, 10-12-2026.

Frame: fold-safe R3DEV replay of Safe phases 6-11 (596 views, 239 identities; L2_tims from cv5 fold
models), five_mart_20261210/replay_l2out/out/scored.parquet. View class from its ranks.parquet; G27 truth
category (categories_f766385f) from cat27_v2 headroom_r3dev_views.tcat.

Exact ports of shared_matrix_runtime (finalize_cascade_and_late_dedup, apply_cross_library_inverse_peel_
consensus, apply_feedback_informed_bio5, the stage-10 pre_bio5 composite); each port is parity-checked on the
frame before any variant is read. Variants:
  * LOCO of every finalize channel (others fixed), e5_only, lock_off, fused_only_no_lock;
  * ship_full = L2_tims removed everywhere (stage 8b/9 gone, so ev_dual_neural is absent: the peel
    consensus falls back to e5 and pre_bio5 loses its 0.26 L2 term) plus finalize weight 0 for the four
    channels that are null in every class (neighbor_net, aprior_adduct, stability_peel, bit_loglik).
Inference: cluster bootstrap over truth identities (B=2000); per G27 group a Bonferroni interval over the
groups with a G27 label (no_g27 = truth not in pool, excluded). R3DEV has no timsTOF spectra.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import polars as pl

K = Path("/media/knight2/claude-data/knight1")
D = K / "five_mart_20261210/replay_l2out/out"
FRAME, RANKS, RECEIPT = D / "scored.parquet", D / "ranks.parquet", D / "replay_receipt.json"
HEAD = K / "cat27_v2_20261210/out/headroom_r3dev_views.parquet"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/home/knight2/weaklinks_20261210")

CATS = ("inorganic_or_multicomponent", "porphyrin", "nucleotide", "nucleobase", "flavin_pterin", "steroid",
        "oligosaccharide", "monosaccharide", "peptide", "amino_acid", "glycerophospholipid", "glycerolipid",
        "sphingolipid", "fatty_acyl", "macrolide", "terpenoid", "halogenated", "organosulfur",
        "organophosphorus", "phenolic", "n_heterocycle", "aromatic_hydrocarbon", "aliphatic_hydrocarbon",
        "carboxylic_acid", "alcohol_polyol", "amine", "other")
SAFE_W = {"e5_unbiased": 0.24, "ev_dual_neural": 0.26, "ev_c104_lib_t2_guard": 0.06,
          "ev_peel_xlib_consensus": 0.09, "ev_bruker_timstof_cal": 0.07, "ev_bit_loglik": 0.05,
          "ev_neighbor_net": 0.07, "ev_formula_docs": 0.08, "ev_aprior_adduct": 0.03, "ev_vt0_parent": 0.02,
          "ev_stability_peel": 0.01, "ev_bio5_feedback": 0.02}
NULL4 = ("ev_neighbor_net", "ev_aprior_adduct", "ev_stability_peel", "ev_bit_loglik")
PRE_BIO_W = {"e5_unbiased": 0.34, "ev_dual_neural": 0.26, "ev_c104_lib_t2_guard": 0.08,
             "ev_peel_xlib_consensus": 0.10, "ev_bruker_timstof_cal": 0.08, "ev_neighbor_net": 0.05,
             "ev_formula_docs": 0.05, "ev_aprior_adduct": 0.04}          # notebook cell 23, verbatim
GATE, B = 1.25, 2000
RNG = np.random.default_rng(20261210)
CLASSES = ("class1", "class2", "class3")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def znorm(x):
    x = np.asarray(x, dtype=np.float64)
    return np.zeros_like(x) if x.size <= 1 else (x - float(np.mean(x))) / (float(np.std(x)) + 1e-9)


def rank_desc(x):
    return np.argsort(np.argsort(-x, kind="mergesort")) + 1


t0 = time.time()
OUT.mkdir(parents=True, exist_ok=True)
cols = sorted(set(SAFE_W) | set(PRE_BIO_W) | {"ev_panel_cascade", "score_pre_bio5", "coconut"})
df = pl.read_parquet(FRAME, columns=["molecule_id", "cand_key", "canonical_isomeric_smiles", "source_route", "label", *cols])
n = df.height
mid = df["molecule_id"].to_numpy()
runs = np.flatnonzero(np.r_[True, mid[1:] != mid[:-1]])
assert len(runs) == df["molecule_id"].n_unique(), "molecule rows are not contiguous"
bounds = list(zip(runs.tolist(), np.r_[runs[1:], n].tolist()))
mols = [str(mid[a]) for a, _ in bounds]
ck_all = df["cand_key"].fill_null("").to_list()
smi_all = df["canonical_isomeric_smiles"].fill_null("").to_list()
routes = df["source_route"].fill_null("").to_list()
label = df["label"].fill_null(0).to_numpy()
raw = {c: df[c].to_numpy().astype(np.float64) for c in cols}
chan0 = {c: np.nan_to_num(raw[c], nan=0.0) for c in cols}


def zgroup(x):
    out = np.zeros(n)
    for a, b in bounds:
        out[a:b] = znorm(x[a:b])
    return out


def add_channel(x, z=True):                       # add_evidence_channel
    x = np.nan_to_num(np.asarray(x, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    return zgroup(x) if z else x


def peel_consensus(neural):                       # apply_cross_library_inverse_peel_consensus
    peel, e5, panel = raw["ev_stability_peel"], raw["e5_unbiased"], raw["ev_panel_cascade"]
    sel = 0.35 * e5 + 0.35 * panel + 0.30 * neural
    out = np.zeros(n)
    for a, b in bounds:
        r_p, r_s = rank_desc(peel[a:b]), rank_desc(sel[a:b])
        rs = defaultdict(set)
        for i in range(a, b):
            if ck_all[i]:
                rs[ck_all[i]].add(routes[i])
        for j, i in enumerate(range(a, b)):
            nr = len(rs.get(ck_all[i], ())) if ck_all[i] else 0
            out[i] = 1.0 / (5.0 + r_p[j]) + 1.0 / (5.0 + r_s[j]) + (0.15 if (r_p[j] <= 15 and r_s[j] <= 15) else 0.0) + 0.25 * max(nr - 1, 0)
    return add_channel(out)


def pre_bio(ch, with_l2=True):                    # stage-10 composite
    tot = np.zeros(n)
    for c, w in PRE_BIO_W.items():
        if c == "ev_dual_neural" and not with_l2:
            continue
        tot += w * ch[c]
    return add_channel(tot)


def bio5(pre):                                    # apply_feedback_informed_bio5 (bio cols present: coconut)
    Bm = np.nan_to_num(raw["coconut"], nan=0.0)[:, None]
    out = np.zeros(n)
    for a, b in bounds:
        sp, sB = pre[a:b], Bm[a:b]
        top = np.argsort(-sp, kind="mergesort")[: min(15, b - a)]
        w = np.exp(np.clip(sp[top] - np.max(sp[top]), -10.0, 0.0)); w /= np.sum(w) + 1e-12
        q = np.sum(sB[top] * w[:, None], axis=0)
        out[a:b] = (sB @ q) / ((np.linalg.norm(sB, axis=1) + 1e-12) * (float(np.linalg.norm(q)) + 1e-12))
    return add_channel(out)


# ---- parity of the ports on the frame (L2 present, as replayed)
par = {}
pc = peel_consensus(raw["ev_dual_neural"])
par["peel_xlib_maxabs"] = float(np.max(np.abs(pc - raw["ev_peel_xlib_consensus"])))
pb = pre_bio(chan0, True)
par["pre_bio5_maxabs"] = float(np.max(np.abs(pb - raw["score_pre_bio5"])))
b5 = bio5(raw["score_pre_bio5"])
par["bio5_maxabs"] = float(np.max(np.abs(b5 - raw["ev_bio5_feedback"])))

# ---- per molecule prep for finalize
prep = []
for a, b in bounds:
    codes, gid = {}, np.full(b - a, -1, dtype=np.int64)
    valid = np.zeros(b - a, dtype=bool)
    for j, i in enumerate(range(a, b)):
        if ck_all[i] and smi_all[i]:
            valid[j] = True
            gid[j] = codes.setdefault(ck_all[i], len(codes))
    truth = {codes[ck_all[i]] for j, i in enumerate(range(a, b)) if label[i] == 1 and valid[j]}
    prep.append((a, b, valid, gid, truth, znorm(raw["e5_unbiased"][a:b])))


def finalize(weights, ch, gate=GATE, leader_w=1.0):
    total = np.zeros(n)
    for c, w in weights.items():
        if w != 0.0 and c in ch:
            total += float(w) * ch[c]
    tops, ranks, swaps = [], np.zeros(len(prep), dtype=np.int64), 0
    for m, (a, b, valid, gid, truth, ld) in enumerate(prep):
        ev = znorm(total[a:b])
        rrf = leader_w / (3.0 + rank_desc(ld)) + 0.75 / (3.0 + rank_desc(ev))
        rows = np.flatnonzero(valid)
        if rows.size == 0:
            tops.append(()); continue
        order = rows[np.lexsort((-ev[rows], -rrf[rows], gid[rows]))]
        gs = gid[order]
        firsts = order[np.r_[True, gs[1:] != gs[:-1]]]
        r_rrf, r_ev, r_ld = rrf[firsts], ev[firsts], ld[firsts]
        lb, eb = int(np.argmax(r_ld)), int(np.argmax(r_ev))
        r1 = eb if (eb != lb and float(r_ev[eb] - r_ev[lb]) >= gate) else lb
        swaps += int(r1 != lb)
        top = [r1] + [int(i) for i in np.lexsort((-r_ev, -r_rrf)) if i != r1][:24]
        tops.append(tuple(top))
        ranks[m] = next((k + 1 for k, g in enumerate(top) if g in truth), 0)
    return tops, ranks, swaps


rr = lambda r: np.where(r > 0, 1.0 / np.maximum(r, 1), 0.0)

rc = json.loads(RECEIPT.read_text())
_, pr, ps = finalize({c: w for c, w in rc["evidence_weights"].items() if w}, chan0)
par.update({"finalize_mrr_port": float(rr(pr).mean()), "finalize_mrr_receipt": rc["summary"]["all"]["finalist"]["mrr25"],
            "swaps_port": ps, "swaps_receipt": rc["finalize"]["rank1_margin_swaps"]})
print(json.dumps({"parity": par}), flush=True)
assert abs(par["finalize_mrr_port"] - par["finalize_mrr_receipt"]) < 1e-12 and ps == par["swaps_receipt"]
assert par["peel_xlib_maxabs"] < 1e-6 and par["pre_bio5_maxabs"] < 1e-6 and par["bio5_maxabs"] < 1e-6, "port parity"

# ---- metadata
rk = pl.read_parquet(RANKS).select("_group", "key", "cls")
hd = pl.read_parquet(HEAD).select("_group", pl.col("tcat").cast(pl.Int64))
meta = pl.DataFrame({"_group": mols, "_i": np.arange(len(mols))}).join(rk, on="_group", how="left").join(hd, on="_group", how="left").sort("_i")
assert meta["_group"].to_list() == mols and meta["cls"].null_count() == 0
cls = meta["cls"].to_numpy()
tcat = meta["tcat"].fill_null(-1).to_numpy()
ukeys, kinv = np.unique(meta["key"].to_numpy(), return_inverse=True)
groups = sorted(c for c in set(tcat.tolist()) if c >= 0)
G = sum(1 for c in groups if (tcat == c).sum() >= 5)
alpha_g = 0.05 / max(G, 1)


def boot(d, mask, alpha=0.05):
    if mask.sum() == 0:
        return [None, None]
    ki = kinv[mask]
    s = np.bincount(ki, weights=d[mask], minlength=len(ukeys)); c = np.bincount(ki, minlength=len(ukeys)).astype(float)
    s, c = s[c > 0], c[c > 0]
    draws = RNG.multinomial(len(s), np.full(len(s), 1.0 / len(s)), size=B)
    est = (draws @ s) / np.maximum(draws @ c, 1)
    return [float(np.quantile(est, alpha / 2)), float(np.quantile(est, 1 - alpha / 2))]


# ---- channels for the ship variant (L2 absent everywhere)
ship_ch = dict(chan0)
ship_ch.pop("ev_dual_neural")
ship_ch["ev_peel_xlib_consensus"] = peel_consensus(raw["e5_unbiased"])            # neural -> e5 fallback
ship_ch["score_pre_bio5"] = pre_bio({**chan0, "ev_peel_xlib_consensus": ship_ch["ev_peel_xlib_consensus"]}, False)
ship_ch["ev_bio5_feedback"] = bio5(ship_ch["score_pre_bio5"])
SHIP_W = {c: w for c, w in SAFE_W.items() if c not in NULL4 and c != "ev_dual_neural"}

variants = {"e5_only": ({"e5_unbiased": 1.0}, chan0, GATE, 1.0), "lock_off": (SAFE_W, chan0, -1e18, 1.0),
            "fused_only_no_lock": (SAFE_W, chan0, -1e18, 0.0)}
for c in SAFE_W:
    variants[f"loco:{c}"] = ({k: w for k, w in SAFE_W.items() if k != c}, chan0, GATE, 1.0)
variants["ship_finalize_only"] = (SHIP_W, chan0, GATE, 1.0)
variants["ship_full"] = (SHIP_W, ship_ch, GATE, 1.0)
variants["l2_removed_everywhere_only"] = ({k: w for k, w in SAFE_W.items() if k != "ev_dual_neural"}, ship_ch, GATE, 1.0)

base_tops, base_ranks, base_sw = finalize(SAFE_W, chan0)
base = rr(base_ranks)
res = {"safe_full": {"mrr25": float(base.mean()), "top1": float((base_ranks == 1).mean()), "swaps": base_sw,
                     "by_class": {k: float(base[cls == k].mean()) for k in CLASSES}}}
for name, (w, ch, g, lw) in variants.items():
    tops, ranks, sw = finalize(w, ch, g, lw)
    d = rr(ranks) - base
    chg = np.array([t != bt for t, bt in zip(tops, base_tops)])
    r = {"mrr25": float(rr(ranks).mean()), "top1": float((ranks == 1).mean()), "delta": float(d.mean()),
         "ci95": boot(d, np.ones(len(d), bool)), "better": int((d > 1e-12).sum()), "worse": int((d < -1e-12).sum()),
         "top25_changed": int(chg.sum()), "rank1_changed": int(sum(t[:1] != bt[:1] for t, bt in zip(tops, base_tops))),
         "swaps": sw, "by_class": {}, "by_g27": {}, "g27_bonferroni_significant": []}
    for k in CLASSES:
        m = cls == k
        r["by_class"][k] = {"n": int(m.sum()), "mrr25": float(rr(ranks)[m].mean()), "delta": float(d[m].mean()), "ci95": boot(d, m), "changed": int(chg[m].sum())}
    for c in groups:
        m = tcat == c
        if m.sum() < 5:
            continue
        ci = boot(d, m, alpha_g)
        e = {"n": int(m.sum()), "delta": float(d[m].mean()), "ci_bonf": ci, "changed": int(chg[m].sum()),
             "by_class": {k: [int((m & (cls == k)).sum()), (float(d[m & (cls == k)].mean()) if (m & (cls == k)).any() else None)] for k in CLASSES}}
        r["by_g27"][CATS[c]] = e
        if ci[0] is not None and (ci[0] > 0 or ci[1] < 0):
            r["g27_bonferroni_significant"].append(CATS[c])
    res[name] = r
    print(json.dumps({"variant": name, "delta": round(r["delta"], 4), "ci95": [round(x, 4) for x in r["ci95"]],
                      "class": {k: round(v["delta"], 4) for k, v in r["by_class"].items()},
                      "changed": r["top25_changed"], "r1chg": r["rank1_changed"], "g27_sig": r["g27_bonferroni_significant"]}), flush=True)

activity = {c: round(float(np.mean([np.std(chan0[c][a:b]) > 1e-12 for a, b in bounds])), 4) for c in cols}
out = {"tag": "weaklinks_audit_20261210", "inputs_sha256": {p.name: sha(p) for p in (FRAME, RANKS, HEAD)},
       "script_sha256": sha(Path(__file__)), "views": len(mols), "identities": int(len(ukeys)),
       "class_counts": {k: int((cls == k).sum()) for k in CLASSES}, "g27_labelled_views": int((tcat >= 0).sum()),
       "g27_groups_tested": G, "g27_alpha_bonferroni": alpha_g, "parity": par, "safe_weights": SAFE_W,
       "ship_weights": SHIP_W, "null4": NULL4, "bootstrap": {"B": B, "cluster": "truth identity"},
       "channel_activity_share_of_molecules": activity, "results": res, "seconds": round(time.time() - t0, 1)}
(OUT / "weaklinks_audit.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({"done": True, "seconds": out["seconds"], "G": G}), flush=True)
