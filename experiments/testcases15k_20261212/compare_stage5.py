"""Do two finished notebook runs on the same input have the same Stage 5 output (all candidates and scores)? Outputs only, no labels.

  compare_stage5.py NEW_DIR REFERENCE_DIR OUT.json        both directories hold e5_dump.parquet and submission_audit.json
"""
import hashlib
import json
import sys
from pathlib import Path

import polars as pl

KEYS = ['molecule_id', 'cand_key']


def main():
    new, ref, dst = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    s = [sha(p / 'e5_dump.parquet') for p in (new, ref)]
    a, b = (pl.read_parquet(p / 'e5_dump.parquet') for p in (new, ref))
    out = {'new': str(new), 'reference': str(ref), 'e5_dump_sha256': s, 'same_file': s[0] == s[1], 'rows': [a.height, b.height], 'same_columns': a.columns == b.columns,
           'molecules': [x['molecule_id'].n_unique() for x in (a, b)], 'different_columns': [], 'largest_difference': 0.0}
    if a.height == b.height and a.columns == b.columns:
        for c in a.columns:      # same row order first; a difference in order shows up in the key columns
            if a[c].equals(b[c], null_equal=True):
                continue
            d = float((a[c].cast(pl.Float64) - b[c].cast(pl.Float64)).abs().max() or 0) if a[c].dtype.is_numeric() else None
            out['different_columns'].append([c, d])
            out['largest_difference'] = max(out['largest_difference'], d or 0.0)
        out['key_columns_equal'] = not [c for c, _ in out['different_columns'] if c in KEYS]
    out['equal'] = out['same_file'] or (a.height == b.height and not out['different_columns'])
    dst.write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out))


if __name__ == '__main__':
    main()
