"""After `z4_train.py confirm`: the verdict on the EXACT notebook (its own lists), not on the lists that z4_train.py rebuilds. Opens no labels.

Reads the per-molecule scores that the one read saved. Rule of PREREG_V39CV (fixed before the read):
  go = lower bound of (notebook - Z3 in the same mode) > 0  and  mean of (notebook - V39cu) > 0, over all molecules.
Everything else is reported, not decided: the other frozen lists (W_*), first places won and lost, residue class 0 and classes 1-2 apart.

  confirm_notebook.py SCORES.parquet LISTS.parquet NOTEBOOK_LISTS.parquet CLASSES.parquet OUT.json [--nb COLUMN]
"""
import argparse
import hashlib
import json
from pathlib import Path

import polars as pl

from z4_train import boot

REF = ['production', 'V39cp', 'E5final', 'Z3_mix50']


def pair(S, a, b):
    d = (S[a] - S[b]).to_numpy()
    one = lambda c: S[c] == 1.0
    return {'old': round(float(S[b].mean()), 4), 'new': round(float(S[a].mean()), 4), 'points': round(float(d.mean()), 4), 'percent': round(100 * float(d.mean()) / float(S[b].mean()), 1),
            'ci95': boot(S['metric_key'].to_list(), d), 'first_places_won': int((one(a) & ~one(b)).sum()), 'first_places_lost': int((~one(a) & one(b)).sum())}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('scores'), ap.add_argument('lists'), ap.add_argument('notebook'), ap.add_argument('classes'), ap.add_argument('out')
    ap.add_argument('--nb', default='V39cv_nb')
    ap.add_argument('--arm', default='Z4be'), ap.add_argument('--mode', default='mix50')
    a = ap.parse_args()
    S, sha = pl.read_parquet(a.scores), lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    R = dict(pl.read_parquet(a.lists).filter((pl.col('arm') == a.arm) & (pl.col('mode') == a.mode)).select('molecule_id', 'keys').iter_rows())
    N = dict(pl.read_parquet(a.notebook).select('molecule_id', 'keys').iter_rows())
    assert set(N) == set(S['molecule_id']) == set(R) and S[a.nb].null_count() == 0
    S = S.join(pl.read_parquet(a.classes), on='molecule_id', how='left', validate='1:1')
    assert S['klasse'].null_count() == 0
    others = [c for c in S.columns if c.startswith('W_')]
    out = {'scores_sha256': sha(a.scores), 'notebook_lists_sha256': sha(a.notebook), 'lists_equal_to_z4_train': sum(list(N[m]) == list(R[m]) for m in N), 'molecules': S.height, 'groups': {}}
    for name, T in (('all', S), ('class 0', S.filter(pl.col('klasse') == 0)), ('classes 1-2', S.filter(pl.col('klasse').is_in([1, 2]))), ('list of natural products', S.filter(pl.col('fpnet_v7') == 'excluded') if 'fpnet_v7' in S.columns else S.head(0))):
        if T.height < 2:
            continue
        g = {'molecules': T.height, 'mrr25': {c: round(float(T[c].mean()), 4) for c in [a.nb, *REF, *others]}, 'top1': {c: round(float((T[c] == 1.0).mean()), 4) for c in [a.nb, *REF, *others]}}
        g.update({f'{a.nb} - {r}': pair(T, a.nb, r) for r in [*REF, *others]})
        g.update({f'{w} - {r}': pair(T, w, r) for w in others for r in ('production', 'E5final')})
        out['groups'][name] = g
    z, e = out['groups']['all'][f'{a.nb} - Z3_{a.mode}'], out['groups']['all'][f'{a.nb} - E5final']
    out['verdict'] = {'rule': 'lower bound (notebook - Z3 same mode) > 0 and mean (notebook - V39cu) > 0', 'go': z['ci95'][0] > 0 and e['points'] > 0}
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out['verdict']), '| lists equal', out['lists_equal_to_z4_train'], 'of', S.height)
    for name, g in out['groups'].items():
        print(f"\n{name} ({g['molecules']})", g['mrr25'])
        for k, v in g.items():
            if ' - ' in k:
                print(f"  {k:28} {v['old']} -> {v['new']}  {v['points']:+.4f} ({v['percent']:+.1f}%) {v['ci95']}  place 1 +{v['first_places_won']} -{v['first_places_lost']}")


if __name__ == '__main__':
    main()
