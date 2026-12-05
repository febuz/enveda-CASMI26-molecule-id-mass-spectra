import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
CONC = [
 "1. FRESHDEV stopped predicting dLB. Blind points before 30-11: n=9, signs 6/6, Spearman 0.74, slope 0.70 (origin) / 0.99 (OLS), resid SD 0.0035. Adding V27f: Spearman 0.25 (n=10). Adding the V27g proxy too: Spearman -0.07, slope -0.85 (n=11). n is small, and the break rests on V27f plus one inferred point. The section-F slope of 0.91 is post hoc.",
 "2. Score-type changes on fixed pools are not a safe regime. Without the ranker retrains: n=9, Spearman 0.22, slope 0.27. The pure score-type misses are V26c (+0.008 -> 0.000) and V27f (+0.012 -> -0.010). From 29-11 on, the only sign hit is V26d (-0.0013 -> -0.007).",
 "3. No other panel reaches n>=5. BLIND 0/2 (V26f +0.093, V29 +0.109; both lost). R3EVAL 0/2 (V27f +0.021, V27g +0.032). The A2 prefilter's +0.047 became -0.009 for V26g. T9 and H1 were 3/3 on sign for the V10-V16 expansion, prefilter and ranker changes, at a transfer t of about 0.1-0.4; t for V10/V11 is inflated because their formula base V7 lacks prior v2.",
 "4. The pre-registered point predictions are anti-correlated with the result: n=19, Spearman -0.55. From V24 on: n=13, Spearman -0.60, signs 3/9. All 7 window misses out of 38 are on the low side, so the estimates are systematically optimistic.",
 "5. Post hoc, a hypothesis only: the FRESHDEV class-2 delta alone ranks the 10 blind points with Spearman 0.87 and 8/8 signs; class 3 alone gives 0.01. V27f, A2 and V24b traded class 3 up for class 2 down. V26c (class 2 +0.010 -> 0.000) is the counterexample. Until a pre-registered test confirms this, keep FRESHDEV and R3 deltas non-predictive for slot choice (A:5712).",
]
p = os.path.join(HERE, "lb_calibration_20261201.json")
d = json.load(open(p)); d["conclusion"] = CONC
json.dump(d, open(p, "w"), indent=1, ensure_ascii=False)
m = os.path.join(HERE, "lb_calibration_20261201.md")
txt = open(m).read()
txt = txt.replace("## Table\n", "## Conclusion\n\n" + "\n".join(CONC) + "\n\n## Table\n", 1)
open(m, "w").write(txt)
print("ok")
