"""UltraMS ladder L3 (PREREG_LADDER.md, 06-12 08:16 UTC): lambda-scan x RAW-margin activation of the deployed form (top-1 frozen,
reorder ranks 2-25 by U, RRF 1/(3+r_main)+lam/(3+r_U)) on the v1 pool features; selection on mean(FRESHDEV, NP-DEV), BLIND confirms.
Usage: python ums_l3_scan.py POOL_DIR OUT.json"""
import json, sys
import numpy as np
POOL, OUT = sys.argv[1], sys.argv[2]
LAMS = [0.3, 0.6, 1.0, 2.0, 'reorder']; ACTS = ['all', 'margin_q50', 'margin_q25']; B = 4000; SEED = 20261206


def reorder(main, scores):
    slots = sorted(r for r in scores if r >= 1)
    if len(slots) < 2:
        return None
    new = list(main)
    for slot, r in zip(slots, sorted(slots, key=lambda r: (-scores[r], r))):
        new[slot] = main[r]
    return new


def fuse(main, eng, lam):
    if lam == 'reorder':
        return eng
    re_ = {c: i for i, c in enumerate(eng)}; sc = {c: 1 / (3 + i) + lam / (3 + re_[c]) for i, c in enumerate(main)}
    return sorted(main, key=lambda c: (-sc[c], main.index(c)))


def rr_of(lst, y):
    hit = [k for k, c in enumerate(lst) if y[c] == 1]
    return 1 / (hit[0] + 1) if hit else 0.


res = {}
for name in ('FRESHDEV', 'NP-DEV', 'BLIND'):
    F = np.load(f'{POOL}/ums_pool_feats_{name}.npz', allow_pickle=True); g, y, raw, u, nq = F['g'], F['y'], F['raw'], F['u'], int(F['nq'])
    qs = np.unique(g); base, margin, cand = [], [], []
    for q in qs:
        i = np.flatnonzero(g == q); o = i[np.argsort(-raw[i], kind='stable')][:25]; main = list(o)
        margin.append(float(raw[o[0]] - raw[o[1]]) if len(o) > 1 else np.inf); base.append(rr_of(main, y)); cand.append(main)
    margin = np.asarray(margin); base = np.asarray(base)
    thr = {'all': np.inf, 'margin_q50': np.quantile(margin, 0.5), 'margin_q25': np.quantile(margin, 0.25)}
    per = {}
    for act in ACTS:
        for lam in LAMS:
            v = base.copy()
            for k, main in enumerate(cand):
                if not margin[k] < thr[act] and act != 'all':
                    continue
                eng = reorder(main, {r: float(u[c]) for r, c in enumerate(main)})
                if eng is None:
                    continue
                lst = fuse(main, eng, lam); assert lst[0] == main[0]; v[k] = rr_of(lst, y)
            d = v - base; rng = np.random.default_rng(SEED); n = len(d)
            bs = np.array([d[rng.integers(0, n, n)].sum() / nq for _ in range(B)])
            per[f'{act}|{lam}'] = {'delta': round(float(d.sum() / nq), 5), 'lo90': round(float(np.quantile(bs, 0.05)), 5),
                                   'hi90': round(float(np.quantile(bs, 0.95)), 5), 'activated': int(np.sum(margin < thr[act])) if act != 'all' else int(len(cand))}
    res[name] = {'nq': nq, 'queries_scored': int(len(qs)), 'main_raw_mrr': round(float(base.sum() / nq), 5), 'configs': per}
keys = list(res['FRESHDEV']['configs'])
sel = max(keys, key=lambda k: ((res['FRESHDEV']['configs'][k]['delta'] + res['NP-DEV']['configs'][k]['delta']) / 2, k == 'all|0.6'))
bl = res['BLIND']['configs']; ref = 'all|0.6'
adopt = bl[sel]['delta'] >= 0 and bl[sel]['delta'] >= bl[ref]['delta'] - 0.002
dep_gate = sum(res[p]['configs'][sel if adopt else ref]['delta'] >= 0.004 for p in res) >= 2
out = {'prereg': 'PREREG_LADDER.md 08:16 UTC', 'selected': sel, 'selected_dev_mean': round((res['FRESHDEV']['configs'][sel]['delta'] + res['NP-DEV']['configs'][sel]['delta']) / 2, 5),
       'blind_selected': bl[sel], 'blind_v39z_config': bl[ref], 'adopt_selected': bool(adopt), 'deployed_config': sel if adopt else ref,
       'deployed_form_gate_2of3_ge_0.004': bool(dep_gate), 'results': res}
json.dump(out, open(OUT, 'w'), indent=1); print(json.dumps({k: v for k, v in out.items() if k != 'results'}))
