"""Source flags (pubchem, expansion, t2) per row of the raw R3 harness panels, restricted to the 750 R3DEV clean views of the
Z3 frame. The view key is built exactly as in prepare_e5_prodpool (analyze_v3.with_gid, cond clean, cohort R3DEV).
Row for row this is e5full_prodpool, whose parts carry no source flags. Claude 0440f7, 11-12-2026."""
import glob
import sys
import polars as pl
sys.path.insert(0, '/mnt/pmem1/casmi26/runs/r3/src')
from analyze_v3 import with_gid  # noqa: E402
Z = '/media/knight2/claude-data/knight1/zoo_20261211'
want = sorted(set(pl.read_parquet(f'{Z}/inputs_prodpool/views.parquet', columns=['_group'])['_group'].to_list()))
parts = sorted(glob.glob('/mnt/pmem1/casmi26/runs/r3/panels/p*/panels/*.parquet'))
raw = with_gid(pl.concat([pl.read_parquet(f) for f in parts], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
raw = raw.filter(pl.col('gid').is_in(want))   # the 750 wanted gids are R3DEV views (prepare joins cohort via the manifest); row count must be 737,366
out = raw.select(pl.col('gid').alias('molecule_id'), 'cand_key', 'pubchem', 'expansion', 't2')
out.write_parquet(f'{Z}/h3/harness_src_r3dev.parquet')
print(out.height, out['molecule_id'].n_unique())
