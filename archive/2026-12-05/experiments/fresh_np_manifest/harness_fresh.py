"""Run the existing v4 panel engine on one frozen fresh-NP DEV shard.

The 200 CONFIRM identities are deliberately inaccessible to this worker.
All four shards use the same frozen identity manifest and the same v4 scoring
engine. This is an exploratory development panel, not an independent test of
the currently fitted fingerprint model.
"""

from __future__ import annotations

import os
import sys

import numpy as np
import polars as pl
import pyarrow.parquet as pq

import harness_v3 as H
from harness import h

PUBLIC = ("riken", "gnps", "massbank", "mona", "msdial", "spectraverse", "masaryk")
SHARD = int(os.environ["CASMI_FRESH_SHARD"])
assert 0 <= SHARD < 4
MANIFEST = os.environ["CASMI_FRESH_MANIFEST"]


def build_groups(a, log=lambda **_: None):
    manifest = pl.read_parquet(MANIFEST)
    assert set(manifest["cohort"].to_list()) == {"DEV", "CONFIRM"}
    selected = (manifest.filter(pl.col("cohort") == "DEV")
                .sort("key").with_row_index("position")
                .filter(pl.col("position") % 4 == SHARD))
    assert selected.height == 250
    assert not set(selected["key"].to_list()) & set(
        manifest.filter(pl.col("cohort") == "CONFIRM")["key"].to_list())
    schema = pq.read_schema(a.train).names
    cols = ["ingest_lib", "normalized_smiles", "inchikey14", "molecular_formula",
            "ionization_mode", "adduct", "precursor_mz"]
    has_ce = "collision_energy_ev" in schema
    if has_ce:
        cols.append("collision_energy_ev")
    meta = pl.read_parquet(a.train, columns=cols).with_row_index("row_id")
    meta = meta.with_columns(pl.col("ionization_mode").cast(pl.String).str.to_lowercase(),
                             pl.col("row_id").cast(pl.Int64))
    if has_ce and isinstance(meta.schema["collision_energy_ev"], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col("collision_energy_ev").list.mean())
    test = pl.read_parquet(a.test, columns=["molecule_id", "adduct"])
    allowed = set(test["adduct"].drop_nulls().unique().to_list())
    per_mol = np.sort(test.group_by("molecule_id").len()["len"].to_numpy())
    qlib = dict(selected.select("key", "query_lib").iter_rows())
    keys = set(qlib)
    qrows = meta.filter(pl.col("inchikey14").is_in(list(keys)) &
                        pl.col("adduct").is_in(list(allowed)))
    by_pair = qrows.partition_by(["inchikey14", "ingest_lib"], as_dict=True)
    libs = dict(meta.filter(pl.col("inchikey14").is_in(list(keys)))
                .group_by("inchikey14").agg(pl.col("ingest_lib").unique())
                .iter_rows())
    groups = []
    for key, library in sorted(qlib.items()):
        g = by_pair.get((key, library))
        if g is None or not g.height:
            raise ValueError(f"Frozen query source absent: {key} {library}")
        rng = np.random.default_rng(h(f"{key}|0|fresh-np-v1") % 2**32)
        n = int(min(g.height, rng.choice(per_mol)))
        ids = sorted(rng.choice(g["row_id"].to_numpy(), n, replace=False).tolist())
        groups.append({"mid": f"NP_{key}_0", "subset": "NP", "split": "DEV",
                       "key": key, "draw": 0, "rows": ids,
                       "smiles": g["normalized_smiles"][0],
                       "formula": g["molecular_formula"][0],
                       "qlib": library,
                       "class1_ok": any(name != library for name in libs[key])})
    groups.sort(key=lambda x: h(x["mid"]))
    log(stage="fresh_dev_shard", shard=SHARD, groups=len(groups),
        confirm_excluded=200,
        query_libs={lib: sum(v == lib for v in qlib.values()) for lib in PUBLIC})
    return {"meta": meta, "groups": groups, "evaluated": keys,
            "has_ce": has_ce, "cols": cols,
            "exclude_pairs": {(key, library) for key, library in qlib.items()}}


if __name__ == "__main__":
    H.PROTOCOL = build_groups
    sys.exit(H.main())
