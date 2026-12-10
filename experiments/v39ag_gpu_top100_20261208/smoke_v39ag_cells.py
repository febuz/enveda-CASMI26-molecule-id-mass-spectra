"""End-to-end check of the V39ag cells (Claude, 8 December 2026) on a real production dump, without the driver.
Copies e5_dump.parquet, submission.csv and submission_audit.json of a finished driver run into WORK, then executes the
notebook's code cells after the 6 base cells with /kaggle/input -> MODELS_ROOT and /kaggle/working -> WORK, IS_RERUN=False
(so any failure raises). Usage: CUDA_VISIBLE_DEVICES=1 python3 smoke_v39ag_cells.py NOTEBOOK MODELS_ROOT DRIVER_OUT WORK
"""
import json, shutil, sys
from pathlib import Path

nb, models, src, work = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
work.mkdir(parents=True, exist_ok=True)
for f in ('e5_dump.parquet', 'submission.csv', 'submission_audit.json'):
    shutil.copy2(src / f, work / f)
before = (work / 'submission.csv').read_text().splitlines()
ns = {'__name__': '__main__', 'IS_RERUN': False, 'json': json}
cells = json.loads(nb.read_text())['cells'][6:]
for i, c in enumerate(cells):
    if c['cell_type'] != 'code':
        continue
    src_ = ''.join(c['source']).replace('/kaggle/input', models).replace('/kaggle/working', str(work))
    exec(compile(src_, f'v39ag_cell_{i + 6}', 'exec'), ns)
after = (work / 'submission.csv').read_text().splitlines()
same_top1 = sum(1 for a, b in zip(before[1:], after[1:]) if a.split(',', 1)[1].split(';')[0] == b.split(',', 1)[1].split(';')[0])
print('SMOKE_V39AG', json.dumps(dict(rows_before=len(before), rows_after=len(after), same_top1=same_top1,
                                      applied=json.loads((work / 'submission_audit.json').read_text())['v39ag'].get('applied'))))
