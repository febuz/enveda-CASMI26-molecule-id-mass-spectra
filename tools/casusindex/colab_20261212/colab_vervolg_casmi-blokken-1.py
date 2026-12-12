import glob, os, subprocess, tarfile
for f in sorted(glob.glob('/content/tabel_*.tar')):
    with tarfile.open(f) as t: t.extractall('/content/pak', filter='data')
    os.remove(f)
env = dict(os.environ, BLOKKEN_PAK='/content/pak', OMP_NUM_THREADS='1')
cmd = 'cd /content/pak/code && while ! grep -q ^KLAAR /content/pak/run.log; do sleep 5; done; for s in U R; do python3 -u blokken_node2.py score --set $s --procs 2 || echo FOUT $s; done; echo ALLES'
subprocess.Popen(['bash', '-c', cmd], env=env, stdout=open('/content/pak/run2.log', 'w'), stderr=subprocess.STDOUT, start_new_session=True)
print('vervolg klaargezet', len(os.listdir('/content/pak/tabel/U')), 'shards')
