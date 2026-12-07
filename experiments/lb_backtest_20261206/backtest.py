"""G1 LB backtest: how well did our pre-registered windows predict the public LB? (Claude, 6 December 2026)

Source: `kaggle competitions submissions --csv` (submissions_20261206.csv, 50 most recent). Each description carries the
pre-registered window and, for most, the parent label ("V39w-V39s-..." = child V39w of parent V39s).
* predicted delta = window midpoint - parent LB; realized delta = LB - parent LB.
* Reported: per-child table, slope (realized on predicted, through the origin and OLS) with identity bootstrap CI,
  in-window rate, mean (realized - midpoint), and the same restricted to children of V33a / V39s (the 0.385 era).
No pandas. Usage: python3 backtest.py [csv] [out.json]
"""
import csv, json, re, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'submissions_20261206.csv'
out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / 'backtest_report.json'
rows = list(csv.DictReader(open(src)))
LAB = re.compile(r'(?i)\b(v\d+[a-z]*)\b')
WIN = re.compile(r'window \[?\s*(0\.\d+)\s*[-,]\s*(0\.\d+)')


def labels(desc):
    head = desc.split(':')[0].replace('develuse/casmi26-', '')
    return [x.upper().replace('V', 'V', 1) for x in LAB.findall(head)]


subs = []
for r in rows:
    if not r['publicScore']:
        continue
    labs = [l[0] + l[1:].lower() for l in labels(r['description'])]
    w = WIN.search(r['description'])
    subs.append(dict(ref=r['ref'], date=r['date'], desc=r['description'][:90], child=labs[0] if labs else None,
                     parent=labs[1] if len(labs) > 1 else None, lb=float(r['publicScore']),
                     win=(float(w.group(1)), float(w.group(2))) if w else None))
lb_of = {}
for s in sorted(subs, key=lambda s: s['date']):   # first scored submission of a label is its LB
    if s['child'] and s['child'] not in lb_of and not s['desc'].startswith('HEDGED'):
        lb_of[s['child']] = s['lb']
tab = []
for s in subs:
    if not (s['win'] and s['parent'] and s['parent'] in lb_of):
        continue
    mid = sum(s['win']) / 2; base = lb_of[s['parent']]
    tab.append(dict(child=s['child'], parent=s['parent'], parent_lb=base, lb=s['lb'], win=s['win'], mid=round(mid, 4),
                    pred=round(mid - base, 4), real=round(s['lb'] - base, 4), in_window=s['win'][0] <= s['lb'] <= s['win'][1],
                    hedged=s['desc'].startswith('HEDGED')))


def stats(t, B=5000, seed=20261206):
    if len(t) < 3:
        return None
    p = np.array([x['pred'] for x in t]); y = np.array([x['real'] for x in t]); n = len(t)
    rng = np.random.default_rng(seed)
    def slopes(i):
        pi, yi = p[i], y[i]
        thru = float((pi @ yi) / (pi @ pi)) if pi @ pi > 0 else np.nan
        A = np.c_[np.ones(len(i)), pi]
        ols = np.linalg.lstsq(A, yi, rcond=None)[0] if np.ptp(pi) > 0 else (np.nan, np.nan)
        return thru, float(ols[1]), float(ols[0])
    bs = np.array([slopes(rng.integers(0, n, n)) for _ in range(B)])
    pt = slopes(np.arange(n))
    ci = lambda k: [round(float(np.nanpercentile(bs[:, k], 5)), 3), round(float(np.nanpercentile(bs[:, k], 95)), 3)]
    return dict(n=n, slope_through_origin=round(pt[0], 3), slope_through_origin_ci90=ci(0), ols_slope=round(pt[1], 3),
                ols_slope_ci90=ci(1), ols_intercept=round(pt[2], 4), in_window_rate=round(float(np.mean([x['in_window'] for x in t])), 3),
                mean_pred=round(float(p.mean()), 4), mean_real=round(float(y.mean()), 4),
                mean_real_minus_mid=round(float((y - p).mean()), 4), sd_real_minus_mid=round(float((y - p).std(ddof=1)), 4),
                share_real_gt_0=round(float((y > 0).mean()), 3), share_real_lt_0=round(float((y < 0).mean()), 3),
                rmse_window_mid=round(float(np.sqrt(((y - p) ** 2).mean())), 4), rmse_zero_forecast=round(float(np.sqrt((y ** 2).mean())), 4))


era = [x for x in tab if x['parent'] in ('V33a', 'V39s') and not x['hedged']]
rep = dict(what='G1 LB backtest of pre-registered windows', source=src.name, scored_submissions=len(subs),
           with_window_and_parent=len(tab), all=stats([x for x in tab if not x['hedged']]), era_V33a_V39s=stats(era),
           table=sorted(tab, key=lambda x: x['child']))
out.write_text(json.dumps(rep, indent=1, default=list))
for k in ('all', 'era_V33a_V39s'):
    print(k, json.dumps(rep[k]))
for x in rep['table']:
    print(f"{x['child']:>6} <- {x['parent']:<5} parent {x['parent_lb']:.3f}  win {x['win'][0]:.3f}-{x['win'][1]:.3f}  pred {x['pred']:+.4f}  real {x['real']:+.4f}  {'IN' if x['in_window'] else '--'}{'  hedged' if x['hedged'] else ''}")
