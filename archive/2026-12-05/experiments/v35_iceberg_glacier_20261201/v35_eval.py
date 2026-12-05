"""V35 offline read (Claude, 01-12; issue #15): ICEBERG + GLACIER same-formula re-rank on FRESHDEV, fixed V27b fusion weights (no tuning):
within every same-formula subgroup of the V26e top 60, members are re-sorted by z(base) + 0.5 z(ICE) + 0.5 z(GL) and keep the group's slots.
Per-candidate model score = mean cosine over the molecule's spectra (ICE: positive [M+H]+/[M+Na]+, GL: [M+H]+); a missing score counts as the group mean (z = 0).
Reports paired RR@25 deltas vs the V26e base by class, W_COMP and W_C2, 90% bootstrap, and the strata truth in / not in MassSpecGym (training data of the weights).
Arms: ICE only, GL only, ICE+GL. Usage: python3 v35_eval.py --dir v35 (needs v35_base.parquet, scores_ice.jsonl, scores_gl.jsonl)"""
import argparse, json
from collections import defaultdict
from pathlib import Path
import numpy as np
import polars as pl

W_COMP = {'class1': .25, 'class2': .20, 'class3': .55}; W_C2 = {'class1': .25, 'class2': .55, 'class3': .20}; SEED = 20261201


def z(v):
    v = np.asarray(v, float); s = v.std()
    return (v - v.mean())/s if s > 1e-12 else np.zeros_like(v)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--dir', type=Path, required=True); ap.add_argument('--boot', type=int, default=4000); a = ap.parse_args()
    base = pl.read_parquet(a.dir/'v35_base.parquet')
    sc = {}
    for m in ('ice', 'gl'):
        acc = defaultdict(list)
        for l in (a.dir/f'scores_{m}.jsonl').open():
            r = json.loads(l)
            if r['cos'] is not None:
                acc[(r['gid'], r['smiles'])].append(r['cos'])
        sc[m] = {k: float(np.mean(v)) for k, v in acc.items()}
    groups = {}
    for g, k, c in base.select('gid', 'key', 'cls').unique('gid').iter_rows():
        groups[g] = (k, c)
    msg = dict(base.filter(pl.col('label') == 1).select('gid', 'truth_in_msg').iter_rows())
    rows = defaultdict(list)
    for r in base.sort('gid', 'rank').iter_rows(named=True):
        rows[r['gid']].append(r)
    arms = {'ice': (0.5, 0.0), 'gl': (0.0, 0.5), 'ice_gl': (0.5, 0.5)}
    res = {arm: {} for arm in arms}; cover = {'ice': 0, 'gl': 0, 'members': 0}
    for g, rs in rows.items():
        truth = next((r for r in rs if r['label'] == 1), None)
        b_rr = 1.0/truth['rank'] if truth and truth['rank'] <= 25 else 0.0
        for arm, (wi, wg) in arms.items():
            new_rank = truth['rank'] if truth else None
            if truth and truth['in_group']:
                mem = [r for r in rs if r['formula'] == truth['formula']]
                slots = sorted(r['rank'] for r in mem)
                ice = [sc['ice'].get((g, r['smiles'])) for r in mem]; gl = [sc['gl'].get((g, r['smiles'])) for r in mem]
                if arm == 'ice_gl':
                    cover['ice'] += sum(x is not None for x in ice); cover['gl'] += sum(x is not None for x in gl); cover['members'] += len(mem)
                fill = lambda xs: [x if x is not None else (np.mean([y for y in xs if y is not None]) if any(y is not None for y in xs) else 0.0) for x in xs]
                f = z([r['sc'] for r in mem]) + wi*z(fill(ice)) + wg*z(fill(gl))
                order = np.argsort(-f, kind='stable'); pos = {id(mem[j]): slots[i] for i, j in enumerate(order)}
                new_rank = pos[id(truth)]
            n_rr = 1.0/new_rank if new_rank and new_rank <= 25 else 0.0
            res[arm][g] = (n_rr - b_rr, groups[g][1], msg.get(g))
    out = {'what': __doc__.splitlines()[0], 'groups': len(rows), 'coverage_truth_groups': {k: (v/cover['members'] if cover['members'] else None) for k, v in cover.items() if k != 'members'},
           'n_truth_in_top60': int(base.filter(pl.col('label') == 1).height), 'arms': {}}
    rng = np.random.default_rng(SEED)
    for arm, d in res.items():
        o = {}
        for stratum, keep in (('all', lambda m: True), ('truth_in_msg', lambda m: m is True), ('truth_not_in_msg_or_absent', lambda m: m is not True)):
            byc = {c: np.array([v for v, cc, m in d.values() if cc == c and keep(m)]) for c in W_COMP}
            pres = [c for c in W_COMP if len(byc[c])]
            bt = np.array([sum(W_COMP[c]*rng.choice(byc[c], len(byc[c])).mean() for c in pres) for _ in range(a.boot)])
            o[stratum] = {'n': {c: int(len(byc[c])) for c in pres}, 'd_class': {c: round(float(byc[c].mean()), 5) for c in pres},
                          'd_wcomp': round(sum(W_COMP[c]*float(byc[c].mean()) for c in pres), 5), 'd_wc2': round(sum(W_C2[c]*float(byc[c].mean()) for c in pres), 5),
                          'lo90': round(float(np.quantile(bt, .05)), 5), 'hi90': round(float(np.quantile(bt, .95)), 5),
                          'rank1_wins': int(sum(1 for v, cc, m in d.values() if keep(m) and v > 0.5)), 'rank1_losses': int(sum(1 for v, cc, m in d.values() if keep(m) and v < -0.5))}
        out['arms'][arm] = o
    (a.dir/'v35_eval_report.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
