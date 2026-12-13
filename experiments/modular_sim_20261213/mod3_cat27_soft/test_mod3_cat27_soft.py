import json
import unittest
from pathlib import Path
import numpy as np
import categories_f766385f as C
from sim_mod3_cat27_soft import EXPECTED_RULES_SHA256, pool_root_log_posterior, verify_rules_sha256


class TestMod3Cat27(unittest.TestCase):
    def test_frozen_rules_hash_and_count(self):
        self.assertEqual(verify_rules_sha256(), EXPECTED_RULES_SHA256)
        self.assertEqual(len(C.CATEGORIES), 27)

    def test_pool_posterior_favors_dominant_root(self):
        lp = pool_root_log_posterior(np.array([2.5, 1.8, -1.0]), np.array([4, 4, 12]))
        self.assertEqual(int(np.argmax(lp)), 4)

    def test_simulator_proof_integrity(self):
        p = json.loads((Path(__file__).parent / "mod3_cat27_soft_proof.json").read_text())
        self.assertEqual(p["rules_sha256"], EXPECTED_RULES_SHA256)
        self.assertTrue(p["classifier_holdout"]["disjoint_from_U_V_R3DEV"])
        self.assertGreater(p["U0_root_top1_accuracy"]["e5_leader"], 0.90)
        self.assertFalse(p["R3DEV_transfer_fixed_soft_005"]["veto_triggered_0005"])


if __name__ == "__main__":
    unittest.main()
