"""Build the node2 FRESHDEV screen for FPNet-v7 (Claude, 28-11; follows the pre-registered v7 rule, AUDIT 00:15 UTC).
Source: Gemini's Proef S1 Colab worker (experiments/s1_bayesian_scoring_20261127/worker_s1_colab.py), unchanged except:
  - paths: /content -> /mnt/pmem0/casmi26 (node2), the existing train.parquet, no pip install (system Python, owner: no venv);
  - the evaluator gets --v7_dir and computes v7 TF/MLP on the same query spectra (same META/peaks as V6), then:
      V25c_v7_Tanimoto = 0.5*(Tan v7_tf + Tan v7_mlp)          (the V25c production fp_mlp with v7 instead of V6)
      S1d_v7_Blend     = 0.5*V25c_v7_Tanimoto + 0.5*CSI-log-odds on the v7 ensemble (the V26a formula)
    with paired bootstraps against the V6 arms of the same run (same queries, panels, rankers, E5_M1 route).
Usage: python3 build_s1v7_node2.py  (writes worker_s1v7_node2.py next to this file)"""
from __future__ import annotations
import ast, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent/'s1_bayesian_scoring_20261127/worker_s1_colab.py'
w = SRC.read_text(); fl = [l for l in w.splitlines() if l.startswith('FILES = ')][0]
F = ast.literal_eval(fl[len('FILES = '):]); ev = F['s1_bayesian_and_oov_eval.py']
assert hashlib.sha256(ev.encode()).hexdigest()[:12] == '67c7506537e5'


def once(t, old, new):
    assert t.count(old) == 1, (t.count(old), old[:80])
    return t.replace(old, new, 1)


ev = once(ev, '        ap.add_argument("--" + n, type=Path, required=True)\n',
          '        ap.add_argument("--" + n, type=Path, required=True)\n    ap.add_argument("--v7_dir", type=Path, required=True)\n')
ev = once(ev, '    assert len(query_keys & excl_n128) == len(query_keys)\n',
          '    assert len(query_keys & excl_n128) == len(query_keys)\n'
          '    excl_v7 = set(json.loads((a.v7_dir / "fpnet_excluded_identities.json").read_text())); assert len(query_keys & excl_v7) == len(query_keys)\n')
ev = once(ev, '    m_n128 = PeakTransformer(',
          '    v7_cfg = json.loads((a.v7_dir / "fpnet_config.json").read_text())\n'
          '    assert v7_cfg["meta_dim"] == v6_cfg["meta_dim"] and v7_cfg["adducts"] == v6_cfg["adducts"]\n'
          '    m_v7_tf = PeakTransformer(int(v7_cfg["meta_dim"]), **v7_cfg["arch"]["tf"]); m_v7_tf.load_state_dict(torch.load(a.v7_dir / "fpnet_tf.pt", map_location="cpu", weights_only=True))\n'
          '    p_v7_tf = run_m(m_v7_tf, M6, V6, X6, P6)\n'
          '    m_v7_mlp = MLP(int(v7_cfg["meta_dim"]), **v7_cfg["arch"]["mlp"]); m_v7_mlp.load_state_dict(torch.load(a.v7_dir / "fpnet_mlp.pt", map_location="cpu", weights_only=True))\n'
          '    p_v7_mlp = run_m(m_v7_mlp, M6, V6, X6, P6)\n'
          '    m_n128 = PeakTransformer(')
ev = once(ev, '        "v6_mlp": agg(p_v6_mlp, V6, NP6),\n',
          '        "v6_mlp": agg(p_v6_mlp, V6, NP6),\n        "v7_tf": agg(p_v7_tf, V6, NP6),\n        "v7_mlp": agg(p_v7_mlp, V6, NP6),\n')
ev = once(ev, 'for nm in ("v6_tf", "v6_mlp", "n128_lib", "n128_oov")}', 'for nm in ("v6_tf", "v6_mlp", "v7_tf", "v7_mlp", "n128_lib", "n128_oov")}')
i0 = ev.index('    for mid, row_ix in by_mid_rows.items():'); i1 = ev.index('    log(stage="bayesian_and_oov_scored", rows=raw.height)')
loop = ev[i0:i1]; assert loop.count('for nm in ("v6_tf", "v6_mlp", "n128_lib", "n128_oov"):') == 1
v7 = (loop.replace('for nm in ("v6_tf", "v6_mlp", "n128_lib", "n128_oov"):', 'for nm in ("v7_tf", "v7_mlp"):')
      .replace('qfps["v6_tf"]', 'qfps["v7_tf"]').replace('qfps["v6_mlp"]', 'qfps["v7_mlp"]')
      .replace('tan_scores["v6_tf"]', 'tan_scores["v7_tf"]').replace('tan_scores["v6_mlp"]', 'tan_scores["v7_mlp"]')
      .replace('csi_logodds[', 'csi_logodds_v7[').replace('csi_platt_ll[', 'csi_platt_ll_v7[').replace('csi_idf_tan[', 'csi_idf_tan_v7['))
assert 'v6_' not in v7, 'v6 reference left in the v7 pass'
alloc = ('    csi_logodds_v7 = np.zeros(raw.height, dtype=np.float32); csi_platt_ll_v7 = np.zeros(raw.height, dtype=np.float32)\n'
         '    csi_idf_tan_v7 = np.zeros(raw.height, dtype=np.float32)   # Claude 28-11: second pass with FPNet-v7\n')
ev = ev[:i1] + alloc + v7 + ev[i1:]
ev = once(ev, '        "S1d_Blend_Tan_LogOdds": 0.5 * fp_v25c + 0.5 * csi_logodds,\n',
          '        "S1d_Blend_Tan_LogOdds": 0.5 * fp_v25c + 0.5 * csi_logodds,\n'
          '        "V25c_v7_Tanimoto": 0.5 * (tan_scores["v7_tf"] + tan_scores["v7_mlp"]),\n'
          '        "S1d_v7_Blend": 0.25 * (tan_scores["v7_tf"] + tan_scores["v7_mlp"]) + 0.5 * csi_logodds_v7,\n')
ev = once(ev, '    oov_vs_lib = boot(rr_map["V25d_N128_OOV_test_dist"], rr_map["V25d_N128_with_lib"])\n',
          '    oov_vs_lib = boot(rr_map["V25d_N128_OOV_test_dist"], rr_map["V25d_N128_with_lib"])\n'
          '    v7_primary = boot(rr_map["V25c_v7_Tanimoto"], rr_map["V25c_Tanimoto_V6TF_MLP"]); v7_secondary = boot(rr_map["S1d_v7_Blend"], rr_map["S1d_Blend_Tan_LogOdds"])\n'
          '    log(stage="v7_result", primary=v7_primary, secondary=v7_secondary)\n')
ev = once(ev, '        "V25d_OOV_vs_with_lib": oov_vs_lib,\n',
          '        "V25d_OOV_vs_with_lib": oov_vs_lib,\n        "V7_PRIMARY_V25c_v7_vs_V25c_V6": v7_primary,\n        "V7_SECONDARY_S1d_v7_vs_S1d_V6": v7_secondary,\n'
          '        "v7_dir": str(a.v7_dir),\n')
ast.parse(ev); F['s1_bayesian_and_oov_eval.py'] = ev

w = once(w, fl, 'FILES = ' + repr(F))
w = once(w, 'BASE = Path("/content/s1_bayes")', 'BASE = Path("/mnt/pmem0/casmi26/runs/s1v7")')
w = w.replace('"/content/panels_FRESHDEV.tar.gz"', '"/mnt/pmem0/casmi26/data/panels_FRESHDEV.tar.gz"'); assert '/content' not in w
pip = [l for l in w.splitlines() if 'pip", "install"' in l]; assert len(pip) == 1; w = w.replace(pip[0] + '\n', '# node2: system Python, no pip install (owner: no venv)\n')
i0 = w.index('comp_dir = DATA / "comp"'); i1 = w.index('log(stage="train_pq_ready"')
w = w[:i0] + 'TRAIN_PQ = Path("/home/knight2/casmi26/data/train.parquet")   # node2: existing competition train.parquet\n' + w[i1:]
w = once(w, '"--v6_dir", str(V6_DIR), "--n128_dir", str(N128_DIR),', '"--v6_dir", str(V6_DIR), "--n128_dir", str(N128_DIR), "--v7_dir", "/home/knight2/casmi26/runs/fpnet_v7/out",')
w = once(w, 'env={**os.environ, "PYTHONPATH": str(W), "PYTHONUNBUFFERED": "1"}', 'env={**os.environ, "PYTHONPATH": str(W), "PYTHONUNBUFFERED": "1", "CUDA_VISIBLE_DEVICES": "1"}')
w = once(w, '"""Proef S1 Colab T4 worker', '"""node2 FRESHDEV screen FPNet-v7 vs V6 (Claude 28-11, from Gemini\'s Proef S1 Colab T4 worker')
ast.parse(w); out = HERE/'worker_s1v7_node2.py'; out.write_text(w)
print(out.name, hashlib.sha256(w.encode()).hexdigest()[:16], 'eval', hashlib.sha256(ev.encode()).hexdigest()[:12])
