"""Export pseudonymous inference inputs and a separate evaluation roster."""

import argparse
import json
from pathlib import Path
import shutil

import lightgbm as lgb
import polars as pl

from case_trace import case_view, digest
from context_features import ID, RAW, REGULAR, fit_shortlist, order_panel


def exact_case(root, case_path, model_features):
    r3 = root / "runs/r3"
    view = case_view(root / "runs/c1_residual_20261201/prepared", "class1", 4)
    raw = pl.scan_parquet(sorted(r3.glob("panels/p*/panels/*.parquet"))).filter(
        (pl.col("mid") == view["mid"]) & (pl.col("cls") == "class1")
        & (pl.col("catv") == "all") & (pl.col("cond") == "clean")
    ).select(*ID, "dmax", *RAW).collect()
    scores = pl.read_parquet(case_path)
    if scores.height != 522 or set(scores["cand_key"]) != set(raw["cand_key"]):
        raise ValueError("The exact E5 panel does not match the candidate export")
    full = scores.join(raw, on="cand_key", validate="1:1")
    alias = {key: f"k{i}" for i, key in enumerate(sorted(full["cand_key"]), 1)}
    outputs = {}
    for kind, field in (("e5", "_e5"), ("e0", "e0")):
        ordered = order_panel(full.rename({field: "baseline"}))
        identified = ordered.select("_group", "cand_key", "baseline_rank").with_columns(
            pl.col("_group").replace_strict({view["gid"]: "C1-04"}),
            pl.col("cand_key").replace_strict(alias)
        )
        shortlist = fit_shortlist(ordered).select("_group", "cand_key", *REGULAR).with_columns(
            pl.col("_group").replace_strict({view["gid"]: "C1-04"}),
            pl.col("cand_key").replace_strict(alias),
            *[pl.col(name).cast(pl.Float32) for name in model_features],
        )
        outputs[kind] = (identified, shortlist)
    return view, alias, outputs


def make(root, model_dir, case_path, out):
    out.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((model_dir / "ranking_report.json").read_text())
    arm = metadata["arms"]["panel"]
    source_model = model_dir / "panel.lgb.txt"
    model = lgb.Booster(model_file=str(source_model))
    assert digest(source_model) == arm["model_sha256"] and model.feature_name() == arm["feature_names"]
    view, case_alias, outputs = exact_case(root, case_path, model.feature_name())
    files = []
    for kind, (full, shortlist) in outputs.items():
        name = f"case_{kind}_full.parquet"
        full.write_parquet(out / name)
        files.append(name)
        name = f"case_{kind}_shortlist.parquet"
        shortlist.write_parquet(out / name)
        files.append(name)

    dev = pl.scan_parquet(model_dir / "candidate_features.parquet").filter(pl.col("cohort") == "R3DEV").select(
        "_group", "cand_key", "label", *REGULAR
    ).collect().sort("_group", "cand_key")
    roster = pl.scan_parquet(model_dir / "roster.parquet").filter(pl.col("cohort") == "R3DEV").select(
        "_group", "cls", "truth_rank_base"
    ).collect()
    groups = sorted(roster["_group"])
    group_alias = {gid: f"V{i:03d}" for i, gid in enumerate(groups, 1)}
    group_alias[view["gid"]] = "C1-04"
    all_data = []
    for (gid,), frame in dev.group_by("_group", maintain_order=True):
        if gid == view["gid"]:
            candidates = case_alias
        else:
            candidates = {key: f"c{i:02d}" for i, key in enumerate(frame["cand_key"], 1)}
        all_data.append(frame.with_columns(pl.col("_group").replace_strict(group_alias),
                                           pl.col("cand_key").replace_strict(candidates)))
    data = pl.concat(all_data)
    truth = roster.with_columns(pl.col("_group").replace_strict(group_alias)).join(
        data.filter("label").select("_group", pl.col("cand_key").alias("truth_candidate")),
        on="_group", how="left", validate="1:1")
    data.drop("label").write_parquet(out / "r3dev_shortlist.parquet")
    truth.write_parquet(out / "r3dev_evaluation.parquet")
    shutil.copyfile(source_model, out / "panel.lgb.txt")
    files.extend(["r3dev_shortlist.parquet", "r3dev_evaluation.parquet", "panel.lgb.txt"])
    manifest = {
        "scope": "Fixed R3DEV evaluation. Candidate and query aliases are pseudonymous. C1-04 includes both exact replay orders.",
        "model_sha256": arm["model_sha256"], "threshold": arm["threshold"],
        "expected": arm["r3dev"]["guarded"]["overall"],
        "files": {name: digest(out / name) for name in files},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("Fixture prepared", len(files), "files;", data.height, "ranking candidates.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--e5-panel", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    make(args.root, args.model_dir, args.e5_panel, args.out)


if __name__ == "__main__":
    main()
