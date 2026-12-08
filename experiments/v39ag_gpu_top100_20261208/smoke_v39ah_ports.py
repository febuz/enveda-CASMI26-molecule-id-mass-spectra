"""Check of the V39ah port cells on a real production dump (Claude, 8 December 2026). Feature code only: no model is run.

Executes the built notebook's own cells from the V39ag/V39ah init cell up to and including the rep_* cell, with
/kaggle/input -> MODELS_ROOT and /kaggle/working -> WORK, IS_RERUN=False (any failure raises). The notebook globals of
the V39ac cells 0-5 that the ports need are supplied here: OWN_POPF, TEST, PROJECT (a copy of the cell-1 modules) and PINNED.
Usage: python3 smoke_v39ah_ports.py NOTEBOOK MODELS_ROOT DRIVER_OUT WORK POP_CSV TEST_PARQUET PROJECT_DIR
"""
import json, shutil, sys, time
from pathlib import Path

nb, models, src, work, popcsv, test, project = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5]), Path(sys.argv[6]), Path(sys.argv[7])
work.mkdir(parents=True, exist_ok=True)
for f in ('e5_dump.parquet', 'submission.csv', 'submission_audit.json'):
    shutil.copy2(src / f, work / f)
# the runtime refuses to run outside Kaggle/Colab; the smoke runs a copy of the driver modules whose only change is that assert
proj = work / 'project'; shutil.rmtree(proj, ignore_errors=True); shutil.copytree(project, proj)
rt = proj / 'isolated_catalog_runtime.py'; src_rt = rt.read_text()
guard = "assert Path('/kaggle/working').exists() or Path('/content').exists(), 'Remote only'"
assert src_rt.count(guard) == 1; rt.write_text(src_rt.replace(guard, "pass  # smoke copy: remote-only assert removed"))
ns = {'__name__': '__main__', 'IS_RERUN': False, 'json': json, 'OWN_POPF': [popcsv], 'TEST': test, 'PROJECT': proj,
      'PINNED': proj / 'pinned_absent'}
cells = json.loads(Path(nb).read_text())['cells']
start = next(i for i, c in enumerate(cells) if c['cell_type'] == 'code' and ''.join(c['source']).startswith('V39AG_OK, V39AG = True'))
stop = next(i for i, c in enumerate(cells) if 'fragment_chunk_v3((' in ''.join(c['source']))
t0 = time.monotonic()
for i in range(start, stop + 1):
    c = cells[i]
    if c['cell_type'] != 'code':
        continue
    s = ''.join(c['source']).replace('/kaggle/input', models).replace('/kaggle/working', str(work))
    exec(compile(s, f'nb_cell_{i}', 'exec'), ns)
V = ns['V39AG']; Cdf = ns['C']; BASE = ns['BASE']
assert ns['V39AG_OK'], V.get('error')
miss = [b for b in BASE if b not in Cdf.columns]
print('SMOKE_V39AH_PORTS', json.dumps(dict(ok=not miss, missing=miss, cut_rows=Cdf.height, base=len(BASE), seconds=round(time.monotonic() - t0, 1),
                                           source_check=V['ported']['source_check'], rep_seconds=V['ported'].get('rep_seconds'),
                                           rep_q50=V['ported'].get('rep_q50'),
                                           ported_q50={c: float(Cdf[c].median()) for c in ('pop', 'parent_pop', 'pc_pop', 'grp_dmax_max')},
                                           pubchem_rows_in_cut=int(Cdf['_is_pc'].sum()), expansion_rows_in_cut=int(Cdf['expansion'].sum()))))
