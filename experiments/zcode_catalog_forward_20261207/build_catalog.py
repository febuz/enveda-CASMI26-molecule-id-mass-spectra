"""Build the stage-1 catalog-subset kernel (zcode, 07-12): filter casmi26-vt0 to a stable, mass-relevant 5-10M subset
with Morgan-4096 fingerprints, for the two-phase forward-evidence experiment (PREREGISTRATION_CATALOG.md).

Inputs (Kaggle): dataset ishankarnick/casmi26-vt0 (the vt arrays) + competition train.parquet (for the mass range).
Output: catalog parquet + packed fingerprint matrix + report. CPU, bounded ~6 h.
The fingerprint workers run from a written module file (fp_worker.py) with a Pool initializer, so the pattern is
robust under fork and spawn start methods.
"""
from pathlib import Path
import ast, hashlib, json, uuid

HERE = Path(__file__).resolve().parent
SLUG = 'casmi26-catalog-build'
SEED = 20261205
CAP = 10_000_000
MASS_MARGIN_DA = 0.5
COMP = 'enveda-CASMI26-molecule-id-mass-spectra'
VT_DATASET = 'ishankarnick/casmi26-vt0'

CELL_MASS_RANGE = (
    "from pathlib import Path\n"
    "import pyarrow.parquet as pq, numpy as np\n"
    "TRAIN = next(Path('/kaggle/input').rglob('train.parquet'))\n"
    "lo_p, hi_p = 1e9, 0.0\n"
    "for b in pq.ParquetFile(TRAIN).iter_batches(batch_size=65536, columns=['precursor_mz']):\n"
    "    v = np.asarray(b.column('precursor_mz').to_pylist(), np.float64)\n"
    "    v = v[np.isfinite(v) & (v > 0)]\n"
    "    if len(v):\n"
    "        lo_p = min(lo_p, float(v.min())); hi_p = max(hi_p, float(v.max()))\n"
    "print('precursoren:', round(lo_p, 3), '-', round(hi_p, 3), 'Da')"
)

CELL_VT_LOAD = (
    "VT = next(Path('/kaggle/input').rglob('vt_mass.npy')).parent\n"
    "vt_mass = np.load(VT/'vt_mass.npy', mmap_mode='r')\n"
    "vt_off = np.load(VT/'vt_off.npy', mmap_mode='r')\n"
    "vt_smiles = np.load(VT/'vt_smiles.npy', mmap_mode='r')   # één concatenated ASCII-blob (PubChem-tier layout)\n"
    "try:\n"
    "    vt_npar = np.load(VT/'vt_npar.npy', mmap_mode='r')\n"
    "except FileNotFoundError:\n"
    "    vt_npar = None\n"
    "try:\n"
    "    vt_pc = np.load(VT/'vt_pc.npy', mmap_mode='r')\n"
    "except FileNotFoundError:\n"
    "    vt_pc = None\n"
    "n_all = len(vt_mass)\n"
    "lo_m, hi_m = float(lo_p) - MASS_MARGIN_DA, float(hi_p) + MASS_MARGIN_DA\n"
    "a_idx = int(np.searchsorted(vt_mass, lo_m, 'left')); z_idx = int(np.searchsorted(vt_mass, hi_m, 'right'))\n"
    "print(f'catalogus: {n_all:,} rijen | in massavenster [{lo_m:.1f}, {hi_m:.1f}]: {z_idx - a_idx:,}')\n"
    "def row_smiles(i):\n"
    "    base = int(vt_off[0])\n"
    "    a0, a1 = int(vt_off[i]) - base, int(vt_off[i + 1]) - base\n"
    "    return bytes(vt_smiles[a0:a1]).decode('ascii')"
)

CELL_SELECT = (
    "if z_idx - a_idx > CAP:\n"
    "    rng = np.random.default_rng(SEED)\n"
    "    idx = np.unique(a_idx + (rng.random(CAP) * (z_idx - a_idx)).astype(np.int64))\n"
    "    print('gestratificeerde steekproef:', len(idx))\n"
    "else:\n"
    "    idx = np.arange(a_idx, z_idx)\n"
    "    print('alle in-range rijen:', len(idx))"
)

CELL_WORKER_AND_FP = (
    "import time\n"
    "from multiprocessing import Pool\n"
    "import sys\n"    "try:\n"
    "    import rdkit\n"
    "    assert rdkit.__version__ == '2026.03.3', rdkit.__version__\n"
    "except (ImportError, AssertionError):\n"
    "    import subprocess\n"
    "    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.03.3'], check=True)\n"

    "(Path('/kaggle/working')/'fp_worker.py').write_text(\n"
    "    \"import numpy as np\\n\"\n"
    "    \"from rdkit import Chem, RDLogger\\n\"\n"
    "    \"from rdkit.Chem import rdFingerprintGenerator\\n\"\n"
    "    \"RDLogger.DisableLog('rdApp.*')\\n\"\n"
    "    \"_gen = None\\n\"\n"
    "    \"def init_worker():\\n\"\n"
    "    \"    global _gen\\n\"\n"
    "    \"    _gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096)\\n\"\n"
    "    \"def fp_one(smiles):\\n\"\n"
    "    \"    m = Chem.MolFromSmiles(smiles)\\n\"\n"
    "    \"    return np.packbits(_gen.GetFingerprintAsNumPy(m)) if m is not None else None\\n\")\n"
    "sys.path.insert(0, '/kaggle/working')\n"
    "import fp_worker\n"
    "rows = [(row_smiles(int(i)), float(vt_mass[int(i)]),\n"
    "         int(vt_npar[int(i)]) if vt_npar is not None else 0,\n"
    "         bool(vt_pc[int(i)]) if vt_pc is not None else False) for i in idx]\n"
    "t0 = time.monotonic()\n"
    "with Pool(4, initializer=fp_worker.init_worker) as pool:\n"
    "    fps = pool.map(fp_worker.fp_one, [r[0] for r in rows], chunksize=2000)\n"
    "unparseable = sum(1 for f in fps if f is None)\n"
    "keep = [j for j, f in enumerate(fps) if f is not None]\n"
    "rows = [rows[j] for j in keep]; fps = [fps[j] for j in keep]\n"
    "print('rijen met fingerprint:', len(fps), '| niet-ontleedbaar:', unparseable, '|', round(time.monotonic() - t0), 's')"
)

CELL_WRITE = (
    "import pyarrow.parquet as pq, pyarrow as pa\n"
    "OUT = Path('/kaggle/working'); OUT.mkdir(parents=True, exist_ok=True)\n"
    "tab = pa.table({'smiles': [r[0] for r in rows], 'exact_mass': [r[1] for r in rows],\n"
    "                'n_par': [r[2] for r in rows], 'pc_flag': [r[3] for r in rows]})\n"
    "pq.write_table(tab, OUT/'catalog_subset.parquet')\n"
    "packed = np.stack(fps)\n"
    "np.save(OUT/'catalog_fp_packed.npy', packed)\n"
    "report = {'builder': 'zcode', 'design': 'PREREGISTRATION_CATALOG.md', 'seed': SEED, 'cap': CAP,\n"
    "          'vt_rows_total': n_all, 'in_mass_window': int(z_idx - a_idx), 'selected': int(len(rows)),\n"
    "          'unparseable': unparseable, 'mass_range_da': [round(lo_m, 1), round(hi_m, 1)],\n"
    "          'precursor_range_da': [round(lo_p, 1), round(hi_p, 1)],\n"
    "          'stability_alerts': 'meegeleverd als kolom in fase 2, niet als uitsluiting (voorgelegd)',\n"
    "          'no_test_data': True, 'official_submission': False}\n"
    "(OUT/'catalog_build_report.json').write_text(json.dumps(report, indent=1))\n"
    "print(json.dumps(report, indent=1))"
)

CELLS = [
    ('markdown', '# Fase 1: catalogus-subset (5-10M stabiele, massa-relevante SMILES) uit casmi26-vt0\n\n'
                 '**Doel** (PREREGISTRATION_CATALOG.md): een deterministische, massa-relevante subset van het publieke 47,7M virtuele NP-bestand, mét Morgan-4096 fingerprints voor de fase-A-scoring. Geen testdata, geen inzending.\n\n'
                 '**Kaders.** CPU, begrensd ~6 u; deterministische selectie (seed 20261205); stabiliteitsalerts worden MEEGELEVERD als kolom, niet als uitsluiting. De fingerprint-workers draaien via een weggeschreven module (`fp_worker.py`) met een Pool-initializer — robuust onder fork en spawn.'),
    ('code', "import os\nSEED = 20261205\nCAP = 10000000\nMASS_MARGIN_DA = 0.5\nprint('Instellingen:', SEED, CAP, MASS_MARGIN_DA)"),
    ('markdown', '## 0. Massabereik uit de competitie-train\n\nHet catalogus-massabereik = [min, max] van de train-precursoren, met 0,5 Da marge. **Enige invoer uit competitiedata** (bereik alleen, geen testdata).'),
    ('code', CELL_MASS_RANGE),
    ('code', CELL_VT_LOAD),
    ('code', CELL_SELECT),
    ('code', CELL_WORKER_AND_FP),
    ('code', CELL_WRITE),
]


def build():
    body = []
    for kind, text in CELLS:
        if kind == 'code':
            ast.parse(text)
        cell = {'cell_type': kind, 'id': str(uuid.uuid5(uuid.NAMESPACE_URL, SLUG+str(len(body))))[:8],
                'metadata': {}, 'source': text.splitlines(True)}
        if kind == 'code':
            cell.update(execution_count=None, outputs=[])
        body.append(cell)
    nb = {'cells': body, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
          'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
    out = HERE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True)
    (out/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    title_slug = 'casmi26-catalog-build-20261207'
    meta = {'id': 'develuse/'+title_slug, 'title': 'CASMI26 Catalog Build 20261207', 'code_file': 'notebook.ipynb',
            'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_internet': True,
            'dataset_sources': [VT_DATASET], 'kernel_sources': [],
            'competition_sources': [COMP]}
    (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
    manifest = {'builder': 'zcode', 'purpose': 'stage 1: catalog subset + fingerprints (PREREGISTRATION_CATALOG.md)',
                'notebook_sha256': hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest(),
                'inputs': {'dataset_sources': [VT_DATASET], 'competition_sources': [COMP]},
                'gpu': False, 'bounded_hours': 6, 'official_submission': False}
    (out/'build_manifest.json').write_text(json.dumps(manifest, indent=2))
    print(json.dumps({k: manifest[k] for k in ('notebook_sha256',)} | {'cells': len(nb['cells']), 'folder': str(out)}))


if __name__ == '__main__':
    build()
