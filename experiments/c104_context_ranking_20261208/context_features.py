"""Build the same group-wise feature matrix in training and prediction."""

from concurrent.futures import ProcessPoolExecutor
import math

import numpy as np
import polars as pl
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors

from fragment_contract_v2 import score_v2
from numeric_contract import adduct, clean_peaks, neutral_mass


ID = ("mid", "cls", "catv", "cond", "cand_key")
RAW = ("mass_error_ppm", "dmargin", "n_hit05", "n_hit07", "emax", "library", "analog",
       "fp_mlp", "v2_int12w", "v2_precision", "v2_parsimony", "rep_weighted_evidence",
       "rep_hit_fraction", "tpsa", "hbd", "hba", "rings", "heavy", "expansion", "coconut", "pubchem")
REGULAR = ("baseline_gap", "baseline_rank", "dmax", *RAW)
CONTEXT = ("valid_acq_count", "positive_count", "negative_count", "sodium_count", "qft_count",
           "qtof_count", "tims_count", "ce_max", "shape_skew", "shape_kurtosis", "sparse_fraction",
           "support_fraction", "measured_expansion_interaction", "measured_match_margin",
           "precursor_mean_abs", "precursor_max_abs", "precursor_std", "precursor_sign_delta",
           "cut_mean", "cut_min", "cut_max", "cut_std", "cut_positive", "cut_negative", "cut_sodium",
           "cut_two_polarities", "loss_mean", "fragment_precision", "acq_coverage_product",
           "measured_vs_fragment", "fragment_density_interaction", "single_support")
QUERY = ("ms2_mzs", "ms2_normalized_intensities", "precursor_mz", "adduct",
         "instrument_type", "collision_energy_ev")


def rr_at_25(rank):
    return 1.0 / rank if rank is not None and 1 <= rank <= 25 else 0.0


def value_or_none(values, fn):
    return float(fn(values)) if len(values) else None


def moment(shape):
    peaks, intensity, _ = shape
    weight = intensity**2
    weight = weight / weight.sum()
    delta = peaks - np.dot(weight, peaks)
    sd = np.sqrt(np.dot(weight, delta**2))
    if sd <= 1e-12:
        return 0.0, 0.0
    z = delta / sd
    return float(np.dot(weight, z**3)), float(np.dot(weight, z**4) - 3)


def usable_acquisitions(spectra):
    usable = []
    for row in spectra:
        ion = adduct(row["adduct"])
        if ion is None or ion[0] != 1 or abs(ion[2]) != 1 or not row["precursor_mz"]:
            continue
        if row["ms2_mzs"] is None or row["ms2_normalized_intensities"] is None:
            continue
        peaks, intensity = clean_peaks(row["ms2_mzs"], row["ms2_normalized_intensities"], row["precursor_mz"])
        if len(peaks) and math.isfinite(row["precursor_mz"]):
            usable.append((row, ion[2], (peaks, intensity, row["precursor_mz"])))
    return usable


def contextual_features(candidate, acquisition_data):
    spectra = [row for row, _, _ in acquisition_data]
    polarities = [sign for _, sign, _ in acquisition_data]
    instruments = [str(row["instrument_type"] or "").casefold() for row in spectra]
    sodium = [row["adduct"] == "[M+Na]+" for row in spectra]
    ce = [c for row in spectra for c in (row["collision_energy_ev"] or []) if c is not None and math.isfinite(c)]
    skews, kurtoses = zip(*(moment(shape) for _, _, shape in acquisition_data)) if spectra else ([], [])
    mol = Chem.MolFromSmiles(candidate["cand_smiles"])
    exact = rdMolDescriptors.CalcExactMolWt(mol) if mol is not None else None
    ppm, v2 = [], []
    if exact:
        for q in spectra:
            ppm.append(1e6 * (neutral_mass(q["precursor_mz"], q["adduct"]) - exact) / exact)
            v2.append(score_v2(candidate["cand_smiles"], [q]))
    cut = [float(v[1]) for v in v2]
    losses = [float(v[6]) for v in v2]
    precision = [float(v[5]) for v in v2]
    positive = value_or_none([x for x, p in zip(cut, polarities) if p > 0], np.mean)
    negative = value_or_none([x for x, p in zip(cut, polarities) if p < 0], np.mean)
    consensus = positive * negative if positive is not None and negative is not None else None
    cut_mean = value_or_none(cut, np.mean)
    support = (min(1.0, candidate["n_hit05"] / len(spectra)) if spectra and candidate["n_hit05"] is not None else None)
    return {
        "valid_acq_count": len(spectra), "positive_count": polarities.count(1), "negative_count": polarities.count(-1),
        "sodium_count": sum(sodium), "qft_count": sum("qft" in x for x in instruments),
        "qtof_count": sum("qtof" in x for x in instruments), "tims_count": sum("tims" in x for x in instruments),
        "ce_max": value_or_none(ce, np.max), "shape_skew": value_or_none(skews, np.mean),
        "shape_kurtosis": value_or_none(kurtoses, np.mean),
        "sparse_fraction": value_or_none([len(shape[0]) <= 10 for _, _, shape in acquisition_data], np.mean),
        "support_fraction": support,
        "measured_expansion_interaction": candidate["dmax"] * bool(candidate["expansion"]),
        "measured_match_margin": candidate["dmax"] * max(0.0, candidate["dmargin"] or 0.0),
        "precursor_mean_abs": value_or_none(np.abs(ppm), np.mean),
        "precursor_max_abs": value_or_none(np.abs(ppm), np.max),
        "precursor_std": value_or_none(ppm, np.std),
        "precursor_sign_delta": float(max(ppm) - min(ppm)) if len(ppm) >= 2 else None,
        "cut_mean": cut_mean, "cut_min": value_or_none(cut, np.min), "cut_max": value_or_none(cut, np.max),
        "cut_std": value_or_none(cut, np.std), "cut_positive": positive, "cut_negative": negative,
        "cut_sodium": value_or_none([x for x, keep in zip(cut, sodium) if keep], np.mean),
        "cut_two_polarities": consensus, "loss_mean": value_or_none(losses, np.mean),
        "fragment_precision": value_or_none(precision, np.mean),
        "acq_coverage_product": float(np.prod(np.sort(cut)[-2:])) if len(cut) >= 2 else None,
        "measured_vs_fragment": candidate["dmax"] - cut_mean if cut_mean is not None else None,
        "fragment_density_interaction": cut_mean * float(candidate["v2_precision"] or 0) if cut_mean is not None else None,
        "single_support": float(support == 1 / len(spectra)) if support is not None and len(spectra) >= 2 else None,
    }


def enrich_group(payload):
    rows, spectra = payload
    prepared = usable_acquisitions(spectra)
    return [
        {"_group": candidate["_group"], "cand_key": candidate["cand_key"], **contextual_features(candidate, prepared)}
        for candidate in rows
    ]


def order_panel(frame, headline="baseline"):
    frame = frame.sort(["_group", headline, "cand_key"], descending=[False, True, False])
    return frame.with_columns(pl.col("cand_key").cum_count().over("_group").alias("baseline_rank"),
                              (pl.col(headline).max().over("_group") - pl.col(headline)).alias("baseline_gap"))


def fit_shortlist(base):
    leading = base.filter(pl.col("baseline_rank") <= 12)
    witnesses = (base.filter(pl.col("dmax") > 0).sort(["_group", "dmax", "cand_key"], descending=[False, True, False])
                 .group_by("_group", maintain_order=True).head(6))
    return pl.concat([leading, witnesses]).unique(["_group", "cand_key"], keep="first")


def prepare(root, train, output, workers):
    r3 = root / "runs/r3"
    saved = root / "runs/c1_residual_20261201/prepared"
    base = pl.scan_parquet(sorted(saved.glob("p??.parquet"))).select(
        "_group", "key", "cohort", *ID, "baseline", "dmax", "label"
    ).collect()
    groups = (pl.scan_parquet(sorted(saved.glob("p??_universe.parquet")))
              .select(pl.col("gid").alias("_group"), "cohort", "key", "cls", "mid").collect())
    if base.select(pl.struct("_group", "cand_key").is_duplicated().any()).item() or groups["_group"].n_unique() != groups.height:
        raise ValueError("Duplicate candidate or ranking group in the frozen source")
    if set(groups["cohort"]) != {"R3TRAIN", "R3DEV"}:
        raise ValueError("Unexpected split in the prepared candidate replay")
    if groups.group_by("key").agg(pl.col("cohort").n_unique().alias("parts")).filter(pl.col("parts") != 1).height:
        raise ValueError("Canonical identities appear across training and evaluation")
    base = order_panel(base)
    references = base.filter("label").select("_group", pl.col("baseline_rank").alias("truth_rank_base"))
    roster = groups.join(references, on="_group", how="left", validate="1:1")
    shortlist = fit_shortlist(base)
    del base
    raw = pl.scan_parquet(sorted(r3.glob("panels/p*/panels/*.parquet"))).filter(pl.col("cond") == "clean")
    raw = raw.select(*ID, "cand_smiles", *RAW)
    hits = (raw.join(shortlist.select(*ID).lazy().unique(), on=list(ID), how="semi").collect()
            .sort(["cand_smiles", *ID]).unique(list(ID), keep="first"))
    shortlist = shortlist.join(hits, on=list(ID), how="left", validate="m:1")
    if shortlist["cand_smiles"].null_count():
        raise ValueError("Selected candidate without an original stored structure")
    group_rows = (pl.scan_parquet(sorted(r3.glob("panels/p*/groups_train*.parquet")))
                  .filter(pl.col("mid").is_in(shortlist["mid"].unique().implode())).select("mid", "rows").collect())
    if group_rows["mid"].n_unique() != group_rows.height or set(shortlist["mid"]) - set(group_rows["mid"]):
        raise ValueError("Ambiguous or incomplete acquisition map")
    rowmap = dict(group_rows.iter_rows())
    wanted = sorted({row for ordinals in rowmap.values() for row in ordinals})
    queries = (pl.scan_parquet(train, row_index_name="source_row").filter(pl.col("source_row").is_in(wanted))
               .select("source_row", *QUERY).collect())
    if queries.height != len(wanted):
        raise ValueError("Some acquisitions are missing from the source snapshot")
    by_row = dict(zip(queries["source_row"], queries.to_dicts(), strict=True))
    tasks = ((group.to_dicts(), [by_row[index] for index in rowmap[group["mid"][0]]])
             for _, group in shortlist.group_by("_group", maintain_order=True))
    contextual_rows = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for part in pool.map(enrich_group, tasks, chunksize=8):
            contextual_rows.extend(part)
    enriched = pl.DataFrame(contextual_rows, infer_schema_length=None)
    matrix = shortlist.join(enriched, on=["_group", "cand_key"], how="left", validate="1:1")
    if matrix["valid_acq_count"].null_count():
        raise ValueError("Feature extraction did not account for every selected candidate")
    matrix = matrix.with_columns(*[pl.col(name).cast(pl.Float32) for name in (*REGULAR, *CONTEXT)])
    matrix.drop("cand_smiles").write_parquet(output / "candidate_features.parquet")
    roster.write_parquet(output / "roster.parquet")
    return matrix, roster
