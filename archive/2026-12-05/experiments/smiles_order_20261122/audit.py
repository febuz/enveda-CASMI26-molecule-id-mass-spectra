"""Label-blind audit of SMILES traversal invariance in CASMI features."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import polars as pl
import rdkit
from rdkit import Chem

from numeric_contract import identity, fp
from fragment_contract import hypotheses
from fragment_contract_v2 import hypotheses_v2
from fragment_contract_v3 import repeated_cut_masses

assert rdkit.__version__ == "2026.03.3"


def equal_arrays(left, right) -> bool:
    return len(left) == len(right) and bool(np.allclose(left, right, rtol=0, atol=1e-5))


def equal_tuple(left, right) -> bool:
    return len(left) == len(right) and all(equal_arrays(a, b) if isinstance(a, np.ndarray)
                                           else a == b for a, b in zip(left, right))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--train", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    # No target labels or score are read. Fixed hash of canonical identity
    # chooses structures, so results cannot be cherry-picked from the test.
    frame = (pl.scan_parquet(a.train).select("normalized_smiles")
             .drop_nulls().unique().sort("normalized_smiles").head(5000).collect())
    rows = []
    for s in frame["normalized_smiles"]:
        result = identity(s)
        if result and 20 <= Chem.MolFromSmiles(result[1]).GetNumHeavyAtoms() <= 80:
            rows.append((hashlib.sha256(result[0].encode()).hexdigest(), result[0], result[1]))
    selected = sorted(rows)[:100]
    counts = {name: 0 for name in ("metric_key_changed", "canonical_smiles_changed",
                                   "morgan_fp_changed", "v1_raw_changed", "v2_raw_changed",
                                   "v3_raw_changed", "v1_canonical_changed",
                                   "v2_canonical_changed", "v3_canonical_changed")}
    examples = []
    key_mismatches = []
    n_variants = 0
    for _, key, canonical in selected:
        molecule = Chem.MolFromSmiles(canonical)
        if molecule is None:
            continue
        seed = int.from_bytes(hashlib.sha256(key.encode()).digest()[:4], "big") & 0x7fffffff
        variants = Chem.MolToRandomSmilesVect(molecule, 8, randomSeed=seed,
                                             isomericSmiles=False)
        expected = (hypotheses(canonical), hypotheses_v2(canonical),
                    repeated_cut_masses(canonical))
        for raw in variants:
            n_variants += 1
            ident = identity(raw)
            if ident is None or ident[0] != key:
                counts["metric_key_changed"] += 1
                if len(key_mismatches) < 20:
                    key_mismatches.append({
                        "expected_key": key,
                        "observed_key": ident[0] if ident else None,
                        "canonical_smiles": canonical,
                        "random_smiles": raw,
                        "raw_graph_key": Chem.MolToInchiKey(Chem.MolFromSmiles(raw))[:14],
                        "canonical_graph_key": Chem.MolToInchiKey(molecule)[:14],
                    })
                continue
            if ident[1] != canonical:
                counts["canonical_smiles_changed"] += 1
            if fp(raw) != fp(canonical):
                counts["morgan_fp_changed"] += 1
            raw_features = (hypotheses(raw), hypotheses_v2(raw),
                            repeated_cut_masses(raw))
            canon_features = (hypotheses(ident[1]), hypotheses_v2(ident[1]),
                              repeated_cut_masses(ident[1]))
            for i, name in enumerate(("v1", "v2", "v3")):
                if not equal_tuple(raw_features[i], expected[i]):
                    counts[name + "_raw_changed"] += 1
                    if len(examples) < 8:
                        examples.append({"key": key, "canonical": canonical,
                                         "random_smiles": raw, "feature": name})
                if not equal_tuple(canon_features[i], expected[i]):
                    counts[name + "_canonical_changed"] += 1
    report = {
        "sample_rule": "first 100 identity hashes among first 5000 lexically sorted training SMILES with 20-80 heavy atoms",
        "sampled_structures": len(selected), "randomized_variants": n_variants,
        "rdkit": rdkit.__version__, "counts": counts,
        "affected_key_identities": len({x["expected_key"] for x in key_mismatches}),
        "key_mismatches": key_mismatches, "examples": examples,
        "claim_limit": "label-blind feature invariance, not MRR improvement",
    }
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "smiles_order_audit.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
