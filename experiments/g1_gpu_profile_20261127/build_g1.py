"""G1: stage profile of the V24e notebook on Kaggle CPU vs Kaggle GPU (Claude, 27-11; owner: "maak een betere GPU test").

V0 only measured the time budget on CPU. G1 measures where the time goes and what the GPU changes. Two kernels share one
notebook and differ only in GPU/enable_gpu:
  casmi26-g1-profile-cpu / casmi26-g1-profile-gpu
They derive from V24e (nb d16dd51f, driver casmi_final.py 0ac6cc6a, unchanged) with three changes:
  cell 2: FULL_LIMIT_COMMIT=0 (all molecules take the full path), and a fixed 40-molecule subset of the visible test.
          The subset is 4 per decile of median precursor m/z, chosen within each decile by the smallest sha256(molecule_id).
          All columns are kept (polars), in row order.
  cell 2: writes g1_profile_worker.py, which runs the unchanged driver under cProfile (runpy, run_name='__main__')
          and dumps g1_profile.pstats plus g1_profile_summary.json (top-80 functions by cumulative and own time).
  cell 5: --worker is the profile wrapper; afterwards it writes g1_sysinfo.json (cores, RAM, CUDA, GPU name, subset ids).
Parity is checked locally after download: the CPU rows must equal V0's molecule_detail.jsonl for the 40 ids, and the GPU rows
are compared with CPU (top-1 identity, top-25 overlap). Usage: python build_g1.py"""
from __future__ import annotations
import hashlib, json
from pathlib import Path

BASE = Path(__file__).resolve().parent; ROOT = BASE.parents[1]
SRC = ROOT/'experiments/t1cc_b5_20261126/kaggle/casmi26-v24e-h2h-e5-megastack'
raw = (SRC/'notebook.ipynb').read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith('d16dd51f'), 'V24e source changed'

WRAPPER = r'''import cProfile, json, os, pstats, runpy, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); DRV = os.path.join(HERE, 'casmi_final.py')
args = sys.argv[1:]; OUT = args[args.index('--out')+1]
sys.argv = [DRV] + args
pr = cProfile.Profile(); t0 = time.time(); pr.enable()
try:
    runpy.run_path(DRV, run_name='__main__')
finally:
    pr.disable(); wall = time.time()-t0
    pr.dump_stats(os.path.join(OUT, 'g1_profile.pstats'))
    rows = [{'func': f'{os.path.basename(f)}:{ln}({fn})', 'ncalls': nc, 'tottime': round(tt, 3), 'cumtime': round(ct, 3)}
            for (f, ln, fn), (cc, nc, tt, ct, callers) in pstats.Stats(pr).stats.items()]
    json.dump({'wall_seconds': wall, 'top_cumulative': sorted(rows, key=lambda r: -r['cumtime'])[:80],
               'top_tottime': sorted(rows, key=lambda r: -r['tottime'])[:80]},
              open(os.path.join(OUT, 'g1_profile_summary.json'), 'w'), indent=1)
'''

SUBSET = '''
# G1 (Claude, 27-11): fixed 40-molecule subset, 4 per decile of median precursor m/z, smallest sha256(molecule_id) within a decile
import polars as pl
_q=pl.read_parquet(TEST)
_m=_q.group_by('molecule_id').agg(pl.col('precursor_mz').median().alias('mz')).sort(['mz','molecule_id'])
_ids=_m['molecule_id'].to_list();_n=len(_ids);G1_IDS=[]
for _d in range(10):
    G1_IDS+=sorted(_ids[_d*_n//10:(_d+1)*_n//10],key=lambda x:hashlib.sha256(str(x).encode()).hexdigest())[:4]
G1_IDS=sorted(G1_IDS);SUB=PROJECT/'g1_subset_test.parquet'
_q.filter(pl.col('molecule_id').is_in(G1_IDS)).write_parquet(SUB);TEST=SUB
(PROJECT/'g1_profile_worker.py').write_text(WRAPPER_SRC)
print(json.dumps({'g1_subset':len(G1_IDS),'g1_ids':G1_IDS,'gpu':GPU}),flush=True)
'''

SYSINFO = '''
# G1 (Claude, 27-11): platform facts next to the profile
_si={'cpu_count':os.cpu_count(),'mem_total_kb':next((int(l.split()[1]) for l in open('/proc/meminfo') if l.startswith('MemTotal')),None),'gpu_flag':GPU,'g1_ids':G1_IDS}
try:
    import torch;_si['cuda']=torch.cuda.is_available();_si['gpu_name']=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
except Exception as _e:
    _si['torch_error']=str(_e)[:200]
(WORK/'g1_sysinfo.json').write_text(json.dumps(_si,indent=1));print(json.dumps(_si))
_s=json.loads((WORK/'g1_profile_summary.json').read_text());print('wall',_s['wall_seconds']);print(json.dumps(_s['top_cumulative'][:40],indent=0))
'''

NOTE = ('**G1 stage profile (Claude, 27-11; measurement only, never submitted).** Owner: "maak een betere GPU test". '
        'V24e with all molecules on the full path, run on a fixed 40-molecule subset of the visible test under cProfile; '
        'the driver casmi_final.py (0ac6cc6a) is unchanged. The CPU and GPU kernels differ only in GPU/enable_gpu.')

for slug, gpu in (('casmi26-g1-profile-cpu', False), ('casmi26-g1-profile-gpu', True)):
    nb = json.loads(raw); meta = json.loads((SRC/'kernel-metadata.json').read_text())
    c2 = ''.join(nb['cells'][2]['source']); assert c2.count('GPU=False;FULL_LIMIT_COMMIT=24') == 1 and c2.count('IS_RERUN=') == 1
    c2 = c2.replace('GPU=False;FULL_LIMIT_COMMIT=24', f'GPU={gpu};FULL_LIMIT_COMMIT=0')
    head, sep, tail = c2.partition('FULL_LIMIT=0 if IS_RERUN else FULL_LIMIT_COMMIT\n'); assert sep
    nb['cells'][2]['source'] = (head + sep + 'WRAPPER_SRC=' + repr(WRAPPER) + '\n' + SUBSET + tail).splitlines(True)
    c5 = ''.join(nb['cells'][5]['source']); old = "'--worker',str(PROJECT/'casmi_final.py')"; assert c5.count(old) == 1
    nb['cells'][5]['source'] = (c5.replace(old, "'--worker',str(PROJECT/'g1_profile_worker.py')").rstrip('\n') + '\n' + SYSINFO).splitlines(True)
    nb['cells'][0]['source'] = (''.join(nb['cells'][0]['source']).rstrip('\n') + '\n\n' + NOTE + '\n').splitlines(True)
    for k, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code' and k != 1:
            compile(''.join(c['source']), f'cell{k}', 'exec')
    compile(WRAPPER, 'g1_profile_worker.py', 'exec')
    meta.update(id=f'develuse/{slug}', title=slug.replace('-', ' '), enable_gpu=gpu)
    out = BASE/'kaggle'/slug; out.mkdir(parents=True, exist_ok=True)
    (out/'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False)); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
    print(slug, hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest()[:16], 'gpu' if gpu else 'cpu')
