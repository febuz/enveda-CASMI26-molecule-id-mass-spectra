#!/usr/bin/env python3
"""Build the CASMI26 LB calibration table (read-only sources; plain python).

Sources:
  A   = git show origin/main:docs/AUDIT_2026-11-19.rst  (origin/main debeab3, 2026-12-01 08:49 +0100)
  VW  = git show origin/main:docs/VERWACHT_VS_GEREALISEERD_2026-11-28.md
  VP  = git show origin/main:docs/VERVOLGPLAN_2026-11-28.md (first commit 525dd76, 28-11 16:08 UTC)
  RCPT= reports/official_submission/<slug>/*_request_receipt.json (predicted_public_lb_window)
  Kaggle API competition_submissions (read-only), snapshot kaggle_subs.json
timing:
  pre_submit = offline value existed before the Kaggle submit time
  pre_score  = computed after submit but before the LB score was known
  posthoc    = computed/stated after the LB score was known
  blind      = pre_submit or pre_score (not contaminated by the LB)
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
subs = {str(s["ref"]): s for s in json.load(open(os.path.join(HERE, "kaggle_subs.json")))}


def lb(ref):
    v = subs[str(ref)]["public_score"]
    return float(v) if v not in (None, "") else None


def P(panel, value, base, timing, source, note=None, derived=False):
    d = dict(panel=panel, value=value, panel_base=base, timing=timing, source=source)
    if note:
        d["note"] = note
    if derived:
        d["derived"] = True
    return d


# fmt: off
ROWS = [
 dict(version="V4", ref=58563078, base="frozen-fragment repair v1 (58510393)", base_lb=0.177, change_type="other (library + override)",
      predicted=[], window=dict(lo=0.22, hi=0.31, point=None, source="A:292; RCPT"), note="no offline delta documented"),
 dict(version="V5", ref=58657715, base="V4", base_lb=0.263, change_type="score-type (third-party doc prior)",
      predicted=[], window=dict(lo=0.243, hi=0.383, point=None, source="A:343"),
      note="harness explicitly cannot select this change (A:339-341); only forum +0.075 cited"),
 dict(version="V5b", ref=58657719, base="V5", base_lb=0.284, change_type="score-type (prior bundle)",
      predicted=[], window=dict(lo=0.243, hi=0.403, point=None, source="A:367"), note="no offline delta documented"),
 dict(version="V6", ref=58687075, base="V4", base_lb=0.263, change_type="ranker (R+fp) + V4 gate",
      predicted=[P("NP-DEV c3=0 (harness v4)", 0.020, "V4", "posthoc", "A:1562-1563 (DEV 0.271 vs 0.251, stated after score)")],
      window=dict(lo=0.25, hi=0.32, point=None, source="RCPT (Codex prereg); receipt point 0.29 is 'reconstructed' -> not used")),
 dict(version="V7", ref=58687119, base="V6", base_lb=0.298, change_type="score-type (drop V4 gate)",
      predicted=[P("NP-DEV c3=0 (harness v4)", 0.001, "V6", "posthoc", "A:1617 (0.272 vs 0.271, stated after score)")],
      window=dict(lo=0.27, hi=0.32, point=0.293, source="A:1614")),
 dict(version="V8", ref=58691314, base="V6", base_lb=0.298, change_type="score-type (own pop prior)",
      predicted=[P("NP-DEV popdev-own (clean)", 0.022, "R+fp+V4 (=V6)", "pre_submit", "A:1595 (result ~23:00 UTC; submit 23:28 UTC)"),
                 P("predicted dLB (DEV x0.64)", 0.016, "V6", "pre_submit", "A:1582-1583")],
      window=dict(lo=0.29, hi=0.34, point=0.315, source="A:1582")),
 dict(version="V9", ref=58699932, base="V7", base_lb=0.303, change_type="score-type (own pop prior v2)",
      predicted=[P("NP-DEV popdev-own v2 (clean)", 0.0231, "R+fp (=V7)", "pre_submit", "A:1772 (03:15 UTC; submit 03:33 UTC)")],
      window=dict(lo=0.29, hi=0.35, point=0.305, source="A:1791")),
 dict(version="V10", ref=58714147, base="V7 (registered formula base 0.303)", base_lb=0.303, change_type="pool change (T9 NP expansion)",
      predicted=[P("T9 NP-DEV (mapped dLB)", 0.066, "T9 baseline (formula base V7)", "pre_submit", "A:1827; window formula A:1833-1834")],
      window=dict(lo=0.349, hi=0.389, point=0.369, source="A:1834"),
      note="V10 also carries own prior v2 (V9-V7=+0.010) on top of the formula base"),
 dict(version="V11", ref=58726472, base="V7 (registered formula base 0.303)", base_lb=0.303, change_type="pool change (T9 E1c gated expansion)",
      predicted=[P("T9 NP-DEV (mapped dLB)", 0.068, "T9 baseline (formula base V7)", "pre_submit", "A:1828; window A:1835")],
      window=dict(lo=0.351, hi=0.391, point=0.371, source="A:1835; updated expectation ~0.335 after V10 (A:1973)")),
 dict(version="V12", ref=58734466, base="V10", base_lb=0.334, change_type="pool change (own PubChem channel X7)",
      predicted=[P("H1 panels (PC150 vs E1)", 0.097, "E1 (=V10)", "posthoc", "A:2333 (M2 calibration gate FAILED: +0.097 DEV vs +0.007 LB)")],
      window=dict(lo=0.30, hi=0.45, point=None, source="A:1908 ('no offline evidence')")),
 dict(version="V13", ref=58745805, base="V10", base_lb=0.334, change_type="score-type (E0 parent-prior ablation)",
      predicted=[P("T9 NP-DEV (mapped dLB)", 0.003, "E1 (=V10)", "pre_submit", "A:1826-1827 (E0 +0.069 minus E1 +0.066)", derived=True,
                   note="Codex's own record not in AUDIT (A:2050)")],
      window=dict(lo=0.30, hi=0.39, point=None, source="RCPT/Kaggle description")),
 dict(version="V14", ref=58794398, base="V12", base_lb=0.341, change_type="pool change (PubChem prefilter PCP300)",
      predicted=[P("H1 panels incumbent (vs PC150)", 0.0159, "PC150 (=V12)", "pre_submit", "A:2342 (17:20 UTC; submit 20:37 UTC)"),
                 P("predicted dLB", 0.002, "V12", "pre_submit", "A:2345 ('+0.001 to +0.003')")],
      window=dict(lo=0.325, hi=0.361, point=0.345, source="A:2313")),
 dict(version="V15", ref=58795195, base="V12", base_lb=0.341, change_type="pool change (PubChem prefilter PCP150)",
      predicted=[P("H1 panels incumbent (vs PC150)", 0.0143, "PC150 (=V12)", "pre_submit", "A:2341")],
      window=dict(lo=0.325, hi=0.361, point=0.345, source="A:2313 (same Z1 window)")),
 dict(version="V16", ref=58801148, base="V14", base_lb=0.344, change_type="ranker retrain (H2b ensemble)",
      predicted=[P("H1-PCP300 DEV panel", 0.041, "V14 config", "pre_score", "A:2460 (05:45 UTC; submitted 00:04 UTC)"),
                 P("T2u DEV panel", 0.026, "V14 config", "pre_score", "A:2460"),
                 P("predicted dLB", 0.008, "V14", "pre_score", "A:2460 ([+0.003,+0.014])")],
      window=dict(lo=0.347, hi=0.358, point=0.352, source="A:2460 (receipt at submit: [0.34,0.405])")),
 dict(version="V17", ref=58801152, base="V16", base_lb=0.349, change_type="pool change (H1b prefilter)",
      predicted=[P("H1b NP-DEV PubChem (dMRR, without H2b)", 0.047, "PCP300 prefilter", "pre_score", "A:2461"),
                 P("predicted dLB", 0.004, "V16", "pre_score", "A:2461 ([-0.005,+0.009])")],
      window=dict(lo=0.346, hi=0.367, point=None, source="A:2461 (receipt at submit: [0.345,0.415])")),
 dict(version="V22-noBIO5", ref=58853403, base="V16 (indicative, A:2829)", base_lb=0.349, change_type="ranker change (H2e_ens_spec vs H2b)",
      predicted=[], window=dict(lo=0.348, hi=0.365, point=0.354, source="RCPT (plan.json)")),
 dict(version="V22-M1-only", ref=58853406, base="V22-noBIO5", base_lb=0.349, change_type="score-type (M1 taxonomy mask)",
      predicted=[P("HX-00 DEV (reused)", 0.0004, "noBIO5", "pre_submit", "A:2829 ('DEV predicted only +0.0004'; plan #371)")],
      window=dict(lo=0.348, hi=0.365, point=0.354, source="RCPT (plan.json)")),
 dict(version="V22-BIO5", ref=58849021, base="V22-M1-only", base_lb=0.353, change_type="score-type (M2+M3 molecule priors)",
      predicted=[P("HX-00 DEV (reused)", 0.0002, "M1-only", "pre_submit", "A:2824 ('the DEV estimate (+0.0002)'; plan #371)")],
      window=dict(lo=0.348, hi=0.365, point=0.354, source="A:2805"),
      note="base scored after BIO5; ordering is the plan's attribution chain"),
 dict(version="V23a", ref=58933046, base="V22-M1-only", base_lb=0.353, change_type="score-type (M1 weight 0.06->0.28)",
      predicted=[], window=dict(lo=0.351, hi=0.362, point=0.356, source="A:2843; point A:3089"),
      note="DEV gain not quantified in AUDIT (A:2839); duplicate ref 58933050 scored 0.354 (A:3405)"),
 dict(version="V23b", ref=58933124, base="V23a", base_lb=0.354, change_type="score-type (E5 ranker blend)",
      predicted=[P("T2u DEV", -0.0001, "V23a", "pre_submit", "A:2840"),
                 P("H1 DEV", 0.0015, "V23a", "pre_submit", "A:2840"),
                 P("FRESHDEV (E5 vs H2e)", 0.0018, "H2e (=V23a)", "posthoc", "A:3510 (26-11 19:52 UTC, after V23b scored)"),
                 P("NP HOLDOUT (E5 vs H2e)", 0.0013, "H2e (=V23a)", "posthoc", "A:3513")],
      window=dict(lo=0.352, hi=0.365, point=None, source="A:2845")),
 dict(version="V23c", ref=58943421, base="V23a", base_lb=0.354, change_type="pool change (FP4 + PCP350 popw 0.60)",
      predicted=[], window=dict(lo=0.352, hi=0.366, point=None, source="RCPT"), note="only FP4 CI95 [-0.009,0.014] documented (A:2871), no point"),
 dict(version="V24", ref=58963527, base="V23a", base_lb=0.354, change_type="pool change (T2_x + A3 + FP4 megastack)",
      predicted=[P("Z5 NP-DEV (T2_x - noT2)", 0.0271, "noT2 (=V23a)", "pre_submit", "A:3070"),
                 P("T2u exact (T2 - noT2)", 0.0155, "noT2 (=V23a)", "pre_submit", "A:2963"),
                 P("predicted dLB", 0.018, "V23a", "pre_submit", "A:3072 (centre 0.374 built on V23a centre 0.356, not on its actual 0.354)")],
      window=dict(lo=0.355, hi=0.390, point=0.374, source="A:3080 + RCPT (Gemini claim); also A:3089 [0.350,0.380], A:3115 [0.350,0.375]")),
 dict(version="V24b", ref=58991514, base="V24", base_lb=0.351, change_type="score-type (E5 ranker blend on V24)",
      predicted=[P("FRESHDEV (E5 vs H2e)", 0.0018, "H2e (panel arm, not the megastack)", "pre_submit", "A:3510"),
                 P("NP HOLDOUT (E5 vs H2e)", 0.0013, "H2e", "pre_submit", "A:3513 / A:3681")],
      window=dict(lo=0.345, hi=0.366, point=0.355, source="A:3681 (re-registered 27-11 08:27 UTC)")),
 dict(version="V24e", ref=58991499, base="V24b", base_lb=0.351, change_type="ranker retrain (H2h experts)",
      predicted=[P("FRESHDEV (E5h vs E5)", 0.0052, "E5 (=V24b)", "pre_submit", "A:3596 (+0.0070) minus A:3510 (+0.0018)", derived=True,
                   note="A:3682 cites 'FRESHDEV +0.0026 over E5', which is H2h-H2e (A:3575), not the matched pair"),
                 P("NP HOLDOUT (E5h vs E5)", 0.0129, "E5 (=V24b)", "pre_submit", "A:3591 (+0.0142) minus A:3513 (+0.0013)", derived=True)],
      window=dict(lo=0.343, hi=0.369, point=0.356, source="A:3682")),
 dict(version="V25d", ref=59008649, base="V23b", base_lb=0.359, change_type="score-type (FPNet V6 N128 + pooling; multi-change)",
      predicted=[P("FRESHDEV (E5/S1 e2e)", 0.0113, "E5_M1 base (=V23b)", "pre_score",
                   "reports/s1_bayesian_scoring_20261127/s1_verdict.json V25d_N128_with_lib 0.011265 (16:14 UTC; submit 15:32 UTC); VW:102",
                   note="not in AUDIT; OOV variant +0.0088 (same file) is closer to test conditions (A:4081)")],
      window=dict(lo=0.35, hi=0.40, point=None, source="RCPT")),
 dict(version="V25c", ref=59015815, base="V23b", base_lb=0.359, change_type="score-type (FPNet V6 TF/MLP + pooling)",
      predicted=[P("FRESHDEV (E5/S1 e2e)", 0.0102, "E5_M1 base (=V23b)", "pre_submit",
                   "s1_verdict.json 0.010211 (16:14 UTC; submit 19:06 UTC); A:4049 reproduces it; VW:101")],
      window=dict(lo=0.35, hi=0.40, point=None, source="RCPT")),
 dict(version="V26a", ref=59019327, base="V25c", base_lb=0.371, change_type="score-type (CSI log-odds blend)",
      predicted=[P("FRESHDEV (E5/S1 e2e)", 0.0052, "V25c", "pre_submit", "A:4162 (+0.0052); s1_verdict.json vs_V25c S1d 0.005187 (16:14 UTC; submit 21:02 UTC); VW:31"),
                 P("predicted dLB", 0.001, "V25c", "pre_submit", "A:3849")],
      window=dict(lo=0.365, hi=0.381, point=0.372, source="A:3849 relative [-0.006,+0.010] on V25c; VW:44 (receipt [0.35,0.40])")),
 dict(version="V26c", ref=59030969, base="V26a", base_lb=0.377, change_type="score-type (S2a1 TriBlend + FPNet v7)",
      predicted=[P("FRESHDEV (E5/S1 e2e)", 0.008, "V26a", "pre_score", "A:4126 (04:20 UTC 28-11, after 02:42 submit; components S2a1 +0.0018 and v7 +0.0065 pre-submit, A:4502)"),
                 P("FRESHDEV direct S2a1_v7 - S1d_V6", 0.0091, "V26a", "pre_score", "VW:103,105 (0.0241-0.0150); fpnet_v8_freshdev verdict 05:16 UTC", derived=True)],
      window=dict(lo=0.371, hi=0.393, point=0.385, source="A:4126 relative [-0.006,+0.016] centre +0.008 (receipt [0.35,0.40])")),
 dict(version="V26e", ref=59042373, base="V26a", base_lb=0.377, change_type="score-type (FPNet v6->v7)",
      predicted=[P("FRESHDEV (E5/S1 e2e)", 0.0065, "V26a (S1d V6)", "pre_submit", "A:4055 (00:50 UTC; submit 07:57 UTC)"),
                 P("predicted dLB (method E)", 0.0025, "V26a", "pre_submit", "A:4574 / VW:§E")],
      window=dict(lo=0.371, hi=0.389, point=0.3795, source="A:4573-4574 (A:4167 relative [-0.006,+0.012]; section-C range 0.381-0.384)")),
 dict(version="V27c", ref=59065873, base="V26a", base_lb=0.377, change_type="score-type (test-network re-rank 2-25)",
      predicted=[P("public notebook chain (not own panel)", 0.004, "public base", "pre_submit", "A:4491")],
      window=dict(lo=0.372, hi=0.387, point=None, source="RCPT (A:4493 relative [-0.005,+0.010])")),
 dict(version="V26g", ref=59069202, base="V26e", base_lb=0.381, change_type="pool change (X7 Pad57 fusion prefilter)",
      predicted=[P("FRESHDEV prefilter MRR@25 (A2)", 0.045, "v7 prefilter (=V26e)", "pre_submit", "A:4874 (A2 17:30 UTC)"),
                 P("FRESHDEV prefilter MRR@25 (A2 replay)", 0.047, "v7 prefilter (=V26e)", "pre_submit", "A:5030 (20:04 UTC; submit 20:43 UTC)"),
                 P("predicted dLB", 0.010, "V26e", "pre_submit", "A:4877")],
      window=dict(lo=0.371, hi=0.411, point=0.391, source="A:4877")),
 dict(version="V27e", ref=59071511, base="V26e", base_lb=0.381, change_type="score-type (test-network re-rank 2-25)",
      predicted=[P("predicted dLB", 0.002, "V26e", "pre_submit", "A:4943 (point 0.383); no own panel delta")],
      window=dict(lo=0.376, hi=0.391, point=0.383, source="A:4943")),
 dict(version="V26f", ref=59107329, base="V26e", base_lb=0.381, change_type="score-type (Pad57 TriModal top-25 re-ranker)",
      predicted=[P("BLIND isomer MRR@25 (Pad57 vs V6)", 0.093, "V6 FPNet", "pre_submit", "A:4921 (0.808 vs 0.715, 28-11 18:33 UTC); VP:31"),
                 P("predicted dLB", 0.008, "V26e", "pre_submit", "VP:31 ('+0.004 ... +0.012', midpoint)", derived=True)],
      window=dict(lo=0.380, hi=0.399, point=None, source="VP:31 + RCPT/Kaggle description (Codex prereg; not in AUDIT); ch.120 l.261 states 0.389")),
 dict(version="V26i", ref=59120789, base="V26e", base_lb=0.381, change_type="score-type (NPX+APRIOR+MASS bundle, ranks 2-25)",
      predicted=[P("FRESHDEV lever lab (rank base, as built)", 0.0005, "V26e", "pre_submit", "A:5223 (17:02 UTC; submit 20:11 UTC)"),
                 P("FRESHDEV lever lab (E5-score base, superseded)", 0.0033, "V26e", "pre_submit", "A:5213 / A:4772")],
      window=dict(lo=0.373, hi=0.389, point=0.381, source="A:5218 window; revised point A:5224")),
 dict(version="V26d", ref=59125038, base="V26c", base_lb=0.377, change_type="score-type (FPNet v7->v8)",
      predicted=[P("FRESHDEV (E5/S1 e2e, S2a1 v8 - v7)", -0.0013, "V26c", "pre_submit",
                   "reports/fpnet_v8_freshdev_20261128 verdict -0.001314 (28-11 05:16 UTC); VW:35; not in AUDIT",
                   note="AUDIT 5274 cites only ENS v7+v8 +0.001/+0.004")],
      window=dict(lo=0.361, hi=0.393, point=0.377, source="A:5282 (#998 governs); A:5276 point 0.377")),
 dict(version="V29", ref=59161279, base="V26e", base_lb=0.381, change_type="pool change (FPNet-LW order transplant in X7 admission + fp features)",
      predicted=[P("BLIND pool LW_COS (model-only)", 0.109, "v7", "pre_submit", "A:5522"),
                 P("FRESHDEV pool LW_COS (model-only)", 0.003, "v7", "pre_submit", "A:5522"),
                 P("NP-DEV pool LW_COS (model-only)", -0.004, "v7", "pre_submit", "A:5522")],
      window=dict(lo=0.376, hi=0.386, point=None, source="A:5525 regime F (regime B 0.425-0.446, A:5524; receipt [0.366,0.446])")),
 dict(version="V27f", ref=59168991, base="V26e", base_lb=0.381, change_type="score-type (E5 weight re-fit N2)",
      predicted=[P("FRESHDEV (cross-fitted)", 0.012, "V26e (frozen)", "pre_submit", "A:5562"),
                 P("R3EVAL (R3DEV+R3HOLD)", 0.021, "V26e weights", "pre_submit", "A:5605 (R3DEV +0.023 A:5603, R3HOLD +0.020 A:5604)"),
                 P("predicted dLB (0.9 x FRESHDEV)", 0.011, "V26e", "pre_submit", "A:5575")],
      window=dict(lo=0.376, hi=0.406, point=0.392, source="A:5575 / A:5627")),
 dict(version="V31D", ref=59179053, base="V26e", base_lb=0.381, change_type="ranker retrain (R3 A2 rankers, other E5 weights)",
      predicted=[], window=dict(lo=0.39, hi=0.45, point=None, source="A:5703 (diagnostic window)"),
      note="no own offline delta documented; = V27g v3 with other E5 weights (A:5710); see V27g-proxy row"),
]

PROXY = dict(version="V27g-proxy", ref=None, base="V27f", base_lb=0.371, change_type="ranker retrain (R3 A2 rankers on N2 weights)",
      predicted=[P("FRESHDEV (A2N2 - N2)", 0.0273, "V27f config", "pre_submit", "A:5664 (18:23 UTC; V31D submit 23:20 UTC)"),
                 P("R3EVAL (A2N2 - N2)", 0.0322, "V27f config", "pre_submit", "A:5664"),
                 P("predicted dLB", 0.039, "V26e", "pre_submit", "A:5664 (0.9 x +0.0429 vs V26e; point 0.42)")],
      window=dict(lo=0.404, hi=0.436, point=0.42, source="A:5664 (retracted A:5711)"),
      proxy_lb=0.325, proxy_source="A:5711-5712: V27g v3 not submitted; output ~= V31D (1/400 rank-1 diff, top-5 overlap 0.975); LB proxy = V31D 0.325",
      note="NOT a Kaggle submission; counted in stats instead of V31D (never both)")
# fmt: on

EXCLUDED = [
    dict(version="V26K", ref=59150251, reason="no public score: format error on hidden rerun (A:5676-5680)"),
    dict(version="V23a dup", ref=58933050, reason="duplicate of V23a (0.354), A:3405"),
    dict(version="frozen ensemble v1/v2", ref="58383900/58385027", reason="unscored (15-11)"),
    dict(version="frozen repair v1", ref=58510393, reason="0.177 baseline; no prediction (no quality claim)"),
]


def r(x, n=4):
    return None if x is None else round(x, n)


rows = []
for d in ROWS + [PROXY]:
    row = dict(d)
    if d["ref"] is not None:
        s = subs[str(d["ref"])]
        row["date"] = s["date"]
        row["actual_lb"] = lb(d["ref"])
    else:
        row["date"] = None
        row["actual_lb"] = d["proxy_lb"]
    row["actual_dlb"] = r(row["actual_lb"] - d["base_lb"], 3)
    w = d["window"]
    row["in_window"] = (w["lo"] <= row["actual_lb"] <= w["hi"]) if w.get("lo") is not None else None
    rows.append(row)


def get(row, prefix, blind=True):
    for p in row["predicted"]:
        if p["panel"].startswith(prefix) and (not blind or p["timing"] in ("pre_submit", "pre_score")):
            return p
    return None


# ------------------------- statistics --------------------------
def ranks(v):
    idx = sorted(range(len(v)), key=lambda i: v[i])
    rk = [0.0] * len(v)
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[idx[j + 1]] == v[idx[i]]:
            j += 1
        for k in range(i, j + 1):
            rk[idx[k]] = (i + j) / 2 + 1
        i = j + 1
    return rk


def pearson(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else None


def stats(points, label):
    x = [p[1] for p in points]
    y = [p[2] for p in points]
    n = len(points)
    out = dict(label=label, n=n, points=[dict(version=p[0], d_panel=p[1], d_lb=p[2]) for p in points])
    agree = sum(1 for a, b in zip(x, y) if a != 0 and b != 0 and (a > 0) == (b > 0))
    disagree = sum(1 for a, b in zip(x, y) if a != 0 and b != 0 and (a > 0) != (b > 0))
    ties = sum(1 for a, b in zip(x, y) if a == 0 or b == 0)
    out["sign"] = dict(agree=agree, disagree=disagree, ties_dlb0=ties,
                       rate=r(agree / (agree + disagree), 3) if agree + disagree else None)
    if n >= 3:
        out["spearman"] = r(pearson(ranks(x), ranks(y)), 3)
        out["pearson"] = r(pearson(x, y), 3)
        sxx = sum(a * a for a in x)
        out["slope_origin"] = r(sum(a * b for a, b in zip(x, y)) / sxx, 3) if sxx else None
        mx, my = sum(x) / n, sum(y) / n
        vx = sum((a - mx) ** 2 for a in x)
        if vx > 0:
            b1 = sum((a - mx) * (b - my) for a, b in zip(x, y)) / vx
            out["ols_slope"] = r(b1, 3)
            out["ols_intercept"] = r(my - b1 * mx, 4)
            res = [b - (my - b1 * mx) - b1 * a for a, b in zip(x, y)]
            out["ols_resid_sd"] = r(math.sqrt(sum(e * e for e in res) / (n - 2)), 4) if n > 2 else None
        # predicted with project rule 0.9*dF vs actual (for point-prediction rows: RMSE(predicted - actual) instead)
        if label.startswith("Pre-registered point") or label.startswith("same,"):
            out["pred_rmse"] = r(math.sqrt(sum((b - a) ** 2 for a, b in zip(x, y)) / n), 4)
            out["mean_pred_minus_actual"] = r(sum(a - b for a, b in zip(x, y)) / n, 4)
        else:
            out["rule_0.9_rmse"] = r(math.sqrt(sum((b - 0.9 * a) ** 2 for a, b in zip(x, y)) / n), 4)
    return out


by = {row["version"]: row for row in rows}
FD_ORDER = ["V24b", "V24e", "V25d", "V25c", "V26a", "V26c", "V26e", "V26i", "V26d", "V27f", "V27g-proxy"]
fd = []
for v in FD_ORDER:
    row = by[v]
    p = next(p for p in row["predicted"] if p["panel"].startswith("FRESHDEV") and p["timing"] in ("pre_submit", "pre_score"))
    fd.append((v, p["value"], row["actual_dlb"], row["change_type"], row["date"]))

ST = lambda c: c.startswith("score-type")
S = {}
S["FRESHDEV_all_blind"] = stats([p for p in fd], "FRESHDEV e2e, all blind points (incl. V27g proxy)")
S["FRESHDEV_no_proxy"] = stats([p for p in fd if p[0] != "V27g-proxy"], "FRESHDEV e2e, blind, without V27g proxy")
S["FRESHDEV_scoretype_incl_retrain"] = S["FRESHDEV_all_blind"]  # all FRESHDEV points are fixed-pool changes
S["FRESHDEV_scoretype_excl_retrain"] = stats([p for p in fd if ST(p[3])], "FRESHDEV e2e, score-type only (excl. ranker retrains V24e, V27g)")
S["FRESHDEV_before_30-11"] = stats([p for p in fd if p[0] not in ("V27f", "V27g-proxy")], "FRESHDEV e2e, blind, before 30-11 (V24b..V26d)")
S["FRESHDEV_from_28-11"] = stats([p for p in fd if p[0] in ("V26c", "V26e", "V26i", "V26d", "V27f", "V27g-proxy")], "FRESHDEV e2e, blind, submitted from 28-11 on")
S["FRESHDEV_absF_ge_0.004"] = stats([p for p in fd if abs(p[1]) >= 0.004], "FRESHDEV e2e, blind, abs(dF) >= 0.004")
S["FRESHDEV_absF_ge_0.004_no_proxy"] = stats([p for p in fd if abs(p[1]) >= 0.004 and p[0] != "V27g-proxy"], "FRESHDEV e2e, blind, abs(dF) >= 0.004, without proxy")

# post-hoc reference: the 28-11 section-F set (all vs V23b), VW:100-105
F = [("V25c", 0.0102, 0.012), ("V25d", 0.0113, 0.006), ("V26a", 0.0150, 0.018), ("V26e", 0.0215, 0.022), ("V26c", 0.0241, 0.018)]
S["posthoc_sectionF_vs_V23b"] = stats(F, "POSTHOC: VW section F (28-11 16:44 UTC, all scores known), deltas vs V23b")
S["posthoc_sectionF_plus_new_vs_V23b"] = stats(F + [("V26i", 0.0215 + 0.0005, 0.022), ("V26d", 0.0241 - 0.0013, 0.011),
                                                    ("V27f", 0.0215 + 0.012, 0.012)],
                                               "Section-F frame extended with later blind points (vs V23b; V26i/V27f via V26e, V26d via V26c)")

# other panels (blind only)
other = {}
def collect(prefixes, label):
    pts = []
    for row in rows:
        for p in row["predicted"]:
            if any(p["panel"].startswith(pr) for pr in prefixes) and p["timing"] in ("pre_submit", "pre_score"):
                pts.append((row["version"], p["value"], row["actual_dlb"]))
                break
    return stats(pts, label)
other["R3EVAL"] = collect(["R3EVAL"], "R3EVAL")
other["BLIND"] = collect(["BLIND"], "BLIND (isomer / pool)")
other["NP_HOLDOUT"] = collect(["NP HOLDOUT"], "NP-protocol HOLDOUT")
other["popdev_own"] = collect(["NP-DEV popdev"], "NP-DEV popdev-own")
other["T9_NP_DEV"] = collect(["T9 NP-DEV"], "T9 NP-DEV mapped")
other["H1_panels"] = collect(["H1 panels", "H1-PCP300"], "H1 NP-DEV panels")
other["NPDEV_family_pooled_EXPLORATORY"] = collect(["NP-DEV popdev", "T9 NP-DEV", "H1 panels", "H1-PCP300", "H1b", "Z5", "HX-00"],
                                                   "EXPLORATORY pooled NP-DEV-family (heterogeneous harnesses; not one panel)")
# pre-registered point/delta prediction vs actual (any row with predicted dLB or window point)
pp = []
for row in rows:
    p = next((p for p in row["predicted"] if p["panel"].startswith("predicted dLB") and p["timing"] != "posthoc"), None)
    if p is None and row["window"].get("point") is not None and row["version"] not in ("V10", "V11"):
        pv = r(row["window"]["point"] - row["base_lb"], 4)
        src = "window point - base"
    elif p is not None:
        pv, src = p["value"], p["source"]
    else:
        continue
    # V31D: no own prediction; V22 arms + V15: one shared window for several arms, so point-base is not a per-arm prediction
    # V7: 0.293 registered before V6 had a score (submitted a minute apart), so point - V6 is not a prediction
    if row["version"] in ("V31D", "V22-noBIO5", "V22-M1-only", "V22-BIO5", "V15", "V7"):
        continue
    y = row["actual_dlb"]
    if row["version"] == "V24e":
        pv = 0.001  # A:3682 centre 0.356 built on V24b's predicted 0.355 (A:3681)
    if row["version"] == "V27g-proxy":
        y = round(0.325 - 0.381, 3)  # predicted +0.039 is vs V26e (A:5664): pair with LB proxy vs V26e
    pp.append((row["version"], pv, y))
other["pre-registered_point_dLB"] = stats(pp, "Pre-registered point prediction of dLB (includes transfer factor) vs actual; all versions with a point")
other["pre-registered_point_dLB_no_proxy"] = stats([p for p in pp if p[0] != "V27g-proxy"], "same, without V27g proxy")
other["pre-registered_point_dLB_from_V24"] = stats([p for p in pp if p[0] in ("V24", "V24b", "V24e", "V26a", "V26c", "V26e", "V26g", "V27e", "V26f", "V26i", "V26d", "V27f", "V27g-proxy")],
                                                   "same, V24 onward (incl. proxy)")

# EXPLORATORY (hypothesis chosen after seeing the outcomes): FRESHDEV per-class deltas vs matched base.
# class values: s1_verdict.json / fpnet_v8_freshdev_verdict.json vs_E5_M1_BASE d_class differences; A:3510/3575/3595 (V24b/V24e);
# A:5562 (V27f); A:5664 (A2N2-N2 class 2; class 3 not stated there).
C = [  # version, d_class2, d_class3, dLB
    ("V24b", -0.0103, 0.0071, 0.000), ("V24e", 0.0004, 0.0095, 0.004), ("V25d", 0.0272, 0.0106, 0.006),
    ("V25c", 0.0127, 0.0139, 0.012), ("V26a", 0.0179, 0.0029, 0.006), ("V26c", 0.0099, 0.0126, 0.000),
    ("V26e", 0.0170, 0.0048, 0.004), ("V26d", -0.0028, -0.0014, -0.007), ("V27f", -0.022, 0.030, -0.010),
    ("V27g-proxy", -0.0379, None, -0.046)]
S["EXPLORATORY_class2_only"] = stats([(v, c2, y) for v, c2, c3, y in C], "EXPLORATORY post-hoc: FRESHDEV class-2 delta alone (incl. proxy)")
S["EXPLORATORY_class2_only_no_proxy"] = stats([(v, c2, y) for v, c2, c3, y in C if v != "V27g-proxy"], "EXPLORATORY post-hoc: FRESHDEV class-2 delta alone (no proxy)")
S["EXPLORATORY_class3_only_no_proxy"] = stats([(v, c3, y) for v, c2, c3, y in C if c3 is not None], "EXPLORATORY post-hoc: FRESHDEV class-3 delta alone (no proxy)")

hits = [(row["version"], row["in_window"]) for row in rows if row["in_window"] is not None and row["version"] != "V27g-proxy"]
since24 = [h for h in hits if h[0] in ("V24", "V24b", "V24e", "V25d", "V25c", "V26a", "V26c", "V26e", "V27c", "V26g", "V27e", "V26f", "V26i", "V26d", "V29", "V27f", "V31D")]
windows = dict(all=dict(n=len(hits), hit=sum(1 for h in hits if h[1])),
               from_V24=dict(n=len(since24), hit=sum(1 for h in since24 if h[1]),
                             misses=[h[0] for h in since24 if not h[1]]))

out = dict(
    generated="2026-12-01",
    sources=dict(audit="origin/main:docs/AUDIT_2026-11-19.rst @ debeab3 (A:<line>)",
                 verwacht="origin/main:docs/VERWACHT_VS_GEREALISEERD_2026-11-28.md (VW:<line>)",
                 vervolgplan="origin/main:docs/VERVOLGPLAN_2026-11-28.md (VP:<line>)",
                 receipts="reports/official_submission/*/ (RCPT)",
                 kaggle="competition_submissions API, read-only, 43 entries, 2026-12-01"),
    timing_legend=dict(pre_submit="offline value existed before Kaggle submit", pre_score="after submit, before LB known",
                       posthoc="after LB known"),
    rows=rows, excluded=EXCLUDED,
    stats=dict(freshdev=S, other_panels=other, windows=windows),
)
json.dump(out, open(os.path.join(HERE, "lb_calibration_20261201.json"), "w"), indent=1, ensure_ascii=False)

# --- console summary ---
for k, v in list(S.items()) + list(other.items()):
    print(k, {kk: v.get(kk) for kk in ("n", "sign", "spearman", "pearson", "slope_origin", "ols_slope", "ols_intercept", "ols_resid_sd", "rule_0.9_rmse")})
print("windows", windows)
for row in rows:
    print(row["version"], row["date"], row["base"], row["actual_lb"], row["actual_dlb"], row["in_window"])
