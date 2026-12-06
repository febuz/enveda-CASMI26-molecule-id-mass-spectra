"""FraGNNet offline kill-switch on Kaggle CPU (Claude, 06-12; PREREG E1SF addendum, deploy conditions).

1. Extract develuse/casmi26-fgn-env-20261206 (sha256 checked against its receipt) to /tmp/fgn.
2. In a separate Python 3.10 process (Kaggle's own torch untouched): import torch, dgl, rdkit, fragnnet; report versions.
3. Rebuild DAGs for 50 dev SMILES and compare (nodes, edges) with node2's meta_info (embedded below).
4. Throughput: the 600-SMILES FRESHDEV benchmark sample with Pool(nproc) -> molecules/s on this Kaggle CPU.
Output: /kaggle/working/killswitch.json. No internet, no GPU.
"""
import hashlib, json, os, subprocess, sys, tarfile, time
T0 = time.monotonic()
REF = __REF__          # [[smiles, nodes, edges], ...] from node2 dev_k20/meta_info.json
BENCH = __BENCH__      # 600 SMILES, fd_top25_sample600.txt (seed 0)
DS = [p for p in ('/kaggle/input/casmi26-fgn-env-20261206', '/kaggle/input/datasets/develuse/casmi26-fgn-env-20261206') if os.path.isdir(p)]
assert DS, os.listdir('/kaggle/input'); DS = DS[0]
rec = json.load(open(f'{DS}/receipt.json')); tgz = f'{DS}/fgn_env.tar.gz'
h = hashlib.sha256()
with open(tgz, 'rb') as f:
    for b in iter(lambda: f.read(1 << 24), b''):
        h.update(b)
out = {'sha_ok': h.hexdigest() == rec['tar_sha256'], 'nproc': os.cpu_count(), 'affinity': len(os.sched_getaffinity(0))}
t = time.monotonic(); os.makedirs('/tmp/fgn', exist_ok=True)
with tarfile.open(tgz) as tf:
    tf.extractall('/tmp/fgn')
out['extract_s'] = round(time.monotonic() - t, 1)
PY = '/tmp/fgn/uvpython/cpython-3.10-linux-x86_64-gnu/bin/python3.10'
ENV = dict(os.environ, PYTHONPATH='/tmp/fgn/fragnnet_src', CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
PRE = "import site; site.addsitedir('/tmp/fgn/site-packages'); "
child = PRE + r'''
import json, sys, time, multiprocessing as mp
import torch, dgl, rdkit, fragnnet
import fragnnet.utils.data_utils as du, fragnnet.utils.frag_utils as fu
ver = {'torch': torch.__version__, 'dgl': dgl.__version__, 'rdkit': rdkit.__version__, 'python': sys.version.split()[0]}
def one(a):
    i, s = a; t0 = time.process_time()
    try:
        m = du.mol_from_smiles(s)
        if m is None or isinstance(m, float): return i, None, time.process_time() - t0
        _, d = fu.timed_get_dags(m, i, 3, True, 4, 30, False, False, 3, False, 2, False, 0)
        return i, ([int(d['dag'].num_nodes), int(d['dag'].num_edges)] if len(d) else None), time.process_time() - t0
    except Exception as e:
        return i, 'ERR ' + type(e).__name__, time.process_time() - t0
if __name__ == '__main__':
    job = json.load(open('/tmp/fgn_job.json')); r = {'versions': ver}
    with mp.get_context('fork').Pool(job['w']) as p:
        ref = p.map(one, list(enumerate(x[0] for x in job['ref'])), chunksize=1)
        r['ref_match'] = sum(1 for (i, nm, _) in ref if nm == job['ref'][i][1:]); r['ref_n'] = len(ref)
        r['ref_mismatch'] = [[job['ref'][i][0], job['ref'][i][1:], nm] for (i, nm, _) in ref if nm != job['ref'][i][1:]][:5]
        t = time.monotonic(); b = p.map(one, list(enumerate(job['bench'])), chunksize=1); w = time.monotonic() - t
    c = sorted(x[2] for x in b)
    r.update({'bench_n': len(b), 'bench_wall_s': round(w, 1), 'mol_per_s': round(len(b) / w, 4), 'cpu_s_mean': round(sum(c) / len(c), 3),
              'cpu_s_median': round(c[len(c) // 2], 3), 'bench_none': sum(1 for x in b if x[1] is None or isinstance(x[1], str))})
    print('RESULT ' + json.dumps(r))
'''
json.dump({'ref': REF, 'bench': BENCH, 'w': len(os.sched_getaffinity(0))}, open('/tmp/fgn_job.json', 'w'))
open('/tmp/fgn_child.py', 'w').write(child)
p = subprocess.run([PY, '-s', '/tmp/fgn_child.py'], env=ENV, capture_output=True, text=True)
out['child_rc'] = p.returncode
res = [l for l in p.stdout.splitlines() if l.startswith('RESULT ')]
out.update(json.loads(res[-1][7:]) if res else {'stderr_tail': p.stderr[-3000:]})
out['seconds'] = round(time.monotonic() - T0, 1)
json.dump(out, open('/kaggle/working/killswitch.json', 'w'), indent=1); print(json.dumps(out, indent=1))
