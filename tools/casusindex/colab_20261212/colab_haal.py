import glob, hashlib, os, subprocess
os.chdir('/content/pak/uit')
for f in glob.glob('/content/haal.tar*'): os.remove(f)
fs = sorted(glob.glob('U/*.npz') + glob.glob('U/*.json') + glob.glob('R/*.npz') + glob.glob('R/*.json'))
subprocess.run(['tar', 'cf', '/content/haal.tar', *fs], check=True)
subprocess.run('cd /content && split -b 30000000 -d haal.tar haal.tar. && rm haal.tar', shell=True, check=True)
ps = sorted(glob.glob('/content/haal.tar.*'))
print('DELEN', len(fs), *[f'{os.path.basename(p)}:{hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]}' for p in ps])
