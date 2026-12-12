#!/bin/bash
# Fetch the network scores of one Colab machine and put them on node2. Usage: colab_haal.sh NR
set -u
S=casmi-blokken-$1; D=/private/tmp/claude-501/s/840362233038/scratchpad; O=$D/uit_$1; mkdir -p $O
C() { "$HOME/.local/bin/colab" --auth=oauth2 "$@" 2>&1 | grep -v "new version\|colab update\|silence this\|^$"; }
cat > $D/colab_haal.py <<'PY'
import glob, hashlib, os, subprocess
os.chdir('/content/pak/uit')
for f in glob.glob('/content/haal.tar*'): os.remove(f)
fs = sorted(glob.glob('U/*.npz') + glob.glob('U/*.json') + glob.glob('R/*.npz') + glob.glob('R/*.json'))
subprocess.run(['tar', 'cf', '/content/haal.tar', *fs], check=True)
subprocess.run('cd /content && split -b 30000000 -d haal.tar haal.tar. && rm haal.tar', shell=True, check=True)
ps = sorted(glob.glob('/content/haal.tar.*'))
print('DELEN', len(fs), *[f'{os.path.basename(p)}:{hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]}' for p in ps])
PY
R=$(C exec -s $S -f $D/colab_haal.py --timeout 180 | grep DELEN); echo "$R"
for x in ${R#DELEN * }; do f=${x%%:*}; h=${x##*:}
  for k in 1 2 3; do C download -s $S /content/$f $O/$f > /dev/null; [ "$(shasum -a 256 $O/$f 2>/dev/null | cut -c1-16)" = "$h" ] && break; echo "$f poging $k mislukt"; done
done
cat $O/haal.tar.* > $O/haal.tar && rm $O/haal.tar.[0-9]* && tar tf $O/haal.tar | wc -l && scp -q $O/haal.tar node2:/dev/shm/index15k_20261212/haal_$1.tar && ssh node2 "cd /dev/shm/index15k_20261212/blokken && tar xf ../haal_$1.tar && rm ../haal_$1.tar && ls U/*.npz | wc -l && ls R/*.npz | wc -l" && rm -f $O/haal.tar
