import glob, hashlib, os, subprocess, sys, tarfile
parts = sorted(glob.glob('/content/pak.tar.part_*'))
if parts:
    with open('/content/pak.tar', 'wb') as o:
        for p in parts: o.write(open(p, 'rb').read()); os.remove(p)
    h = hashlib.sha256(open('/content/pak.tar', 'rb').read()).hexdigest(); print('pak sha gelijk', h == '03c0b955e9618921c7c77e58ae8d2f8c9ee2bc1c352673399383f535b4101639'); assert h == '03c0b955e9618921c7c77e58ae8d2f8c9ee2bc1c352673399383f535b4101639'
os.makedirs('/content/pak', exist_ok=True)
for f in sorted(glob.glob('/content/*.tar')):
    with tarfile.open(f) as t: t.extractall('/content/pak', filter='data')
    os.remove(f)
v8 = '/content/pak/nets/v8/fpnet_mlp.pt'
if not os.path.exists(v8): os.symlink('/content/pak/nets/v7/fpnet_mlp.pt', v8)
r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.3.3'], capture_output=True, text=True); print('pip', r.returncode, r.stderr[-200:])
env = dict(os.environ, BLOKKEN_PAK='/content/pak', OMP_NUM_THREADS='1')
cmd = 'cd /content/pak/code && for s in U R; do python3 -u blokken_node2.py score --set $s --procs ' + str(os.cpu_count()) + ' || echo FOUT $s; done; echo KLAAR'
subprocess.Popen(['bash', '-c', cmd], env=env, stdout=open('/content/pak/run.log', 'w'), stderr=subprocess.STDOUT, start_new_session=True)
print('gestart', sorted(os.listdir('/content/pak/tabel')), [len(os.listdir('/content/pak/tabel/' + d)) for d in sorted(os.listdir('/content/pak/tabel'))])
