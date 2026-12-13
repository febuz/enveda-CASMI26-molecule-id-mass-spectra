import json
import unittest
from pathlib import Path
import numpy as np
from sim_mod1_metrology import dapsone_resolution_anchor_proof, signed_timstof_prior_score


class TestMod1Metrology(unittest.TestCase):
    def test_dapsone_anchor_recovers_within_10ppm(self):
        p = dapsone_resolution_anchor_proof()
        self.assertLess(p["naive_error_ppm"], -200.0)
        self.assertLess(abs(p["instrument_weighted_error_ppm"]), 0.5)
        self.assertTrue(p["admitted_within_10ppm_window"])

    def test_signed_prior_distinguishes_sign(self):
        scores = signed_timstof_prior_score(np.array([-2.0, 2.0]), center_ppm=-2.0)
        self.assertGreater(scores[0], scores[1])

    def test_recorded_simulator_proof_integrity(self):
        data = json.loads((Path(__file__).parent / "mod1_metrology_proof.json").read_text())
        self.assertEqual(data["panels"]["U0"]["n_molecules"], 1162)
        self.assertEqual(data["panels"]["V"]["n_molecules"], 819)
        self.assertFalse(data["panels"]["R3"]["class_breakdown"]["veto_triggered_0005"])


if __name__ == "__main__":
    unittest.main()
