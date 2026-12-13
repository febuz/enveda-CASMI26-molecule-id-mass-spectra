import json
import unittest
from pathlib import Path
from kalibratie import forecast


class TestMod5ChampionGate(unittest.TestCase):
    def test_calibration_forecast_monotonic_and_floored(self):
        f_base = forecast("V", 0.5371)
        f_arm_b = forecast("V", 0.5481)
        self.assertGreater(f_arm_b["verwacht_LB"], f_base["verwacht_LB"])
        self.assertGreaterEqual(f_base["sd"], 0.020)

    def test_champion_gate_selects_low_variance_positive_arms(self):
        p = json.loads((Path(__file__).parent / "mod5_champion_gate_proof.json").read_text())
        gate = p["set_V_819_champion_gate"]
        self.assertTrue(gate["T"]["champion_gate_pass"])
        self.assertTrue(gate["B"]["champion_gate_pass"])
        self.assertFalse(gate["C"]["champion_gate_pass"])


if __name__ == "__main__":
    unittest.main()
