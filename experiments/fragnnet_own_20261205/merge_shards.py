#!/usr/bin/env python3
"""Merge stage-03 shard dirs (run_shards.sh) into one FraGNNet frag dir (Claude, 05-12).
DAGs are one file per mol_id (dags/<mol_id>.pkl.bz2) and meta_info.json is {mol_id: [nodes, edges]}, so a merge is a move of
the DAG files plus the union of meta_info. Refuses overlapping mol_ids (shards are disjoint by mol_id % N).
Usage: python merge_shards.py OUT_DIR SHARD_DIR [SHARD_DIR ...]"""
import json, sys
from pathlib import Path
out = Path(sys.argv[1]); (out/'dags').mkdir(parents=True, exist_ok=True); meta = {}
for sd in map(Path, sys.argv[2:]):
    m = json.loads((sd/'meta_info.json').read_text())
    clash = set(m) & set(meta); assert not clash, f'{sd}: {len(clash)} mol_ids already merged'
    files = list((sd/'dags').iterdir()); assert len(files) == len(m), f'{sd}: {len(files)} dag files vs {len(m)} meta entries'
    for f in files:
        f.rename(out/'dags'/f.name)
    meta.update(m); print(f'{sd}: +{len(m)} (total {len(meta)})', flush=True)
(out/'meta_info.json').write_text(json.dumps(meta)); print('MERGED', len(meta))
