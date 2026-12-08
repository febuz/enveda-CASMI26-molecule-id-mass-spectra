"""Read-only taxonomy inventory on the source machine; no inference or labels as features."""
import sys, json, hashlib
from pathlib import Path
from collections import Counter
import polars as pl
import numpy as np

root = Path('/mnt/pmem1/casmi26')
out = Path(sys.argv[1])
cat = root/'runs/s1v7/data/casmi26-quantized-np-library/out'
meta = pl.read_parquet(cat/'meta.parquet', columns=['ik14'])
keys = dict(zip(meta['ik14'], range(meta.height)))
shards = {k:set(map(int,np.load(cat/f'shard_{k}.npy'))) for k in ('plant','fungi','bacteria','animal')}
universe = (pl.scan_parquet(sorted((root/'runs/c1_residual_20261201/prepared').glob('p??_universe.parquet')))
    .filter((pl.col('cohort')=='R3DEV') & (pl.col('cond')=='clean') & pl.col('cls').is_in(['class2','class3']))
    .collect().unique('gid').to_dicts())
rows=[]
for row in universe:
    idx=keys.get(row['key'])
    tags=[k for k,ids in shards.items() if idx in ids]
    group='fungi' if tags==['fungi'] else 'plant' if tags==['plant'] else 'uncertain' if not tags or len(tags)>1 else 'other'
    rows.append({**row,'catalogue_row':idx,'taxonomy':tags,'stratum':group,
        'selection_order':hashlib.sha256(('casmi26-taxonomy-pdfs-v1|'+row['key']).encode()).hexdigest()})
answer={'counts':dict(Counter(r['cls']+'|'+r['stratum'] for r in rows)),
    'rows':sorted(rows,key=lambda r:(r['cls'],r['stratum'],r['selection_order'],r['gid']))}
out.write_text(json.dumps(answer,indent=2)+'\n')
print(json.dumps(answer['counts']))
