#!/usr/bin/env python3
"""Is the truth in the candidate pool, from which source, and at which rank? One or more shards of a run (12-12-2026, Claude 0440f7).

Run it on every new masked run before any score is trusted: a truth with the catalogue's flag, or twice in the pool, means a leak."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import polars as pl


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--run', required=True)
    ap.add_argument('--labels', required=True)
    ap.add_argument('--shards', default=None, help='e.g. 0-3; default: every shard with a dump')
    a = ap.parse_args()
    lab = {r['molecule_id']: r for r in pl.read_parquet(a.labels).iter_rows(named=True)}
    dirs = sorted(p.parent for p in Path(a.run).glob('shard_*/work/e5_dump.parquet'))
    if a.shards:
        lo, hi = (a.shards.split('-') + [a.shards])[:2]
        dirs = [d for d in dirs if int(lo) <= int(d.parent.name[-2:]) <= int(hi)]
    rows = []
    for d in dirs:
        s = pl.read_parquet_schema(d / 'e5_dump.parquet')
        fl = [c for c in ('library', 'coconut', 'expansion', 'pubchem', 'nat', 't2') if c in s]
        x = pl.read_parquet(d / 'e5_dump.parquet', columns=['molecule_id', 'cand_key', '_e5', *fl, *[c for c in ('pop_e1', 'fp_mlp') if c in s]])
        for (mid,), g in x.group_by(['molecule_id'], maintain_order=True):
            r = lab[str(mid)]
            h = g.filter(pl.col('cand_key').is_in([r['metric_key'], r['inchikey14_raw']]))
            e = g['_e5'].fill_nan(None)
            rows.append({'mid': str(mid), 'pool': g.height, 'copies': h.height, 'rank_e5': int((e > h['_e5'][0]).sum()) + 1 if h.height else None,
                         'flags': '+'.join(c for c in fl if h.height and (h[c].cast(pl.Float64).fill_nan(None)[0] or 0) > 0) or ('geen vlag (PubChem-laag)' if h.height else 'niet in de pool'),
                         'part': r.get('fpnet_v7', '')})
    t = pl.DataFrame(rows)
    inp = t.filter(pl.col('copies') > 0)
    rk = inp['rank_e5'].to_numpy()
    out = {'shards': len(dirs), 'molecules': t.height, 'truth_in_pool': inp.height, 'share': round(inp.height / t.height, 4), 'truth_twice_in_pool': t.filter(pl.col('copies') > 1).height,
           'source': dict(t.group_by('flags').len().sort('len', descending=True).iter_rows()), 'pool_median': float(t['pool'].median()),
           'e5_rank': {'1': int((rk == 1).sum()), '2-5': int(((rk > 1) & (rk <= 5)).sum()), '6-25': int(((rk > 5) & (rk <= 25)).sum()), '>25': int((rk > 25).sum())},
           'e5_mrr25': round(float(np.where(rk <= 25, 1.0 / np.maximum(rk, 1), 0).sum() / t.height), 4)}
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    sys.exit(main())
