"""Verify deterministic Python <-> TypeScript (jev_policy.ts) parity across edge-case fixtures."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
import numpy as np
from rerank_core_jev import pair_on, pair_x, reorder, swap, zs


class TestJEVTypeScriptParity(unittest.TestCase):
    def test_python_matches_typescript_policy_on_120_fixtures(self):
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")
        probe = subprocess.run([node_bin, "--experimental-strip-types", "-e", "const x: number = 1;"], capture_output=True)
        if probe.returncode != 0:
            self.skipTest("node --experimental-strip-types unsupported in this runtime")

        rng = np.random.default_rng(7)
        queries = []

        def add_case(n, kind, miss=0.0, const=False, ties=False, **kw):
            e = np.sort(rng.normal(size=n).round(1 if ties else 9))[::-1]
            feats = {}
            for c in ("a", "b", "c"):
                v = rng.normal(size=n).round(1 if ties else 9)
                v = np.zeros(n) + 3.0 if (const and c == "a") else v
                feats[c] = [None if rng.random() < miss else float(x) for x in v]
            pol = {
                "action": kind,
                "channels": {"a": {"weight": float(rng.choice([0.0, 0.1, 0.5, 2.0])), "sign": 1}, "b": {"weight": 0.3, "sign": -1}},
                "width": int(rng.choice([25, 60, 100])),
            }
            if kind.startswith("compare"):
                pol["pair"] = {"features": ["_e5", "a", "b", "c"], "w": rng.normal(size=5).round(6).tolist()}
            q = {"id": f"q{len(queries)}", "keys": [f"k{i}" for i in range(n)], "e5": e.tolist(), "features": feats, "policy": pol}
            q.update(kw)
            queries.append(q)

        for i in range(110):
            add_case(int(rng.integers(1, 80)), ("scoreWiderList", "compareTopTwo", "compareTwoThree", "keepBaseline")[i % 4],
                     miss=(0.0, 0.3, 1.0)[i % 3], const=(i % 5 == 0), ties=(i % 7 == 0))
        for n in (1, 2, 3):
            for k in ("scoreWiderList", "compareTopTwo", "compareTwoThree"):
                add_case(n, k)
        add_case(5, "scoreWiderList", e5=[1.0, 2.0, 0.0, -1.0, -2.0])
        add_case(3, "scoreWiderList", keys=["x", "x", "y"])

        def py_eval(q):
            e = np.array(q["e5"]); n = len(e); st = np.array([0, n]); p = q["policy"]
            f = {k: np.array([np.nan if x is None else x for x in v], float) for k, v in q["features"].items()}
            o = np.arange(n)
            if len(set(q["keys"])) < n or (np.diff(e) > 0).any():
                return None
            if p["action"] == "scoreWiderList":
                s = zs(e, st) + sum(c["weight"] * c["sign"] * zs(f[k], st) for k, c in p["channels"].items())
                o = reorder(s, st, p["width"])
            elif p["action"].startswith("compare"):
                idx = 1 if p["action"] == "compareTopTwo" else 2
                Z = np.stack([zs(e if c == "_e5" else f[c], st) for c in p["pair"]["features"]], 1)
                o = swap(o, st, idx, pair_on(pair_x(Z, st, idx), np.array(p["pair"]["w"])) & (n > idx))
            return [q["keys"][j] for j in o]

        ts_path = Path(__file__).parent / "jev_policy.ts"
        with tempfile.TemporaryDirectory() as td:
            fx = Path(td) / "fx.json"
            out = Path(td) / "out.json"
            fx.write_text(json.dumps(queries))
            subprocess.run([node_bin, "--experimental-strip-types", "--no-warnings", str(ts_path), str(fx), str(out)], check=True)
            ts_res = json.loads(out.read_text())
        mismatches = [q["id"] for q, t in zip(queries, ts_res) if py_eval(q) != t.get("order")]
        self.assertEqual(mismatches, [])

    def test_recorded_proof_metrics(self):
        p = json.loads((Path(__file__).parent / "mod4_jev_ts_swap_proof.json").read_text())
        self.assertTrue(p["typescript_parity"]["synthetic_1511"]["exact_match"])
        self.assertTrue(p["typescript_parity"]["real_u0_exact_match"])
        self.assertGreater(p["protected_swap_2_3"]["U0_oof"]["ci95"][0], 0.0)
        self.assertGreater(p["protected_swap_2_3"]["Set_V_transfer"]["ci95"][0], 0.0)
        self.assertFalse(p["protected_swap_2_3"]["R3DEV_transfer"]["veto_triggered_0005"])


if __name__ == "__main__":
    unittest.main()
