#!/usr/bin/env python3
"""dj_slag v4 diagnosis: where does v3 lose points? Learning set (U0 + R3DEV) out of fold only; V is not opened."""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent/'v3'), str(H.parent)]
import step1 as S, step2 as T, djfeat as F, rerank as Q
from joblib import Parallel, delayed


def fold_scores(d, c, f, q, seeds):
    tr, te = np.flatnonzero(f != q), np.flatnonzero(f == q); ms = S.fit(d, tr, c, seeds); ix = np.concatenate([np.arange(d['st'][m], d['st'][m+1]) for m in te]); return ix, F.prior(d['rank'][ix], c['beta'])+np.mean([m.predict(d['X'][ix], num_threads=4) for m in ms], 0)


if __name__ == '__main__':
    d = S.arm(T.pool(), 'N'); n = len(d['mids']); res = Parallel(n_jobs=15, max_nbytes='1M')(delayed(fold_scores)(d, S.V2, S.folds(d['gk'], 5, r), q, Q.SEEDS) for r in range(3) for q in range(5)); s = np.zeros((3, len(d['rank'])))
    for i, (ix, v) in enumerate(res): s[i//5][ix] = v
    np.save(H/'v3_oof_scores.npy', s); st = d['st']; y = d['y'] == 1; rr = lambda p, a: next((1./(k+1) for k, q in enumerate(p[:25]) if y[q]), 0.); out = {}
    base, free, noshield, both, e5, pos, shield = [np.zeros(n) for _ in range(7)]
    for r in range(3):
        for m, (a, b) in enumerate(zip(st[:-1], st[1:])):
            v = s[r][a:b]; lm = d['libmax'][a]; e = np.arange(a, b); o = a+np.argsort(-v, kind='stable'); lock = np.r_[a, a+1+np.argsort(-v[1:], kind='stable')]; sh = lm >= F.SHIELD
            base[m] += rr(e if sh else lock, a)/3; free[m] += rr(e if sh else o, a)/3; noshield[m] += rr(lock, a)/3; both[m] += rr(o, a)/3; e5[m] = rr(e, a); shield[m] = sh; h = np.flatnonzero(y[a:b]); pos[m] = h[0]+1 if len(h) else 9999
    for nm, k in (('alles', np.ones(n, bool)), ('U0', d['set'] == 0), ('R3DEV', d['set'] == 1)):
        p = pos[k]; out[nm] = {'n': int(k.sum()), 'e5': e5[k].mean(), 'v3': base[k].mean(), 'plaats1_vrij': free[k].mean(), 'zonder_schild': noshield[k].mean(), 'beide_vrij': both[k].mean(), 'afgeschermd': shield[k].mean(), 'E5_plaats1_goed': (p == 1).mean(), 'plaats 2-25': ((p > 1) & (p <= 25)).mean(), 'plaats 26-250': ((p > 25) & (p <= 250)).mean(), 'niet in 250': (p > 250).mean(), 'plafond_met_slot': np.where(p == 1, 1, np.where(p <= 250, np.where(shield[k] == 1, e5[k], .5), 0)).mean(), 'plafond_vrij': (p <= 250).mean()}
        out[nm] = {a: round(float(b), 5) for a, b in out[nm].items()}; out[nm]['vrij_vs_v3'] = Q.boot(d['gk'][k], (free-base)[k]); out[nm]['schild_vs_v3'] = Q.boot(d['gk'][k], (noshield-base)[k])
    np.savez(H/'diag.npz', base=base, free=free, e5=e5, pos=pos, shield=shield); print(json.dumps(out, indent=1))
