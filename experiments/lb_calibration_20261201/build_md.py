#!/usr/bin/env python3
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "lb_calibration_20261201.json")))


def f(x, nd=4):
    if x is None:
        return "null"
    s = f"{x:+.{nd}f}".rstrip("0").rstrip(".")
    return s if s not in ("+", "-", "+0", "-0") else "0"


def pv(p):
    t = {"pre_submit": "pre", "pre_score": "pre-score", "posthoc": "POSTHOC"}[p["timing"]]
    der = " derived" if p.get("derived") else ""
    return f"{p['panel']} **{f(p['value'])}** ({t}{der}; {p['source']})"


L = []
L.append("# CASMI26 LB calibration: offline prediction vs public LB (2026-12-01)\n")
L.append("Sources: `origin/main:docs/AUDIT_2026-11-19.rst` @ debeab3 (**A:line**), `docs/VERWACHT_VS_GEREALISEERD_2026-11-28.md` (**VW:line**), "
         "`docs/VERVOLGPLAN_2026-11-28.md` (**VP:line**), `reports/official_submission/*` receipts (**RCPT**), Kaggle API (read-only, 43 entries). "
         "Timing: **pre** = offline value existed before submit; **pre-score** = after submit, before the LB was known; **POSTHOC** = after the LB was known (kept out of headline stats). "
         "ΔLB is against the listed base. Kaggle dates are UTC.\n")
L.append("## Table\n")
L.append("| version | ref | date | base (LB) | change_type | predicted (panel Δ, timing, source) | window [lo; hi] point (source) | LB | ΔLB | in_window |")
L.append("|---|---|---|---|---|---|---|---|---|---|")
for r in d["rows"]:
    w = r["window"]
    win = f"[{w['lo']}; {w['hi']}] pt {w['point'] if w.get('point') is not None else 'null'} ({w['source']})"
    pred = "<br>".join(pv(p) for p in r["predicted"]) or "null"
    if r.get("note"):
        pred += f"<br>_note: {r['note']}_"
    ref = r["ref"] if r["ref"] else "— (not submitted)"
    date = (r["date"] or "—")[:16]
    lbv = f"{r['actual_lb']:.3f}" + (" (proxy = V31D)" if r["version"] == "V27g-proxy" else "")
    L.append(f"| {r['version']} | {ref} | {date} | {r['base']} ({r['base_lb']:.3f}) | {r['change_type']} | {pred} | {win} | {lbv} | {f(r['actual_dlb'],3)} | {r['in_window']} |")
L.append("\nExcluded: " + "; ".join(f"{e['version']} ({e['ref']}): {e['reason']}" for e in d["excluded"]) + ".\n")


def srow(s):
    sg = s["sign"]
    return (f"| {s['label']} | {s['n']} | {sg['agree']}/{sg['agree']+sg['disagree']} (ties ΔLB=0: {sg['ties_dlb0']}) | "
            f"{s.get('spearman','—')} | {s.get('pearson','—')} | {s.get('slope_origin','—')} | {s.get('ols_slope','—')} / {s.get('ols_intercept','—')} | "
            f"{s.get('ols_resid_sd','—')} | {s['rule_0.9_rmse'] if 'rule_0.9_rmse' in s else ('pred RMSE ' + str(s.get('pred_rmse','—')) + ', bias ' + str(s.get('mean_pred_minus_actual','—')) if 'pred_rmse' in s else '—')} |")


L.append("## Stats\n")
L.append("### FRESHDEV (end-to-end E5/S1 harness, fixed pools), blind points only\n")
L.append("Points (ΔFRESHDEV → ΔLB): " + ", ".join(f"{p['version']} {f(p['d_panel'])}→{f(p['d_lb'],3)}" for p in d["stats"]["freshdev"]["FRESHDEV_all_blind"]["points"]) + "\n")
hdr = "| subset | n | sign agree | Spearman | Pearson | slope ΔLB/ΔF (origin) | OLS slope / intercept | resid SD | RMSE of rule 0.9·ΔF |\n|---|---|---|---|---|---|---|---|---|"
L.append(hdr)
for k in ["FRESHDEV_all_blind", "FRESHDEV_no_proxy", "FRESHDEV_scoretype_excl_retrain", "FRESHDEV_before_30-11", "FRESHDEV_from_28-11",
          "FRESHDEV_absF_ge_0.004", "FRESHDEV_absF_ge_0.004_no_proxy", "EXPLORATORY_class2_only", "EXPLORATORY_class2_only_no_proxy", "EXPLORATORY_class3_only_no_proxy", "posthoc_sectionF_vs_V23b", "posthoc_sectionF_plus_new_vs_V23b"]:
    L.append(srow(d["stats"]["freshdev"][k]))
L.append("\nAll FRESHDEV points are fixed-pool changes, so \"score-type incl. retrain\" = the first row. The AUDIT (A:5712) itself counts N2 and A2 as score-type changes on fixed pools.\n")
L.append("### Other panels\n")
L.append(hdr)
for k in ["R3EVAL", "BLIND", "NP_HOLDOUT", "popdev_own", "T9_NP_DEV", "H1_panels", "NPDEV_family_pooled_EXPLORATORY",
          "pre-registered_point_dLB", "pre-registered_point_dLB_no_proxy", "pre-registered_point_dLB_from_V24"]:
    L.append(srow(d["stats"]["other_panels"][k]))
L.append("\nOnly the pooled NP-DEV family (different harnesses, exploratory) and the pre-registered point predictions reach n ≥ 5; R3EVAL (2), BLIND (2), HOLDOUT (2), popdev-own (2), T9 (3), H1 (3) are reported for n only. "
         "Pre-registered point predictions exclude V10/V11 (formula base), V15 and V22 arms (one shared window for several arms), V7 (registered before its base V6 was scored) and V31D (no own prediction); "
         "V24 uses +0.018 and V24e +0.001 (centres built on the base's predicted, not actual, score); the V27g proxy is paired with ΔLB vs V26e (−0.056) because its +0.039 is vs V26e. "
         "For these rows the last column is RMSE(predicted − actual) and mean bias (predicted − actual).\n\n"
         "Panel population check: the 26-11 E5 FRESHDEV read (V24b/V24e; 600 groups, E5_M1 0.305657) and the S1 harness (V25c…V26d; 297 query molecules, E5_M1 base 0.30566) are the same panels.\n")
w = d["stats"]["windows"]
L.append(f"**Windows:** {w['all']['hit']}/{w['all']['n']} hit overall; from V24 on {w['from_V24']['hit']}/{w['from_V24']['n']}, misses {', '.join(w['from_V24']['misses'])}; every miss overall is on the low side.\n")
open(os.path.join(HERE, "lb_calibration_20261201.md"), "w").write("\n".join(L) + "\n")
print("ok")
