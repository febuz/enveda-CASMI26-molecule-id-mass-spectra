from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import polars as pl

from build_strata_manifest import build_manifest, file_sha256
from stratified_eval import _read_panel, _read_panels, evaluate


class StratifiedEvalTests(unittest.TestCase):
    def setUp(self):
        self.manifest = pl.DataFrame({
            "mid": ["m1", "m2", "m3", "m4"],
            "key": ["k1", "k2", "k3", "k4"],
            "split": ["BLIND"] * 4,
            "source": ["enveda-180", "enveda-180", "gnps", "enveda-180"],
            "instrument": ["timsTOF", "timsTOF", "other", "timsTOF"],
            "cls": ["1", "1", "2", "1"],
        })
        self.baseline = pl.DataFrame({
            "mid": ["m1", "m1", "m2", "m3", "m3"],
            "key": ["k1", "k1", "k2", "k3", "k3"],
            "cls": ["1", "1", "1", "2", "2"],
            "cand_key": ["a", "b", "c", "d", "e"],
            "score": [0.9, 0.8, 0.9, 0.9, 0.8],
            "label": [0, 1, 0, 1, 0],
        })
        self.candidate = pl.DataFrame({
            "mid": ["m1", "m1", "m2", "m2", "m3", "m3"],
            "key": ["k1", "k1", "k2", "k2", "k3", "k3"],
            "cls": ["1", "1", "1", "1", "2", "2"],
            "cand_key": ["a", "b", "c", "f", "d", "e"],
            "score": [0.8, 0.9, 0.8, 0.9, 0.9, 0.8],
            "label": [0, 1, 0, 1, 1, 0],
        })

    def test_end_to_end_metrics_include_absent_truth_and_absent_panel(self):
        r = evaluate(self.baseline, self.candidate, self.manifest, n_boot=200, seed=5)
        self.assertFalse(r["candidate_sets_equal"])
        self.assertEqual(r["n_queries"], 4)
        self.assertAlmostEqual(r["arms"]["baseline"]["overall"]["mrr25"], 0.375)
        self.assertAlmostEqual(r["arms"]["candidate"]["overall"]["mrr25"], 0.75)
        self.assertAlmostEqual(r["arms"]["baseline"]["overall"]["candidate_coverage"], 0.5)
        self.assertAlmostEqual(r["arms"]["candidate"]["overall"]["candidate_coverage"], 0.75)
        self.assertAlmostEqual(r["paired_delta"]["mrr25"]["delta"], 0.375)
        self.assertAlmostEqual(r["paired_delta"]["candidate_coverage"]["delta"], 0.25)
        enveda_delta = next(x for x in r["paired_delta"]["by_source"] if x["source"] == "enveda-180")
        self.assertEqual(enveda_delta["queries"], 3)
        self.assertAlmostEqual(enveda_delta["delta_mrr25"], 0.5)
        blind_delta = next(x for x in r["paired_delta"]["by_split"] if x["split"] == "BLIND")
        self.assertEqual(blind_delta["queries"], 4)
        self.assertAlmostEqual(blind_delta["delta_mrr25"], 0.375)
        class_1_tims = next(
            x for x in r["paired_delta"]["by_class_instrument"]
            if x["cls"] == "1" and x["instrument"] == "timsTOF"
        )
        self.assertEqual(class_1_tims["queries"], 3)  # includes m4, absent from both arms
        self.assertAlmostEqual(class_1_tims["delta_mrr25"], 0.5)
        self.assertAlmostEqual(class_1_tims["delta_candidate_coverage"], 1.0 / 3.0)
        tims = next(x for x in r["arms"]["candidate"]["by_instrument"] if x["instrument"] == "timsTOF")
        self.assertEqual(tims["queries"], 3)

    def test_equal_pool_flag_and_class_weighted_bootstrap(self):
        weights = {"1": 0.5, "2": 0.5}
        r = evaluate(self.baseline, self.baseline, self.manifest, weights=weights, n_boot=150, seed=9)
        self.assertTrue(r["candidate_sets_equal"])
        self.assertEqual(r["candidate_set_difference_rows"], {"only_baseline": 0, "only_candidate": 0})
        self.assertAlmostEqual(r["paired_delta"]["mrr25"]["delta"], 0.0)

    def test_cli_panel_projection_reads_requested_score_column(self):
        with tempfile.TemporaryDirectory() as td:
            panel_path = Path(td) / "wide_panel.parquet"
            pl.DataFrame({
                "mid": ["m1"], "cand_key": ["c1"], "label": [1],
                "fusion": [0.75], "unused_feature": ["not loaded"],
                "key": ["k1"], "cls": ["1"],
            }).write_parquet(panel_path)
            panel = _read_panel(panel_path, "fusion")
            self.assertEqual(panel.columns, ["mid", "cand_key", "label", "score", "key", "cls"])
            self.assertEqual(panel["score"].to_list(), [0.75])

    def test_sharded_panel_read_projects_and_combines_unique_files(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            left, right = root / "left.parquet", root / "right.parquet"
            for path, mid in ((left, "m1"), (right, "m2")):
                pl.DataFrame({
                    "mid": [mid], "cand_key": [f"{mid}-c"], "label": [1],
                    "fusion": [0.75], "wide_unused_feature": ["not loaded"],
                }).write_parquet(path)
            panel = _read_panels([left, right], "fusion")
            self.assertEqual(panel.height, 2)
            self.assertEqual(panel.columns, ["mid", "cand_key", "label", "score"])
            self.assertEqual(set(panel["mid"].to_list()), {"m1", "m2"})
            with self.assertRaisesRegex(ValueError, "paths must be unique"):
                _read_panels([left, left], "fusion")

    def test_identity_may_not_cross_splits(self):
        bad = self.manifest.with_columns(
            pl.when(pl.col("mid") == "m4").then(pl.lit("TRAIN")).otherwise(pl.col("split")).alias("split"),
            pl.when(pl.col("mid") == "m4").then(pl.lit("k1")).otherwise(pl.col("key")).alias("key"),
        )
        with self.assertRaisesRegex(ValueError, "identity leakage"):
            evaluate(self.baseline, self.candidate, bad, n_boot=100)

    def test_duplicate_candidate_and_multi_truth_are_rejected(self):
        duplicate = pl.concat([self.baseline, self.baseline.head(1)])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            evaluate(duplicate, self.candidate, self.manifest, n_boot=100)
        multi = self.baseline.with_columns(
            pl.when((pl.col("mid") == "m1") & (pl.col("cand_key") == "a")).then(1).otherwise(pl.col("label")).alias("label")
        )
        with self.assertRaisesRegex(ValueError, "multiple positive"):
            evaluate(multi, self.candidate, self.manifest, n_boot=100)

    def test_fractional_labels_are_rejected_before_integer_cast(self):
        malformed = self.baseline.with_columns(
            pl.when((pl.col("mid") == "m1") & (pl.col("cand_key") == "a"))
            .then(0.7).otherwise(pl.col("label")).alias("label")
        )
        with self.assertRaisesRegex(ValueError, "exactly binary 0/1 before casting"):
            evaluate(malformed, self.candidate, self.manifest, n_boot=100)

    def test_manifest_uses_recorded_instrument_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            train = root / "train.parquet"
            groups = root / "groups.parquet"
            cohorts = root / "r3_manifest.parquet"
            pl.DataFrame({
                "ingest_lib": ["enveda-180", "enveda-180", "gnps"],
                "instrument_type": ["timsTOF", "timsTOF", "Orbitrap"],
            }).write_parquet(train)
            pl.DataFrame({"mid": ["q1", "q2"], "key": ["k1", "k2"], "rows": [[0, 1], [2]]}).write_parquet(groups)
            pl.DataFrame({
                "key": ["k1", "k2"], "cohort": ["R3TRAIN", "R3DEV"],
                "query_lib": ["MassBank", "GNPS"],
            }).write_parquet(cohorts)
            out = build_manifest(train, [groups], cohorts, file_sha256(train))
            got = dict(zip(out["mid"].to_list(), out["instrument"].to_list()))
            self.assertEqual(got, {"q1": "timsTOF", "q2": "Orbitrap"})
            self.assertEqual(dict(zip(out["mid"].to_list(), out["split"].to_list())), {"q1": "R3TRAIN", "q2": "R3DEV"})
            self.assertEqual(dict(zip(out["mid"].to_list(), out["source"].to_list())), {"q1": "MassBank", "q2": "GNPS"})

    def test_group_partitions_derive_each_split_from_r3_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            train = root / "train.parquet"
            cohorts = root / "r3_manifest.parquet"
            g_a, g_b = root / "groups_a.parquet", root / "groups_b.parquet"
            pl.DataFrame({
                "ingest_lib": ["lib-a", "lib-b", "lib-c"],
                "instrument_type": ["timsTOF", "Orbitrap", "QTOF"],
            }).write_parquet(train)
            pl.DataFrame({
                "key": ["ka", "kb", "kc"],
                "cohort": ["R3TRAIN", "R3DEV", "R3HOLD"],
                "query_lib": ["MassBank", "GNPS", "MoNA"],
            }).write_parquet(cohorts)
            pl.DataFrame({"mid": ["ma"], "key": ["ka"], "rows": [[0]]}).write_parquet(g_a)
            pl.DataFrame({
                "mid": ["mb", "mc"], "key": ["kb", "kc"], "rows": [[1], [2]],
            }).write_parquet(g_b)

            out = build_manifest(train, [g_a, g_b], cohorts, file_sha256(train))
            got = {row["mid"]: (row["split"], row["source"]) for row in out.iter_rows(named=True)}
            self.assertEqual(got, {
                "ma": ("R3TRAIN", "MassBank"),
                "mb": ("R3DEV", "GNPS"),
                "mc": ("R3HOLD", "MoNA"),
            })

    def test_manifest_rejects_duplicate_or_unmapped_cohort_identity(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            train = root / "train.parquet"
            groups = root / "groups.parquet"
            cohorts = root / "r3_manifest.parquet"
            pl.DataFrame({"ingest_lib": ["gnps"], "instrument_type": ["Orbitrap"]}).write_parquet(train)
            pl.DataFrame({"mid": ["q1"], "key": ["missing"], "rows": [[0]]}).write_parquet(groups)
            pl.DataFrame({
                "key": ["known"], "cohort": ["R3DEV"], "query_lib": ["GNPS"],
            }).write_parquet(cohorts)
            with self.assertRaisesRegex(ValueError, "absent from the R3 cohort manifest"):
                build_manifest(train, [groups], cohorts, file_sha256(train))

            pl.DataFrame({
                "key": ["known", "known"], "cohort": ["R3DEV", "R3HOLD"],
                "query_lib": ["GNPS", "GNPS"],
            }).write_parquet(cohorts)
            pl.DataFrame({"mid": ["q1"], "key": ["known"], "rows": [[0]]}).write_parquet(groups)
            with self.assertRaisesRegex(ValueError, "duplicate identity keys"):
                build_manifest(train, [groups], cohorts, file_sha256(train))

    def test_manifest_rejects_blank_cohort_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            train = root / "train.parquet"
            groups = root / "groups.parquet"
            cohorts = root / "r3_manifest.parquet"
            pl.DataFrame({"ingest_lib": ["gnps"], "instrument_type": ["Orbitrap"]}).write_parquet(train)
            pl.DataFrame({"mid": ["q1"], "key": ["k1"], "rows": [[0]]}).write_parquet(groups)
            pl.DataFrame({"key": ["k1"], "cohort": ["R3DEV"], "query_lib": [""]}).write_parquet(cohorts)
            with self.assertRaisesRegex(ValueError, "unknown cohort/query source metadata"):
                build_manifest(train, [groups], cohorts, file_sha256(train))

    def test_missing_instrument_is_explicit_unknown(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            train = root / "train.parquet"
            groups = root / "groups.parquet"
            cohorts = root / "r3_manifest.parquet"
            pl.DataFrame({"ingest_lib": ["gnps"], "instrument_type": [None]}).write_parquet(train)
            pl.DataFrame({"mid": ["q1"], "key": ["k1"], "rows": [[0]]}).write_parquet(groups)
            pl.DataFrame({"key": ["k1"], "cohort": ["R3DEV"], "query_lib": ["GNPS"]}).write_parquet(cohorts)
            out = build_manifest(train, [groups], cohorts, file_sha256(train))
            self.assertEqual(out["instrument"].to_list(), ["unknown"])

    def test_duplicate_source_rows_are_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            train = root / "train.parquet"
            groups = root / "groups.parquet"
            cohorts = root / "r3_manifest.parquet"
            pl.DataFrame({"ingest_lib": ["enveda-180"], "instrument_type": ["timsTOF"]}).write_parquet(train)
            pl.DataFrame({"mid": ["q1"], "key": ["k1"], "rows": [[0, 0]]}).write_parquet(groups)
            pl.DataFrame({"key": ["k1"], "cohort": ["R3DEV"], "query_lib": ["GNPS"]}).write_parquet(cohorts)
            with self.assertRaisesRegex(ValueError, "duplicate source row"):
                build_manifest(train, [groups], cohorts, file_sha256(train))

    def test_manifest_rejects_wrong_train_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            train = root / "train.parquet"
            groups = root / "groups.parquet"
            cohorts = root / "r3_manifest.parquet"
            pl.DataFrame({"ingest_lib": ["gnps"], "instrument_type": ["Orbitrap"]}).write_parquet(train)
            pl.DataFrame({"mid": ["q1"], "key": ["k1"], "rows": [[0]]}).write_parquet(groups)
            pl.DataFrame({"key": ["k1"], "cohort": ["R3DEV"], "query_lib": ["GNPS"]}).write_parquet(cohorts)
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                build_manifest(train, [groups], cohorts, "0" * 64)


if __name__ == "__main__":
    unittest.main(verbosity=2)
