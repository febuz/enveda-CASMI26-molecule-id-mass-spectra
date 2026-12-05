"""Build the paired FPNet-v7 vs V6 evaluation for node2 (Claude, 27-11; reviewer follow-up to Gemini #724).

The v7 worker's own admission gate compares against FP4+A3 (prod+v5). V6 already passed that gate. So a GO there
does not show that v7 beats V6, which is the FPNet in production (V25c v2, V26a). This script turns the v7 worker
into an evaluation-only script:
  - the preprocessing is unchanged: same exclusions, same fpval rule, same K<=3 identity sets;
  - training is replaced by loading the saved v7 bundle (it first waits until the v7 verdict file exists);
  - it also loads the real V6 bundle (data/v6, develuse/casmi26-v24-fpnet-v6-highres-gpu);
  - it runs the paired isomer-MRR@25 comparison on the same held-out fpval identities.
Pre-registered (AUDIT, 27-11 21:55 UTC):
  primary   = V7_only vs V6REAL_only;
  secondary = V7_V6_ens vs V6REAL_only.
Both models selected epochs on the same fpval identities, so the comparison is equally optimistic on both sides.
It is a screen, not a leaderboard claim. Output goes to runs/fpnet_v7_vs_v6/out; the v7 outputs are not touched.
Usage: python3 build_eval_v7_vs_v6.py   (writes eval_v7_vs_v6_node2.py next to this file)"""
from __future__ import annotations
import ast, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent/'v24_colab_proofs_20261126/worker_node2_a5000_fpnet_v7.py'
s = SRC.read_text()
assert hashlib.sha256(s.encode()).hexdigest()[:8] == hashlib.sha256(SRC.read_bytes()).hexdigest()[:8]


def once(t, old, new, what):
    assert t.count(old) == 1, f'{what}: {t.count(old)} matches'
    return t.replace(old, new, 1)


s = once(s, "WORK = Path('/home/knight2/casmi26/runs/fpnet_v7')", "WORK = Path('/home/knight2/casmi26/runs/fpnet_v7_vs_v6')\nV7DIR = Path('/home/knight2/casmi26/runs/fpnet_v7/out')", 'work')
s = once(s,
         "tf_v6 = PeakTransformer(META.shape[1], **ARCH_TF)\n"
         "tf_v6, tf_sd, tf_best, tf_hist = train_model('v6_tf_fmax53', tf_v6, EPOCHS_TF, BS_TF, lr=4e-4, seed=20261128)\n",
         "_w7 = time.time()\n"
         "while not (V7DIR / 'fpnet_v7_verdict.json').exists():   # wait for the v7 training run to finish and write its bundle\n"
         "    assert time.time() - _w7 < 6 * 3600, 'v7 bundle not found within 6 h'\n"
         "    print('waiting for v7 bundle...', flush=True); time.sleep(120)\n"
         "tf_v6 = PeakTransformer(META.shape[1], **ARCH_TF)\n"
         "tf_v6.load_state_dict(torch.load(V7DIR / 'fpnet_tf.pt', map_location='cpu', weights_only=True)); tf_v6 = tf_v6.to(DEV).eval(); tf_hist = []\n",
         'tf')
s = once(s, "mlp_v6, mlp_sd, mlp_best, mlp_hist = train_model('v6_mlp_w3072', mlp_v6, EPOCHS_MLP, BS_MLP, lr=8e-4, seed=20261129)\n",
         "mlp_v6.load_state_dict(torch.load(V7DIR / 'fpnet_mlp.pt', map_location='cpu', weights_only=True)); mlp_v6 = mlp_v6.to(DEV).eval(); mlp_hist = []\n", 'mlp')
for line in ("torch.save(tf_sd, OUT / 'fpnet_tf.pt')\n", "torch.save(mlp_sd, OUT / 'fpnet_mlp.pt')\n",
             "(OUT / 'fpnet_config.json').write_text(json.dumps(cfg_v6, indent=1))\n",
             "(OUT / 'fpnet_excluded_identities.json').write_text(json.dumps(sorted(enveda_ids)))\n"):
    s = once(s, line, '', 'save')
s = once(s, "v5_tf, _ = load_existing(DIR_V5T, 'tf')\n",
         "v5_tf, _ = load_existing(DIR_V5T, 'tf')\n"
         "V6R = next((DATA / 'v6').rglob('fpnet_config.json')).parent\n"
         "v6r_mlp, cfg_v6r = load_existing(V6R, 'mlp'); v6r_tf, _ = load_existing(V6R, 'tf')\n"
         "_cfg7 = json.loads((V7DIR / 'fpnet_config.json').read_text())\n"
         "assert _cfg7['arch'] == cfg_v6['arch'] and _cfg7['meta_dim'] == cfg_v6['meta_dim'] and _cfg7['adducts'] == cfg_v6['adducts'], 'v7 config differs from rebuilt config'\n"
         "assert sorted(json.loads(next(V6R.rglob('fpnet_excluded_identities.json')).read_text())) == sorted(enveda_ids), 'V6 exclusions differ from v7 exclusions'\n",
         'v6real')
s = once(s, "P_6t = predict_rows(tf_v6, cfg_v6, arr_eval)\n",
         "P_6t = predict_rows(tf_v6, cfg_v6, arr_eval)\nP_Rm = predict_rows(v6r_mlp, cfg_v6r, arr_eval)\nP_Rt = predict_rows(v6r_tf, cfg_v6r, arr_eval)\n", 'pred')
s = once(s, "    'V6_only_A3': 0.5 * (agg_id(P_6m) + agg_id(P_6t)),\n}",
         "    'V7_only': 0.5 * (agg_id(P_6m) + agg_id(P_6t)),\n"
         "    'V6REAL_only': 0.5 * (agg_id(P_Rm) + agg_id(P_Rt)),\n"
         "    'V7_V6_ens': 0.5 * ((agg_id(P_6m) + agg_id(P_Rm)) / 2.0 + (agg_id(P_6t) + agg_id(P_Rt)) / 2.0),\n"
         "    'V7tf_V6mlp': 0.5 * (agg_id(P_Rm) + agg_id(P_6t)),\n}", 'arms')
i0 = s.index("comps = {\n    'FP6_A3_vs_FP4_A3'"); i1 = s.index("(OUT / 'fpnet_v7_verdict.json')")
s = s[:i0] + (
    "comps = {\n"
    "    'PRIMARY_V7_only_vs_V6REAL_only': paired('V7_only', 'V6REAL_only'),\n"
    "    'SECONDARY_V7_V6_ens_vs_V6REAL_only': paired('V7_V6_ens', 'V6REAL_only'),\n"
    "    'diag_V7tf_V6mlp_vs_V6REAL_only': paired('V7tf_V6mlp', 'V6REAL_only'),\n"
    "    'diag_V6REAL_only_vs_FP4_A3': paired('V6REAL_only', 'FP4_A3'),\n"
    "}\n"
    "verdict = {\n"
    "    'experiment': 'FPNet_v7_vs_V6_paired_fpval_isomer (Claude, 27-11; pre-registered AUDIT 21:55 UTC)',\n"
    "    'primary_go': comps['PRIMARY_V7_only_vs_V6REAL_only']['admitted_lo90_gt_0'],\n"
    "    'secondary_go': comps['SECONDARY_V7_V6_ens_vs_V6REAL_only']['admitted_lo90_gt_0'],\n"
    "    'caveat': 'both models selected epochs on the same fpval identities; screen only, no LB claim',\n"
    "    'gpu': GPU_NAME, 'confirm_opened': False, 'n_heldout_identities': len(eval_ids),\n"
    "    'mean_k': round(float(np.mean([len(id_specs[i]) for i in eval_ids])), 2),\n"
    "    'v6_dir': str(V6R), 'v7_dir': str(V7DIR), 'arm_summary': arm_summary, 'paired_comparisons': comps,\n"
    "    'total_seconds': round(time.monotonic() - t0, 1),\n"
    "}\n"
    "(OUT / 'fpnet_v7_vs_v6_verdict.json').write_text(json.dumps(verdict, indent=2))\n"
    "print(json.dumps({'arm_summary': arm_summary, 'paired_comparisons': comps}, indent=2), flush=True)\n"
    "raise SystemExit(0)\n") + s[i1:]
ast.parse(s)
out = HERE/'eval_v7_vs_v6_node2.py'; out.write_text(s)
print(out.name, hashlib.sha256(s.encode()).hexdigest()[:16])
