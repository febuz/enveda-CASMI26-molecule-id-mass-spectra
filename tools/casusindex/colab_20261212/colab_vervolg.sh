#!/bin/bash
# extra shards for a running machine: upload, unpack, and score them when the first pass has ended. Usage: colab_vervolg.sh NR TAR...
set -u
S=casmi-blokken-$1; shift; D=/private/tmp/claude-501/s/840362233038/scratchpad; P=$D/pakket
C() { "$HOME/.local/bin/colab" --auth=oauth2 "$@" 2>&1 | grep -v "new version\|colab update\|silence this\|^$"; }
for f in "$@"; do for k in 1 2 3; do C upload -s $S $P/$f /content/$f | grep -q Uploaded && break; echo "$S $f poging $k mislukt"; done; done
cat > $D/colab_vervolg_$S.py <<'PY'
import glob, os, subprocess, tarfile
for f in sorted(glob.glob('/content/tabel_*.tar')):
    with tarfile.open(f) as t: t.extractall('/content/pak', filter='data')
    os.remove(f)
env = dict(os.environ, BLOKKEN_PAK='/content/pak', OMP_NUM_THREADS='1')
cmd = 'cd /content/pak/code && while ! grep -q ^KLAAR /content/pak/run.log; do sleep 5; done; for s in U R; do python3 -u blokken_node2.py score --set $s --procs 2 || echo FOUT $s; done; echo ALLES'
subprocess.Popen(['bash', '-c', cmd], env=env, stdout=open('/content/pak/run2.log', 'w'), stderr=subprocess.STDOUT, start_new_session=True)
print('vervolg klaargezet', len(os.listdir('/content/pak/tabel/U')), 'shards')
PY
C exec -s $S -f $D/colab_vervolg_$S.py --timeout 120 | tail -2
