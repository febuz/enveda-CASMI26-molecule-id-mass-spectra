"""Run the V39ag-FX research notebook on node2 (owner 08-12 16:48Z: "zet ook de a5000 in"). Claude, 8 December 2026.
Executes the notebook's code cells in order in one namespace with /kaggle/input -> INPUT_ROOT and /kaggle/working ->
WORK_DIR; nothing else changes (full rounds, GPU via CUDA_VISIBLE_DEVICES). Usage: python3 run_research_node2.py NB INPUT_ROOT WORK_DIR
"""
import json, sys, traceback
from pathlib import Path

nb, inp, work = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
work.mkdir(parents=True, exist_ok=True)
ns = {'__name__': '__main__'}
for i, c in enumerate(x for x in json.loads(nb.read_text())['cells'] if x['cell_type'] == 'code'):
    src = ''.join(c['source']).replace('/kaggle/working', str(work))
    if 'FX_SRC = ' not in src:
        src = src.replace('/kaggle/input', inp)
    try:
        exec(compile(src, f'cell_{i}', 'exec'), ns)
    except Exception:
        print(f'RUN_FAIL code cell {i}', flush=True); traceback.print_exc(); sys.exit(1)
print('RUN_OK', flush=True)
