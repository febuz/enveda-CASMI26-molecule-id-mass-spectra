#!/usr/bin/env python3
"""Add --num_shards/--shard_index to FraGNNet preproc_scripts/03_prepare_dag_feats.py (Claude, 05-12; '10x faster').
Each shard fragments the molecules with mol_id % num_shards == shard_index; DAGs are one file per mol_id, and
meta_info is {mol_id: [nodes, edges]}, so shards merge by copying dags/ and taking the union of meta_info.json.
Idempotent; asserts the upstream anchors so an upstream change fails loudly. Usage: python shard_patch.py <path to 03 script>"""
import sys
from pathlib import Path
p = Path(sys.argv[1]); s = p.read_text()
if 'num_shards' in s:
    print('already patched'); sys.exit(0)
a = '''    print(
        f">> {len(spec_df)} spectra, {len(mol_df)} molecules"
    )'''
b = '''    if args.num_shards > 1:   # Claude 05-12: shard the molecules across machines
        mol_df = mol_df[mol_df["mol_id"] % args.num_shards == args.shard_index].reset_index(drop=True)
        spec_df = spec_df[spec_df["mol_id"].isin(set(mol_df["mol_id"]))]
        print(f">> shard {args.shard_index}/{args.num_shards}")
    print(
        f">> {len(spec_df)} spectra, {len(mol_df)} molecules"
    )'''
assert s.count(a) == 1, 'anchor 1'; s = s.replace(a, b)
a2 = '''    parser.add_argument(
        "--max_depth", type=int, default=4, help="Maximum fragmentation depth for DAG generation"'''
b2 = '''    parser.add_argument("--num_shards", type=int, default=1, help="split molecules over this many shards (Claude 05-12)")
    parser.add_argument("--shard_index", type=int, default=0, help="which shard this process fragments")
    parser.add_argument(
        "--max_depth", type=int, default=4, help="Maximum fragmentation depth for DAG generation"'''
assert s.count(a2) == 1, 'anchor 2'; s = s.replace(a2, b2)
compile(s, str(p), 'exec'); p.write_text(s); print('patched', p)
