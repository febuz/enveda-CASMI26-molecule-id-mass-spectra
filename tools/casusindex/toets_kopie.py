"""Pre-PR check of this directory, run on node2: competition data, training and closed keys (also inside packed graph files), SMILES and secrets.
Usage: python3 toets_kopie.py <directory>   Prints file names and counts; first try it on the page folder, where it must report hits."""
import base64, gzip, re, sys
from pathlib import Path
sys.path.insert(0, '/home/knight2/casmi26_publicatie'); sys.path.insert(0, '/media/knight2/claude-data/knight1/element_v_20261212')
sys.dont_write_bytecode = True
from wedstrijddata import toets, sleutels
from scan import scan, HARD
from uitsluiting import closed
D, I = sleutels(); C = closed(); root = Path(sys.argv[1]); IK = re.compile(r'\b[A-Z]{14}\b'); n = 0
from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*'); GZ = re.compile(r'H4sI[A-Za-z0-9+/=]{40,}'); TOK = re.compile(r'[A-Za-z0-9@+\-\[\]()=#/\\%.]{8,400}')
def uitpakken(t): return t + ''.join(chr(10) + gzip.decompress(base64.b64decode(m)).decode('utf8', 'replace') for m in GZ.findall(t))
def smiles(t):
    uit = {}
    for x in set(TOK.findall(t)):
        x = x.strip('.()')
        if not re.search(r'[=#(\[]|[a-z]\d', x) or len(re.findall('[CcNnOo]', x)) < 6 or re.search(r'[ADEGJKLMQRTUVWXYZdfgjkmqvwxyz_]', re.sub(r'\[[^\]]*\]', '', x)): continue
        m = Chem.MolFromSmiles(x)
        if m is not None and m.GetNumHeavyAtoms() >= 6: uit[x] = Chem.MolToInchiKey(m)[:14]
    return uit
print('train-identiteiten', len(I), 'gesloten sleutels', len(C))
for f in sorted(x for x in root.rglob('*') if x.is_file()):
    n += 1; t = uitpakken(f.read_text(errors='replace')); sm = smiles(t); k = set(IK.findall(t)); r = []
    v = toets(f, D, I)
    if v: r.append(('wedstrijddata', v))
    if k & I: r.append(('trainingssleutels', len(k & I), sorted(k & I)[:2] if len(k & I) < 3 else ''))
    if k & C: r.append(('GESLOTEN sleutels', len(k & C)))
    if sm: r.append(('SMILES', len(sm), 'in train', len(set(sm.values()) & I), 'gesloten', len(set(sm.values()) & C), sorted(x for x in sm if sm[x] in I)[:4]))
    g = {a: b for a, b in scan(t).items()}
    if g: r.append(('scan', {a + (' HARD' if a in HARD else ''): b for a, b in g.items()}))
    c = set(re.findall(r'\b(?:U5K|V1K|H15K|H\d*K)_\d{3,5}\b', t))
    if c: r.append(('casusnummers', len(c), sorted(c)[:3]))
    if len(t) > 2 * f.stat().st_size: r.append(('uitgepakt kB', len(t) // 1000))
    if r: print(f.relative_to(root), r)
print('bestanden', n)
