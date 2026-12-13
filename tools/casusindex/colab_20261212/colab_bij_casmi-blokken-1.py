import glob, os, tarfile
for f in sorted(glob.glob('/content/tabel_*.tar')):
    with tarfile.open(f) as t: t.extractall('/content/pak', filter='data')
    os.remove(f)
print('delen R:', sorted(os.listdir('/content/pak/tabel/R')), 'U:', len(os.listdir('/content/pak/tabel/U')))
