import json
import unittest
from pathlib import Path
import numpy as np
from sim_mod2_pool_expansion import simulate_decoy_dilution


class TestMod2PoolExpansion(unittest.TestCase):
    def test_u0_shard_denominator_reconciliation(self):
        p = json.loads((Path(__file__).parent / "mod2_pool_expansion_proof.json").read_text())
        rec = p["u0_shard_denominator_reconciliation"]
        d34 = rec["U0_dev_shards_00_34_n1162"]
        h10 = rec["U0_holdout_shards_35_44_n333"]
        all45 = rec["U0_all_shards_00_44_n1495"]
        self.assertEqual(d34["n_molecules"] + h10["n_molecules"], all45["n_molecules"])
        self.assertEqual(all45["n_molecules"], 1495)
        self.assertEqual(d34["hits_at_25"] + h10["hits_at_25"], all45["hits_at_25"])
    def test_decoy_dilution_monotonic(self):
        decoys = np.linspace(-2.0, 2.0, 100)
        rr0 = simulate_decoy_dilution(1.5, decoys, 0)
        rr50 = simulate_decoy_dilution(1.5, decoys, 50)
        rr500 = simulate_decoy_dilution(1.5, decoys, 500)
        self.assertGreaterEqual(rr0, rr50)
        self.assertGreaterEqual(rr50, rr500)

    def test_simulator_proof_curves(self):
        p = json.loads((Path(__file__).parent / "mod2_pool_expansion_proof.json").read_text())
        for panel, n_exp in (("U0", 1162), ("R3", 750), ("V", 819)):
            self.assertEqual(p["panels"][panel]["n_molecules"], n_exp)
            rec = p["panels"][panel]["e5_pool_recall_curve"]
            self.assertLessEqual(rec["recall_at_25"], rec["recall_at_60"])
            self.assertLessEqual(rec["recall_at_60"], rec["recall_at_100"])
            dil = p["panels"][panel]["uncalibrated_catalog_decoy_dilution"]
            self.assertLess(dil["plus_250_same_formula_decoys"]["delta_mrr25"], -0.04)


if __name__ == "__main__":
    unittest.main()
