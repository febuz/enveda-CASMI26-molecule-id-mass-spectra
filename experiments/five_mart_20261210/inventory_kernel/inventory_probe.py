"""5mart phase 1: runtime inventory of every mounted CASMI input (Claude, 10-12-2026). Kaggle CPU, no model, no pandas.
For each file under /kaggle/input: parquet -> schema + rows + row groups (metadata only); csv/tsv -> header + first-row types;
json -> top-level keys (first 60); npy -> shape/dtype (mmap); other -> size. Writes inventory_raw.json."""
import json, os, time
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
T0 = time.time(); ROOT = Path('/kaggle/input'); out = []
for p in sorted(ROOT.rglob('*')):
    if not p.is_file():
        continue
    rel = str(p.relative_to(ROOT)); rec = {'path': rel, 'bytes': p.stat().st_size, 'suffix': p.suffix.lower()}
    try:
        if p.suffix.lower() == '.parquet':
            f = pq.ParquetFile(p); rec['rows'] = f.metadata.num_rows; rec['row_groups'] = f.metadata.num_row_groups
            rec['columns'] = [[fld.name, str(fld.type)] for fld in f.schema_arrow]
        elif p.suffix.lower() in ('.csv', '.tsv'):
            with open(p, 'r', errors='replace') as fh:
                head = fh.readline().rstrip('\n'); first = fh.readline().rstrip('\n')
            sep = '\t' if p.suffix.lower() == '.tsv' else ','
            rec['columns'] = [[c, 'csv'] for c in head.split(sep)][:400]; rec['first_row'] = first[:400]
        elif p.suffix.lower() == '.json' and p.stat().st_size < 50_000_000:
            obj = json.load(open(p)); rec['json_type'] = type(obj).__name__
            rec['keys'] = list(obj.keys())[:60] if isinstance(obj, dict) else None; rec['len'] = len(obj) if hasattr(obj, '__len__') else None
        elif p.suffix.lower() == '.npy':
            a = np.load(p, mmap_mode='r'); rec['shape'] = list(a.shape); rec['dtype'] = str(a.dtype)
    except Exception as e:
        rec['error'] = f'{type(e).__name__}: {str(e)[:160]}'
    out.append(rec)
Path('/kaggle/working/inventory_raw.json').write_text(json.dumps({'files': out, 'n_files': len(out), 'seconds': round(time.time() - T0, 1)}))
print(json.dumps({'files': len(out), 'seconds': round(time.time() - T0, 1)}))
