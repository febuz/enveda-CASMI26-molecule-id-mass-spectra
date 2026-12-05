"""Colab GPU notebook for the JEPA-style world model (G2, owner 21-11: Colab pre-run).

Same skeleton as make_colab_nas.py (worker fpnet_train.py embedded verbatim, SHA recorded,
data via the Kaggle API with the token from Colab Secrets, upload to a PRIVATE Kaggle dataset)
but for --models wm: the world model plus the pre-registered world tests (adduct shift, energy
shift, tailoring step; pass criterion cos >= 0.2 above null, >= 60% directional — AUDIT 21-11).
Usage: python make_colab_wm.py  ->  notebooks/casmi26_colab_fpnet_wm.ipynb
"""
from pathlib import Path
import ast, csv, hashlib, json
BASE = Path(__file__).parent; ROOT = BASE.parents[1]
OUT_NB = ROOT/'notebooks'/'casmi26_colab_fpnet_wm.ipynb'
DATASET = 'develuse/casmi26-fpnet-wm-colab'
ARGS = ['--production', '--models', 'wm', '--epochs-wm', '8', '--amp-dtype', 'bf16', '--budget-min', '420']


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


def main():
    worker = (BASE/'fpnet_train.py').read_text(); ast.parse(worker); sha = hashlib.sha256(worker.encode()).hexdigest()
    audit = json.dumps([r['molecule_id'].split('_')[-1] for r in csv.DictReader((ROOT/'reports/kaggle_ablation_v1/fragment_ablation/audit_per_molecule.csv').open())])
    intro = f"""# CASMI26 · JEPA-style world model + world tests (Colab GPU)

**What this does.**
- Trains the latent forward model (molecule + conditions → spectrum embedding) with EMA target encoder,
  InfoNCE and variance hinge (``--models wm``), bf16 autocast, fp32 checkpoints.
- Runs the pre-registered **world tests**: adduct shift ([M+H]+ vs [M+Na]+), energy shift (20 vs 60 eV)
  and the tailoring step (unseen products). Pass criterion (AUDIT 21-11, before any result):
  mean cosine >= 0.2 above the shuffled null and >= 60% of pairs in the right direction, per test.
- The world model is NOT a submission component: it becomes a ranker-feature candidate only after the
  usual pre-registered NP-protocol test on the fresh panel.

**Before you run.**
1. Runtime → Change runtime type → **GPU** (T4 is enough; bf16 works on Ampere/Ada).
2. Secrets (key icon): `KAGGLE_API_TOKEN` with notebook access on. Never paste the token into a cell.
3. Runtime → Run all. Budget: about 2–4 GPU-hours.

**Output.** A private Kaggle dataset `{DATASET}` with `fpnet_wm.pt`, `fpnet_config.json`,
`fpnet_report.json` (incl. the world-test cosines vs null) and `worker.log`.
- Worker `fpnet_train.py` SHA-256 `{sha[:16]}…`, identical to the Kaggle jobs and the NAS notebook.
- Exclusions: the same audit-keys list as the Colab NAS notebook (v4 audit identities).
"""
    setup = f"""import os, sys, json, hashlib, subprocess, time
from pathlib import Path
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'kaggle==2.2.5', 'rdkit==2026.3.3', 'polars', 'pyarrow'], check=True)
import torch
print('torch', torch.__version__, '| cuda', torch.cuda.is_available(), '|', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NO GPU: switch the runtime to GPU')
assert torch.cuda.is_available(), 'Select a GPU runtime first'
WORK = Path('/content/casmi26_wm'); WORK.mkdir(exist_ok=True); DATA = WORK/'data'; DATA.mkdir(exist_ok=True); OUT = WORK/'fpnet'; OUT.mkdir(exist_ok=True)
(WORK/'fpnet_train.py').write_text({worker!r})
assert hashlib.sha256((WORK/'fpnet_train.py').read_bytes()).hexdigest() == {sha!r}
from google.colab import userdata
os.environ['KAGGLE_API_TOKEN'] = userdata.get('KAGGLE_API_TOKEN')   # Colab Secret; not printed, not stored in the notebook
"""
    data = """from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi(); api.authenticate()
api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', 'train.parquet', path=str(DATA), quiet=False)
api.dataset_download_file('develuse/casmi26-ensemble-assets', 'validation_manifest.parquet', path=str(DATA), quiet=False)
import zipfile
for z in DATA.glob('*.zip'):
    zipfile.ZipFile(z).extractall(DATA); z.unlink()
TRAIN, VAL = next(DATA.rglob('train.parquet')), next(DATA.rglob('validation_manifest.parquet'))
print({p.name: round(p.stat().st_size/1e6, 1) for p in (TRAIN, VAL)}, 'MB')
"""
    run = f"""t0 = time.time()
with open(OUT/'worker.log', 'w') as log:
    p = subprocess.run([sys.executable, str(WORK/'fpnet_train.py'), '--train', str(TRAIN), '--out', str(OUT), '--validation-manifest', str(VAL),
                        '--audit-keys-json', {audit!r}, *{ARGS!r}], stdout=log, stderr=subprocess.STDOUT, env={{**os.environ, 'PYTHONUNBUFFERED': '1'}})
print(open(OUT/'worker.log').read()[-5000:]); print('return code', p.returncode, '| hours', round((time.time()-t0)/3600, 2))
assert p.returncode == 0
"""
    show = """rep = json.loads((OUT/'fpnet_report.json').read_text())
wm = rep['results'].get('wm', rep['results'])
print(json.dumps({k: v for k, v in wm.items() if not isinstance(v, list)}, indent=1)[:3000])
for k, v in wm.items():
    if isinstance(v, dict) and any('null' in str(kk) or 'cos' in str(kk) for kk in v):
        print(k, json.dumps(v, indent=1)[:1200])
"""
    upload = f"""meta = {{'title': 'casmi26 fpnet wm colab', 'id': {DATASET!r}, 'licenses': [{{'name': 'other'}}]}}
(OUT/'dataset-metadata.json').write_text(json.dumps(meta))
(OUT/'colab_receipt.json').write_text(json.dumps({{'worker_sha256': {sha!r}, 'args': {ARGS!r}, 'gpu': torch.cuda.get_device_name(0), 'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}}, indent=1))
try:
    api.dataset_create_version(str(OUT), version_notes='fpnet world model (Colab)', dir_mode='skip', quiet=False)
except Exception as e:
    print('no existing dataset, creating private one:', str(e)[:120]); api.dataset_create_new(str(OUT), public=False, dir_mode='skip', quiet=False)
print('uploaded to', {DATASET!r}, '(private)')
"""
    for s in (setup, data, run, show, upload):
        ast.parse(s)
    nb = {'nbformat': 4, 'nbformat_minor': 5,
          'metadata': {'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}, 'accelerator': 'GPU', 'colab': {'provenance': []}},
          'cells': [cell('markdown', intro), cell('code', setup), cell('markdown', '## 1 · Data via the Kaggle API'), cell('code', data),
                    cell('markdown', '## 2 · World-model training (bf16) and the three world tests'), cell('code', run),
                    cell('markdown', '## 3 · Result: world-test cosines vs null'), cell('code', show),
                    cell('markdown', '## 4 · Upload as a private Kaggle dataset'), cell('code', upload)]}
    OUT_NB.write_text(json.dumps(nb, indent=1)); print(OUT_NB, 'worker', sha[:16])


if __name__ == '__main__':
    main()
