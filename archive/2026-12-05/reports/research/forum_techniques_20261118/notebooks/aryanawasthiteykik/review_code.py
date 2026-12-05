import glob, json, subprocess, sys, time
from pathlib import Path

def find(pattern):
    hits = sorted(glob.glob(f'/kaggle/input/**/{pattern}', recursive=True), key=len)
    return Path(hits[0]) if hits else None

try:
    import rdkit
except ImportError:
    tag = f'cp{sys.version_info.major}{sys.version_info.minor}'
    wheel = [w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w][0]
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', wheel], check=True)

CODE = find('pipeline.py').parent            # my code + v2 weights
V3 = find('fpnet_v3_config.json').parent       # output of the GPU training notebook
sys.path.insert(0, str(CODE))
DATA = find('train.parquet').parent
COCO = find('coco_meta.pkl').parent
PUBCHEM = find('pc_smiles.npy').parent
POP = find('pc_lsid.npy').parent
CFG = json.load(open(V3 / 'fpnet_v3_config.json'))
print(CFG)
import numpy as np, pandas as pd
import matplotlib.pyplot as plt

res = pd.read_csv(V3 / 'compare_models.csv')
mrr = res.groupby(['split', 'model']).rr.mean().unstack()
splits = ['S1 np-examples', 'S2 enveda-180 holdout']
names = {'S1 np-examples': 'S1: library natural products', 'S2 enveda-180 holdout': 'S2: no public spectra'}

INK, INK2, MUTED, GRID, SURFACE = '#0b0b0b', '#52514e', '#898781', '#e1e0d9', '#fcfcfb'
COLORS = {'fpnet_v2h': '#2a78d6', 'fpnet_v3h': '#eb6834'}
LABELS = {'fpnet_v2h': 'v2 (CPU, 2 x 2,048)', 'fpnet_v3h': 'v3 (GPU, 3 x 4,096)'}
fig, ax = plt.subplots(figsize=(8.5, 4.2), facecolor=SURFACE)
ax.set_facecolor(SURFACE)
x, w = np.arange(len(splits)), 0.34
for k, (model, off) in enumerate([('fpnet_v2h', -w / 2), ('fpnet_v3h', w / 2)]):
    vals = [mrr.loc[s, model] for s in splits]
    ax.bar(x + off, vals, w - 0.02, color=COLORS[model], label=LABELS[model], zorder=3)
    for xi, v in zip(x + off, vals):
        ax.text(xi, v + 0.01, f'{v:.3f}', ha='center', va='bottom', fontsize=10, color=INK2)
ax.set_xticks(x, [names[s] for s in splits], color=INK2)
ax.set_ylabel('MRR@25, fingerprint likelihood alone', color=INK2)
ax.set_ylim(0, max(0.6, mrr.values.max() * 1.15))
ax.set_title('Answers reachable only through PubChem (~5k-10k candidates each)', loc='left', color=INK, fontsize=12)
ax.grid(axis='y', color=GRID, linewidth=0.8, zorder=0)
for s in ('top', 'right'):
    ax.spines[s].set_visible(False)
for s in ('left', 'bottom'):
    ax.spines[s].set_color(MUTED)
ax.tick_params(colors=INK2)
ax.legend(frameon=False, labelcolor=INK2)
plt.tight_layout(); plt.show()

table = res.groupby(['split', 'model']).agg(molecules=('rr', 'size'), MRR=('rr', 'mean'), top1=('top1', 'mean'),
                                            top25=('top25', 'mean')).round(3)
table
import pickle
from multiprocessing import Pool
from casmi import formula_mass
from fingerprints import fp_packed_v2

class NumpyOnly(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) in {('numpy', 'ndarray'), ('numpy', 'dtype'), ('numpy._core.multiarray', '_reconstruct'),
                              ('numpy.core.multiarray', '_reconstruct')}:
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f'blocked {module}.{name}')

with open(COCO / 'coco_meta.pkl', 'rb') as f:
    cm = NumpyOnly(f).load()
coco = pd.DataFrame({'ik14': cm['keys'].astype(str), 'smiles': cm['smiles'].astype(str),
                     'mass': np.load(COCO / 'coco_mass.npy'), 'source': 'coconut'})
tr = pd.read_parquet(DATA / 'train.parquet', columns=['inchikey14', 'normalized_smiles', 'molecular_formula'])
tr = tr.drop_duplicates('inchikey14')
tr = pd.DataFrame({'ik14': tr.inchikey14, 'smiles': tr.normalized_smiles,
                   'mass': tr.molecular_formula.map(formula_mass), 'source': 'train'})
structs = (pd.concat([tr, coco], ignore_index=True).dropna(subset=['mass'])
           .drop_duplicates('ik14').sort_values('mass', ignore_index=True))
with Pool(4) as pool:
    fps = np.stack(pool.map(fp_packed_v2, structs.smiles, chunksize=2000))
structs.to_parquet('/kaggle/working/structures.parquet'); np.save('/kaggle/working/fps.npy', fps)
print(len(structs), fps.shape)
del structs, fps, tr, coco, cm
from pipeline import run
t = time.time()
sub = run(DATA / 'train.parquet', DATA / 'test.parquet', '/kaggle/working/structures.parquet',
          '/kaggle/working/fps.npy', V3 / 'fpnet_v3h.pt', PUBCHEM, POP, gate=0.7,
          hidden=CFG['hidden'], depth=CFG['depth'], ranker_path=V3 / 'learned_ranker_v3.txt')
sub.to_csv('submission.csv', index=False)
print(sub.shape, f'{time.time() - t:.0f}s')
sub.head()