#!/bin/bash
# upload and unpack extra parts on a running machine; the waiting second pass (colab_vervolg.sh) picks them up. Usage: colab_bij.sh NR TAR...
set -u
S=casmi-blokken-$1; shift; D=/private/tmp/claude-501/s/840362233038/scratchpad; P=$D/pakket
C() { "$HOME/.local/bin/colab" --auth=oauth2 "$@" 2>&1 | grep -v "new version\|colab update\|silence this\|^$"; }
for f in "$@"; do for k in 1 2 3; do C upload -s $S $P/$f /content/$f | grep -q Uploaded && break; echo "$S $f poging $k mislukt"; done; done
cat > $D/colab_bij_$S.py <<'PY'
import glob, os, tarfile
for f in sorted(glob.glob('/content/tabel_*.tar')):
    with tarfile.open(f) as t: t.extractall('/content/pak', filter='data')
    os.remove(f)
print('delen R:', sorted(os.listdir('/content/pak/tabel/R')), 'U:', len(os.listdir('/content/pak/tabel/U')))
PY
C exec -s $S -f $D/colab_bij_$S.py --timeout 120 | tail -2
