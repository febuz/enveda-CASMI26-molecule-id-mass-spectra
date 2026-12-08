"""Shared notebook cells for the spectrum-to-SMILES notebooks (Claude, 8 December 2026).

Setup and data layer for Kaggle and Colab. On Kaggle the datasets are attached. On Colab they are read from Google Drive
(ehhauwert@gmail.com, MyDrive/CASMI26_Colab/datasets/<name>); when missing there, they are downloaded once from Kaggle
(Kaggle API token in Colab secrets) and cached on Drive. Every dataset has a regeneration reference that the notebooks
print at the cells that use it. No pandas.
"""

REPO = 'febuz/enveda-CASMI26-molecule-id-mass-spectra (private until 13-12-2026)'
DRIVE_SUBDIR = 'MyDrive/CASMI26_Colab/datasets'

DATASETS = {
    'e5full': {
        'kaggle': 'develuse/casmi26-e5full-foldsafe', 'probe': 'r3_p00.parquet', 'size': '511 MB',
        'what': 'Candidate panels of the training views (cohorts R3TRAIN, R3DEV, FRESHDEV): one row per candidate, '
                '97 columns (features, the 5-ranker e5 score, `baseline`, `label`); the node2 copy also has label-derived '
                'truth_* columns, which this fold-safe copy leaves out.',
        'regenerate': [
            'experiments/spectrum_to_smiles_20261208/generators/prepare_e5_full.py delegates to the canonical '
            'joint_matrix_20261206/prepare_e5_full.py with #134 score quarantine; use a fresh --out on node2. '
            'Historical manifest 7940003d describes the old recipe, not authorization for new sidecar scores',
            'its inputs: the r3 harness panels (node2 runs/r3/src/harness_t9.py, panels p00-p07) and s1v7 FRESHDEV panels; '
            'rankers develuse/casmi26-audit-v4-analysis, develuse/casmi26-h2e-rkfix, develuse/casmi26-h2g-regularized-ranker, '
            'develuse/casmi26-fragment-ablation-and-audit; priors develuse/casmi26-own-prior-fast (own PubChem rebuild, '
            'experiments/own_assets) and develuse/casmi26-quantized-np-library',
            'provenance record: generators/e5full_preparation.json (sha256 b8f25473...)'],
    },
    'inputs': {
        'kaggle': 'develuse/casmi26-spectrum-to-smiles-inputs', 'probe': 'walkthrough_examples.json', 'size': '~3 MB',
        'what': 'walkthrough_examples.json (27 worked views with their exact training spectra); view_truths.parquet and '
                'view_truths_v2.parquet (per view: truth SMILES/mass, precursor errors, which of our sources contain the truth; '
                'v2 adds the pipeline median neutral mass and the engine-catalogue check); recall_ladder_v1.json; '
                'alexander_review_20261208.json/.md and case_evidence.json (the 45 review cases); v39ag_report_a5000_nofix.json; README.md.',
        'regenerate': [
            'walkthrough_examples.json: experiments/spectrum_to_smiles_20261208/make_s2s_inputs.py (node2, CPU, ~5 s)',
            'view_truths.parquet: experiments/spectrum_to_smiles_20261208/make_s2s_view_truths.py (node2, CPU)',
            'view_truths_v2.parquet: experiments/spectrum_to_smiles_20261208/augment_s2s_pipeline_facts.py on view_truths.parquet '
            '(node2, CPU, ~100 s; uses the r3 harness numeric_contract and the ensemble_assets engine catalogue)',
            'both read: the e5full panels above, the r3/s1v7 view-to-spectrum group files, the competition train.parquet and '
            'develuse/casmi26-own-pubchem (own PubChem index; source experiments/own_assets)',
            'recall_ladder_v1.json: experiments/nontb_l2tims_20261208/recall_ladder_v1.py on Codex release_v1 '
            '(node2 casmi_data_production_20261208)',
            'alexander_review_20261208.*: PR #145 (main 944ff79), docs/paper_review_20261208/; case_evidence.json: PR #143 '
            '(main 5978133), docs/paper_review_20261208/collect_cases.py',
            'v39ag_report_a5000_nofix.json: develuse/v39ag-fx-research (experiments/v39ag_gpu_top100_20261208/build_fx_research.py)'],
    },
}

SETUP = r'''
import hashlib, importlib.util, json, os, shutil, subprocess, sys, time
from pathlib import Path
T0 = time.monotonic()
ON_KAGGLE = Path('/kaggle/input').exists()
try:
    ON_COLAB = (not ON_KAGGLE) and importlib.util.find_spec('google.colab') is not None
except ModuleNotFoundError:
    ON_COLAB = False
WORK = Path('/kaggle/working') if ON_KAGGLE else Path('/content') if ON_COLAB else Path.cwd()

def pip(*pkgs):
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *pkgs], check=True)

for mod, pkg in (('polars', 'polars'), ('matplotlib', 'matplotlib')):
    if importlib.util.find_spec(mod) is None:
        pip(pkg)
HAVE_RDKIT = importlib.util.find_spec('rdkit') is not None
if not HAVE_RDKIT and INSTALL_RDKIT:
    try:
        pip('rdkit'); HAVE_RDKIT = True
    except Exception as e:
        print('RDKit could not be installed (internet off?); molecule drawings are skipped:', type(e).__name__)
import numpy as np
import polars as pl
import matplotlib.pyplot as plt
pl.Config.set_tbl_rows(40); pl.Config.set_tbl_cols(30); pl.Config.set_fmt_str_lengths(80)
print(json.dumps({'kaggle': ON_KAGGLE, 'colab': ON_COLAB, 'python': sys.version.split()[0], 'polars': pl.__version__, 'rdkit': HAVE_RDKIT}))
'''

DATA_LAYER = r'''
DRIVE_SUBDIR = {drive!r}          # Google Drive of ehhauwert@gmail.com (Colab)
DATASETS = {datasets}

def _kaggle_credentials():
    """Kaggle API token from the environment, ~/.kaggle, or Colab secrets (KAGGLE_API_TOKEN, or KAGGLE_USERNAME + KAGGLE_KEY).
    The token is never printed."""
    home = Path.home() / '.kaggle'
    if os.environ.get('KAGGLE_API_TOKEN') or os.environ.get('KAGGLE_KEY') or (home / 'kaggle.json').exists() or (home / 'access_token').exists():
        return True
    if ON_COLAB:
        from google.colab import userdata
        for name in ('KAGGLE_API_TOKEN', 'KAGGLE_USERNAME', 'KAGGLE_KEY'):
            try:
                value = userdata.get(name)
            except Exception:
                value = None
            if value:
                os.environ[name] = value
    return bool(os.environ.get('KAGGLE_API_TOKEN') or os.environ.get('KAGGLE_KEY'))

def _drive_root():
    if not ON_COLAB:
        return None
    if not Path('/content/drive/MyDrive').exists():
        from google.colab import drive
        drive.mount('/content/drive')
    return Path('/content/drive') / DRIVE_SUBDIR

def dataset_dir(name):
    """Local folder of a dataset: Kaggle attachment, else Google Drive cache, else a one-time Kaggle API download
    (cached on Drive when on Colab). Prints where it came from and how to regenerate it."""
    spec = DATASETS[name]; slug = spec['kaggle']; short = slug.split('/')[1]
    found, origin = None, None
    if ON_KAGGLE:
        hits = sorted(Path('/kaggle/input').rglob(spec['probe']))
        found, origin = (hits[0].parent, 'Kaggle dataset ' + slug) if hits else (None, None)
    drive = _drive_root()
    if found is None and drive is not None and (drive / short).exists():
        hits = sorted((drive / short).rglob(spec['probe']))
        found, origin = (hits[0].parent, 'Google Drive ' + str(drive / short)) if hits else (None, None)
    if found is None:
        local = WORK / 'datasets' / short
        if not any(local.rglob(spec['probe'])):
            if not _kaggle_credentials():
                raise RuntimeError(f'{{slug}} is not attached and not on Drive. On Kaggle: Add Data -> {{slug}}. On Colab: put a Kaggle '
                                   'API token in the Colab secrets (KAGGLE_API_TOKEN, or KAGGLE_USERNAME + KAGGLE_KEY) and rerun.')
            if importlib.util.find_spec('kaggle') is None:
                pip('kaggle>=1.7')
            from kaggle.api.kaggle_api_extended import KaggleApi
            api = KaggleApi(); api.authenticate()
            local.mkdir(parents=True, exist_ok=True)
            api.dataset_download_files(slug, path=str(local), unzip=True, quiet=True)
            if drive is not None:
                shutil.copytree(local, drive / short, dirs_exist_ok=True)
                print('cached on Google Drive:', drive / short)
        found, origin = sorted(local.rglob(spec['probe']))[0].parent, 'Kaggle API download of ' + slug
    print(f'[{{name}}] {{origin}}  ->  {{found}}')
    return found

def regenerate(name):
    spec = DATASETS[name]
    print(f'Dataset {{spec["kaggle"]}} ({{spec["size"]}}): {{spec["what"]}}')
    print('Regenerate with:')
    for line in spec['regenerate']:
        print('  -', line)
'''


def data_layer():
    import json
    return DATA_LAYER.format(drive=DRIVE_SUBDIR, datasets=json.dumps(DATASETS, indent=1))


def data_md(name, used_for):
    d = DATASETS[name]
    regen = '\n'.join('  * ' + x for x in d['regenerate'])
    return (f"> **Data used in this block:** `{d['kaggle']}` ({d['size']}), {used_for}.\n"
            f"> On Kaggle it is attached; on Colab it is read from Google Drive `{DRIVE_SUBDIR}/{d['kaggle'].split('/')[1]}/`.\n"
            f">\n> **Regenerate it with:**\n" + '\n'.join('> ' + ln for ln in regen.splitlines()))
