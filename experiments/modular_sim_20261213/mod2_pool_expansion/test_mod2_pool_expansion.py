import json
import unittest
from pathlib import Path
import numpy as np
from sim_mod2_pool_expansion import simulate_decoy_dilution


class TestMod2PoolExpansion(unittest.TestCase):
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
