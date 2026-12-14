#!/usr/bin/env python3
"""5mart cat27: label every unique R3 candidate SMILES with Grok's 27 structure categories (rules only, no model).

Uses a pinned copy of Grok's categories.py (node2 /home/knight2/casmi26/alphafill_2d_20261210/src/categories.py,
sha256 f766385f...). The label is a function of the molecular graph only, so it is available for every candidate at
inference. Output: <out>/cand_categories_<tag>.parquet with columns smiles, cat27 (string), cat27_id (int8, index in
CATEGORIES; -1 = unparsable). Usage: cat27_label_candidates.py --categories PATH --e5-dump PATH --tag r3dev --out DIR --procs 12
"""
import argparse, hashlib, importlib.util, json, time
from multiprocessing import Pool
from pathlib import Path

import polars as pl

PINNED = 'f766385fd12645341876a2b3c609b24f9baa920b93ee789be1eae01bc036f3fc'
_cat = None


def _init(path):
    global _cat
    spec = importlib.util.spec_from_file_location('categories27', path); _cat = importlib.util.module_from_spec(spec); spec.loader.exec_module(_cat)


def _label(chunk):
    out = []
    for s in chunk:
        try:
            m = _cat.parse_mol(s) if s else None
            out.append(_cat.category_of_mol(m) if m is not None else None)
        except Exception:
            out.append(None)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--categories', type=Path, required=True); ap.add_argument('--e5-dump', type=Path, required=True)
    ap.add_argument('--tag', required=True); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--procs', type=int, default=12)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    sha = hashlib.sha256(a.categories.read_bytes()).hexdigest(); assert sha == PINNED, f'categories.py changed: {sha}'
    smi = pl.scan_parquet(a.e5_dump).select(pl.col('cand_smiles').cast(pl.String)).unique().collect()['cand_smiles'].to_list()
    _init(a.categories); cats = list(_cat.CATEGORIES)
    step = 2000; chunks = [smi[i:i + step] for i in range(0, len(smi), step)]
    with Pool(a.procs, initializer=_init, initargs=(str(a.categories),)) as pool:
        lab = [x for part in pool.imap(_label, chunks, chunksize=1) for x in part]
    df = pl.DataFrame({'smiles': smi, 'cat27': lab}).with_columns(
        pl.col('cat27').map_elements(lambda c: cats.index(c), return_dtype=pl.Int8).fill_null(-1).alias('cat27_id'))
    df.write_parquet(a.out / f'cand_categories_{a.tag}.parquet')
    rep = {'tag': a.tag, 'unique_smiles': len(smi), 'unparsable': int((df['cat27_id'] < 0).sum()), 'categories_sha256': sha,
           'counts': dict(df.group_by('cat27').len().sort('len', descending=True).rows()), 'seconds': round(time.monotonic() - t0, 1)}
    (a.out / f'cand_categories_{a.tag}.json').write_text(json.dumps(rep, indent=1, default=str)); print(json.dumps({k: rep[k] for k in ('tag', 'unique_smiles', 'unparsable', 'seconds')}))


if __name__ == '__main__':
    main()
