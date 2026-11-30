"""Fixed-pool, identity-separated V30 discovery and replication."""
import hashlib
import itertools
import json
import math
import os
import time
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import polars as pl
from rdkit import Chem, RDLogger, rdBase
from rdkit.Chem import Descriptors, MACCSkeys, rdMolDescriptors

RDLogger.DisableLog("rdApp.*")
ROOT = Path(os.environ.get("V30_INPUT", "/kaggle/input"))
DATA = next(ROOT.rglob("refs.parquet")).parent
OUT = Path(os.environ.get("V30_OUTPUT", "/kaggle/working"))
W = {"class1": 0.25, "class2": 0.20, "class3": 0.55}
# Immutable panel replay. Validate bytes before opening any evaluation labels.
PANEL_HASHES = {
    "BLIND.parquet": "d93f86b9d78262a646731752262c25d09e4e5864bdcc888ad1006ec1095ba607",
    "FRESHDEV.parquet": "68f2f4d1426ddcb9653c3c0c6936ea70aa9d23458500ec89aa5c7d3b6ad32f8c",
    "queries.parquet": "009826fb870751aa9cea58c865849af59af5893a071f79d6ca35665d8a89908e",
    "R3EVAL.parquet": "211f7726bb708520d1fabb7155b0737bbcceaf4c4dbae3e2803f388ccc96b852",
    "refs.parquet": "63807f7ecd646e8aa131f9daaf73c34e252b8e4b00bfd78b333860b9f197e4b3",
    "groups.json": "15048d8e262e1948ad553ac944fb175ac50bbb499912fe74d24e33ee34f762c2",
}
for filename, expected_hash in PANEL_HASHES.items():
    if hashlib.sha256((DATA / filename).read_bytes()).hexdigest() != expected_hash:
        raise ValueError(f"Input digest mismatch: {filename}")
GROUPS = json.loads((DATA / "groups.json").read_text())
QUERIES = {
    r["row"]: r for r in pl.read_parquet(DATA / "queries.parquet").iter_rows(named=True)
}
PERM = np.random.default_rng(30).permutation(167)
ARMS = ["base", "single", "shuffle", "A", "analog", "B", "AB"]


@lru_cache(maxsize=80000)
def structure(s):
    m = Chem.MolFromSmiles(s)
    if m is None:
        return None, "", np.zeros(167)
    Chem.RemoveStereochemistry(m)
    return (
        m,
        rdMolDescriptors.CalcMolFormula(m),
        np.array(MACCSkeys.GenMACCSKeys(m), dtype=float),
    )


def peaks(q):
    mz = np.asarray(q["ms2_mzs"], float)
    intensity = np.asarray(q["ms2_normalized_intensities"], float)
    keep = np.flatnonzero((mz > 20) & (mz < q["precursor_mz"] - 1) & (intensity > 0))
    return mz[keep[np.argsort(-intensity[keep], kind="stable")[:12]]]


def tokens(q):
    p = peaks(q)[:8]
    return sorted(
        {("p", round(x)) for x in p} | {("l", round(q["precursor_mz"] - x)) for x in p}
    )


def signatures(q):
    ts = tokens(q)
    # A fragment and its own precursor complement are redundant.
    return [(t,) for t in ts] + [
        pair
        for pair in itertools.combinations(ts, 2)
        if pair[0][0] == pair[1][0]
        or abs(sum(t[1] for t in pair) - q["precursor_mz"]) > 1.5
    ]


refs = pl.read_parquet(DATA / "refs.parquet").to_dicts()
docs = defaultdict(list)
bits = np.array([structure(r["normalized_smiles"])[2] for r in refs])
prior = bits.mean(axis=0)
for i, r in enumerate(refs):
    for token in signatures(r):
        docs[token].append(i)
associations = {}
for token, ids in docs.items():
    if len(ids) >= 8:
        lift = (bits[ids].mean(axis=0) - prior) * len(ids) / (len(ids) + 16)
        lift[np.abs(lift) < 0.10] = 0
        if np.any(lift):
            associations[token] = lift
refmass = np.array([r["precursor_mz"] for r in refs])
refpeaks = [peaks(r) for r in refs]


@lru_cache(maxsize=6000)
def evidence(mid):
    # Deterministic spectrum selection without identity labels.
    options = [
        QUERIES[i]
        for i in GROUPS[mid]
        if QUERIES[i]["adduct"] == "[M+H]+"
        and (
            not mid.startswith("bl")
            or "tims" in str(QUERIES[i]["instrument_type"]).lower()
        )
    ]
    if not options:
        return None
    q = max(options, key=lambda r: (len(peaks(r)), -r["row"]))
    feat = signatures(q)
    vectors = []
    for size in (1, 2):
        terms = [associations[t] for t in feat if len(t) == size and t in associations]
        v = np.mean(terms, axis=0) if terms else np.zeros(167)
        vectors.append(v / (np.linalg.norm(v) + 1e-9))
    qp = peaks(q)
    best = None
    for change in (14.01565, 15.994915):
        for i in np.flatnonzero(abs(refmass + change - q["precursor_mz"]) <= 0.015):
            rp = refpeaks[i]
            if not len(rp) or not len(qp):
                continue
            diff = qp[:, None] - rp
            unchanged = np.min(abs(diff), axis=0) < 0.02
            shifted = np.min(abs(diff - change), axis=0) < 0.02
            similarity = (unchanged | shifted).sum() / math.sqrt(len(qp) * len(rp))
            if (unchanged | shifted).sum() >= 3 and (
                best is None or similarity > best[0]
            ):
                best = (float(similarity), i, change, unchanged, shifted)
    return q, vectors, best


@lru_cache(maxsize=2048)
def fragments(i):
    mol = structure(refs[i]["normalized_smiles"])[0]
    result = []
    for bond in mol.GetBonds():
        if bond.IsInRing() or bond.GetBondType() != Chem.BondType.SINGLE:
            continue
        broken = Chem.RWMol(mol)
        broken.RemoveBond(bond.GetBeginAtomIdx(), bond.GetEndAtomIdx())
        mapping = []
        try:
            pieces = Chem.GetMolFrags(broken, asMols=True, fragsMolAtomMapping=mapping)
        except ValueError:
            continue
        for frag, atoms in zip(pieces, mapping):
            mass = Descriptors.ExactMolWt(frag) + 1.007276
            result.append((set(atoms), mass))
    return result


def localize(mol, best):
    if best is None or mol is None:
        return 0.0, 0.0
    sim, i, change, u, s = best
    refmol = structure(refs[i]["normalized_smiles"])[0]
    if (
        mol.GetNumAtoms() != refmol.GetNumAtoms() + 1
        or mol.GetNumBonds() != refmol.GetNumBonds() + 1
    ):
        return 0.0, 0.0
    matches = mol.GetSubstructMatches(refmol, uniquify=False, maxMatches=64)
    sites = set()
    for match in matches:
        (extra,) = set(range(mol.GetNumAtoms())) - set(match)
        atom = mol.GetAtomWithIdx(extra)
        if atom.GetDegree() == 1 and atom.GetSymbol() == ("O" if change > 15 else "C"):
            sites.add(match.index(atom.GetNeighbors()[0].GetIdx()))
    if not sites:
        return 0.0, 0.0
    scores = []
    for site in sites:
        agreements = []
        for atoms, mass in fragments(i):
            for j in np.flatnonzero(abs(refpeaks[i] - mass) < 0.02):
                if u[j] != s[j]:
                    agreements.append(1 if bool(s[j]) == (site in atoms) else -1)
        scores.append(np.mean(agreements) if agreements else 0.0)
    return sim, sim * float(np.mean(scores))


def assess(name):
    data = pl.read_parquet(DATA / (name + ".parquet")).sort("gid", "rank")
    out = []
    for group in data.partition_by("gid"):
        rows = group.to_dicts()
        mid = rows[0]["mid"]
        opts = [QUERIES[i] for i in GROUPS[mid]]
        if name == "BLIND" and not any(
            "tims" in str(q["instrument_type"]).lower() for q in opts
        ):
            continue
        start = time.monotonic()
        truth = structure(opts[0]["normalized_smiles"])[1]
        winner = structure(rows[0]["cand_smiles"])[1]
        base = rows[0]["truthrank"]
        active = [
            j
            for j, r in enumerate(rows)
            if winner and structure(r["cand_smiles"])[1] == winner
        ]
        y = next((j for j, r in enumerate(rows) if r["label"]), None)
        ev = evidence(mid)
        scores = np.zeros((len(rows), 5))
        if ev and len(active) > 1:
            q, (single, pair), best = ev
            for j in active:
                m, _, fp = structure(rows[j]["cand_smiles"])
                scores[j] = [
                    single @ fp,
                    pair[PERM] @ fp,
                    pair @ fp,
                    *localize(m, best),
                ]
        cols = dict(
            single=scores[:, 0],
            shuffle=scores[:, 1],
            A=scores[:, 2],
            analog=scores[:, 3],
            B=scores[:, 3] + scores[:, 4],
        )

        def standardized(v):
            out = np.zeros(len(rows))
            if len(active) > 1 and np.ptp(v[active]) > 1e-8:
                out[active] = (v[active] - np.mean(v[active])) / max(
                    np.std(v[active]), 0.1
                )
            return out

        cols = {k: standardized(v) for k, v in cols.items()}
        cols["AB"] = (cols["A"] + cols["B"]) / 2
        result = {
            "key": rows[0]["key"],
            "cls": rows[0]["cls"],
            "mid": mid,
            "true_rank": base,
            "pool": rows[0]["pool"],
            "same": bool(truth and winner == truth),
            "known_formula": bool(truth and winner),
            "reachable": y in active,
            "a_active": bool(np.ptp(scores[active, 2]) > 1e-8) if active else False,
            "b_active": bool(np.ptp(scores[active, 3] + scores[active, 4]) > 1e-8)
            if active
            else False,
            "distinct": len(active),
            "reference": bool(ev and ev[2]),
            "site": bool(np.ptp(scores[active, 4]) > 1e-8) if active else False,
            "base": min(base or 26, 26),
        }
        for arm, bonus in cols.items():
            # Reorder only slots occupied by the leading formula. All other slots stay fixed.
            order = sorted(active, key=lambda j: j - 2 * bonus[j])
            result[arm] = active[order.index(y)] + 1 if y in active else result["base"]
            if arm in ("A", "B") and y in active and result[arm] != result["base"]:
                rival = (
                    order[active.index(y)] if order[active.index(y)] != y else active[0]
                )
                diff = (
                    structure(rows[y]["cand_smiles"])[2]
                    - structure(rows[rival]["cand_smiles"])[2]
                )
                terms = [
                    (float(associations[t] @ diff), str(t))
                    for t in signatures(ev[0])
                    if len(t) == 2 and t in associations
                ]
                top = sorted(terms, key=lambda x: -abs(x[0]))[:3]
                result[arm + "_example"] = {
                    "rival": rows[rival]["cand_smiles"],
                    "terms": top,
                    "precursor": ev[0]["precursor_mz"],
                    "spectral_mz": list(ev[0]["ms2_mzs"]),
                    "spectral_intensity": list(ev[0]["ms2_normalized_intensities"]),
                    "truth": rows[y]["cand_smiles"],
                    "original": rows[0]["cand_smiles"],
                    "lead": rows[order[0]]["cand_smiles"],
                    "peaks": [round(float(v), 4) for v in peaks(ev[0])],
                    "motifs": [
                        str(t)
                        for t in signatures(ev[0])
                        if len(t) == 2 and t in associations
                    ][:12],
                    "ref": refs[ev[2][1]]["normalized_smiles"] if ev[2] else None,
                }
        result["seconds"] = time.monotonic() - start
        out.append(result)
    return out


def summarize(rows):
    classes = sorted({r["cls"] for r in rows})
    weights = {"instrument": 1.0} if classes == ["instrument"] else W
    ids = sorted({r["key"] for r in rows})
    index = {k: i for i, k in enumerate(ids)}
    rng = np.random.default_rng(30)
    # Every occurrence of an identity in any class receives the same bootstrap weight.
    counts = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=4000)
    result = {
        "ids": len(ids),
        "groups": len(rows),
        "classes": {},
        "arms": {},
        "cases": {},
    }
    reps = {a: np.zeros(len(counts)) for a in ARMS}
    for arm in ARMS:
        result["arms"][arm] = {"mrr": 0.0, "top1": 0.0, "d": 0.0}
    for c in classes:
        sub = [r for r in rows if r["cls"] == c]
        errors = [r for r in sub if r["base"] != 1]
        eligible = [r for r in errors if r["known_formula"]]
        ceiling = sum(
            1 - (1 / r["base"] if r["base"] <= 25 else 0)
            for r in errors
            if r["reachable"]
        ) / len(sub)
        summary = {
            "ids": len({r["key"] for r in sub}),
            "groups": len(sub),
            "absent": sum(r["true_rank"] is None for r in sub),
            "below25": sum((r["true_rank"] or 0) > 25 for r in sub),
            "wrong": len(errors),
            "known": len(eligible),
            "same": sum(r["same"] for r in eligible),
            "reachable": sum(r["reachable"] for r in errors),
            "ceiling": ceiling,
            "reference": sum(r["reference"] for r in sub),
            "site": sum(r["site"] for r in sub),
            "arms": {},
        }
        for arm_tag in ("a_active", "b_active"):
            summary["ceiling_" + arm_tag] = sum(
                (1 - 1 / r["base"]) for r in errors if r["reachable"] and r[arm_tag]
            ) / len(sub)
        for arm in ARMS:

            def getrr(rank):
                return 1 / rank if rank <= 25 else 0.0

            val = np.array([getrr(r[arm]) for r in sub])
            delta = val - np.array([getrr(r["base"]) for r in sub])
            keys = np.array([index[r["key"]] for r in sub])
            ns = np.bincount(keys, minlength=len(ids))
            sums = np.bincount(keys, weights=delta, minlength=len(ids))
            has = ns > 0
            d = float(np.mean(sums[has] / ns[has]))
            reps[arm] += (
                weights[c]
                * (counts[:, has] @ (sums[has] / ns[has]))
                / np.maximum(1, counts[:, has].sum(1))
            )
            mrr = float(
                np.mean(
                    np.bincount(keys, weights=val, minlength=len(ids))[has] / ns[has]
                )
            )
            top = float(
                np.mean(
                    np.bincount(keys, weights=(val == 1), minlength=len(ids))[has]
                    / ns[has]
                )
            )
            summary["arms"][arm] = {
                "mrr": mrr,
                "top1": top,
                "d": d,
                "wins": int((delta > 0).sum()),
                "losses": int((delta < 0).sum()),
            }
            for k, v in [("mrr", mrr), ("top1", top), ("d", d)]:
                result["arms"][arm][k] += weights[c] * v
        result["classes"][c] = summary
    for arm in ARMS:
        result["arms"][arm]["interval"] = np.quantile(reps[arm], [0.05, 0.95]).tolist()
    for a in ["A", "B"]:
        for sign, name in [(1, "win"), (-1, "loss")]:
            case = next(
                (
                    r
                    for r in rows
                    if (r["base"] - r[a]) * sign > 0 and a + "_example" in r
                ),
                None,
            )
            if case:
                result["cases"][a + "_" + name] = {
                    k: case[k] for k in ("key", "cls", "mid", "base", a, a + "_example")
                }
    result["seconds_group"] = sum(r["seconds"] for r in rows) / len(rows)
    return result


if __name__ == "__main__":
    report = {
        "rdkit": rdBase.rdkitVersion,
        "refs": len(refs),
        "singles": sum(len(t) == 1 for t in associations),
        "pairs": sum(len(t) == 2 for t in associations),
        "sets": {},
    }
    chosen = None
    known = set()
    for name in ("FRESHDEV", "R3EVAL", "BLIND"):
        rows = assess(name)
        ids = {r["key"] for r in rows}
        if name == "R3EVAL" and known & ids:
            raise ValueError("FRESHDEV and R3EVAL overlap")
        known.update(ids)
        report["sets"][name] = summary = summarize(rows)
        expected = {"FRESHDEV": 0.32605429995931234, "R3EVAL": 0.4734889572631872}
        if (
            name in expected
            and abs(summary["arms"]["base"]["mrr"] - expected[name]) > 1e-10
        ):
            raise ValueError(
                f'Frozen baseline mismatch on {name}: {summary["arms"]["base"]}'
            )
        if name == "FRESHDEV":
            passing = [a for a in ("A", "B", "AB") if summary["arms"][a]["d"] > 0]
            chosen = passing[0] if passing else None
            report["selected"] = chosen
        if name == "R3EVAL":
            report["confirmed"] = bool(
                chosen and summary["arms"][chosen]["interval"][0] > 0
            )
        (OUT / "v30_results.json").write_text(json.dumps(report, indent=2))
        print(name, summary["groups"], summary["arms"], flush=True)
