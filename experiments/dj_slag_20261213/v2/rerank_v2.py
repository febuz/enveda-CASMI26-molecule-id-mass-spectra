#!/usr/bin/env python3
"""dj_slag v2 step 3 (PREREG_DJ_SLAG_V2_20261213.md). 'u0': out-of-fold comparison of the variants on U0 only; no test set is opened. 'test': fits the chosen variant and reads V and R3DEV once. CPU."""
import json, sys
import numpy as np, polars as pl, lightgbm as lgb
import rerank as Q, djfeat as F
OUT, SEEDS, BASE = Q.OUT, Q.SEEDS, dict(F.SIGNALS)
VAR = {'v1': [], 'A': ['ums'], 'B': ['ext_analog'], 'C': ['ums', 'ext_analog']}


def load(n, extra):
    d = pl.read_parquet(OUT/f'frame250j_{n}.parquet')
    for c in extra: d = d.join(pl.read_parquet(OUT/f'{ {"ums": "ums", "ext_analog": "ext"}[c]}_{n}.parquet', columns=['molecule_id', 'cand_key', c]), on=['molecule_id', 'cand_key'], how='left')
    F.SIGNALS = {**BASE, **{c: 1 for c in extra}}; d = F.order(d).group_by('molecule_id', maintain_order=True).head(F.TOP); X, names, mono, st, rank, libmax = F.build(d, True); f = d[st[:-1].tolist()]
    return dict(X=X, names=names, mono=mono, st=st, rank=rank, libmax=libmax, y=d['label'].to_numpy().astype(int), gk=f['group_key'].to_numpy(), cls=f['cov_class'].to_numpy(), mids=f['molecule_id'].to_list(), df=d)


def single(d, c):
    """MRR@25 when this signal alone decides the order of the top 250."""
    v = d['df'][c].cast(pl.Float64).fill_null(float('-inf')).fill_nan(float('-inf')).to_numpy(); r = []
    for a, b in zip(d['st'][:-1], d['st'][1:]): r.append(next((1./(k+1) for k, q in enumerate(np.argsort(-v[a:b], kind='stable')[:25]) if d['y'][a+q]), 0.))
    return round(float(np.mean(r)), 5)


def direct(order, st, hit, libmax, limit=.80):
    """Fixed rule: the best external hit of the same molecule and mass goes to place 2; place 1 and shielded lists stay."""
    out = []
    for p, a, b in zip(order, st[:-1], st[1:]):
        k = int(np.argmax(hit[a:b])) + a
        if hit[k] >= limit and libmax[a] < F.SHIELD and p[0] != k: p = np.r_[p[0], k, p[1:][p[1:] != k]]
        out.append(p)
    return out


def rr2(d, s, n):
    e = pl.read_parquet(OUT/f'ext_{n}.parquet', columns=['molecule_id', 'cand_key', 'ext_direct']); hit = d['df'].join(e, on=['molecule_id', 'cand_key'], how='left', maintain_order='left')['ext_direct'].fill_null(0.).to_numpy()
    base = F.final_order(d['st'], s, d['libmax'], F.SHIELD); new = direct(base, d['st'], hit, d['libmax']); f = lambda o: np.array([next((1./(k+1) for k, q in enumerate(p[:25]) if d['y'][q]), 0.) for p in o])
    return f(new), {'lists_changed_by_rule': int(sum((a[:25] != b[:25]).any() for a, b in zip(base, new))), 'effect_of_rule': round(float((f(new)-f(base)).mean()), 5)}


if __name__ == '__main__':
    if sys.argv[1] == 'u0':
        rep, rr = {}, {}
        for v in sys.argv[2].split(','):
            d = load('U0', VAR[v]); rr[v] = Q.rr(d, Q.oof(d, 1., 7), F.SHIELD); rep[v] = {'oof': round(float(rr[v].mean()), 5), **{f'alone_{c}': single(d, c) for c in VAR[v]}}
            if v != 'v1': rep[v]['vs_v1'] = Q.boot(d['gk'], rr[v]-rr['v1'])
            print(v, json.dumps(rep[v]), flush=True)
        (OUT/f'rerank_v2_u0_{"".join(sys.argv[2].split(","))}.json').write_text(json.dumps(rep, indent=1))
    if sys.argv[1] == 'test':   # once, for the variant chosen on U0
        v = sys.argv[2]; assert v in ('A', 'B', 'C') and not (OUT/'rerank_v2_report.json').exists(), 'the test is read only once'
        U = load('U0', VAR[v]); n = len(U['st'])-1; ms = Q.fit(U, np.arange(n), 1., 7); rep = {'variant': v, 'extra': VAR[v], 'U0': {'oof': float(sys.argv[3]), 'v1_oof': .70506, 'train': round(float(Q.rr(U, Q.score(ms, U, 1.), F.SHIELD).mean()), 5)}, 'sets': {}}
        for m, s in zip(ms, SEEDS): m.save_model(str(OUT/f'dj_slag_v2_seed{s}.txt'))
        gain = np.sum([m.feature_importance('gain') for m in ms], 0); rep['importance'] = sorted(([a, round(float(b), 4)] for a, b in zip(U['names'], gain/gain.sum())), key=lambda t: -t[1]); old = [lgb.Booster(model_file=str(OUT/f'dj_slag_seed{s}.txt')) for s in SEEDS]
        ex = set(pl.read_parquet(Q.OUT.parents[1]/'experimenten_20261212/rainbow/uitsluit.parquet')['inchikey14'].to_list()); import hashlib; h = lambda k: int.from_bytes(hashlib.sha256((k+'fpval').encode()).digest()[:8], 'big') % 100; tr = set(pl.read_parquet(Q.OUT.parents[1]/'casmi26_fgn/data/train.parquet', columns=['inchikey14'])['inchikey14'].unique().to_list())
        for k in ('V', 'R3DEV'):
            d, o = load(k, VAR[v]), load(k, []); e = Q.rr(d, -d['rank'].astype(float), 0.); x, rule = rr2(d, Q.score(ms, d, 1.), k); w = Q.rr(o, Q.score(old, o, 1.), F.SHIELD); assert d['mids'] == o['mids']
            t = dict(d['df'].filter(pl.col('label') == 1).select('molecule_id', 'cand_key').iter_rows()); clean = np.array([not (t.get(m) in tr and t.get(m) not in ex and h(t[m]) >= 3) if m in t else True for m in d['mids']])
            r = rep['sets'][k] = {'n': len(e), 'e5': round(float(e.mean()), 5), 'v1': round(float(w.mean()), 5), 'v2': round(float(x.mean()), 5), 'vs_v1': Q.boot(d['gk'], x-w), 'vs_e5': Q.boot(d['gk'], x-e), 'external_rule': rule, 'seen_by_head': int((~clean).sum()), 'clean_vs_v1': Q.boot(d['gk'][clean], (x-w)[clean])}
            r['class_vs_v1'] = {str(c): [round(float((x-w)[s & (d['cls'] == c)].mean()), 5) for s in (np.ones(len(x), bool), clean)] for c in sorted({c for c in d['cls'].tolist() if c is not None}, key=str)}; print(k, json.dumps(r), flush=True)
        a, b = rep['sets']['V'], rep['sets']['R3DEV']; rep['test'] = {'1 winst op U0 buiten de fold': rep['U0']['oof'] > .70506, '2 gemiddeld minstens v1 op V en R3DEV': min(a['vs_v1']['delta']+b['vs_v1']['delta'], a['clean_vs_v1']['delta']+b['clean_vs_v1']['delta']) >= 0, '3 geen klasse van R3DEV onder -0,005': min(q for p in b['class_vs_v1'].values() for q in p) >= -.005}
        rep['passed'] = all(rep['test'].values()); print('TOETS', rep['test'], 'geslaagd', rep['passed']); (OUT/'rerank_v2_report.json').write_text(json.dumps(rep, indent=1))
