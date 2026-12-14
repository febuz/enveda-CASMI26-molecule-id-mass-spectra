#!/usr/bin/env python3
"""Colab version of the submitted Safe v3 notebook (Claude, 9 December 2026; owner: "open Safe V3 in Colab zodat ik het door
kan lopen, genereer data zoals in de pdf-bestanden met cases, volledige datasets via Drive, standaard GPU T4").

Input: the exact submitted notebook (develuse/finalist-1-safe-060 v3, sha db239bc9...). Output: a Colab notebook that
* defaults to a T4 GPU runtime (notebook metadata) and checks the GPU in its first code cell;
* mounts Google Drive and uses CASMI26_colab/inputs as the dataset store. A missing input is fetched once from Kaggle
  (Colab secrets KAGGLE_API_TOKEN or KAGGLE_USERNAME + KAGGLE_KEY) and kept on Drive with a SHA-256 manifest; then every
  input is copied to the Kaggle layout /kaggle/input/{competitions,datasets/develuse,notebooks/develuse}/<slug>;
* runs the 26 Safe v3 cells verbatim, with one recorded change: the final pandas assert also accepts a pandas module
  that the Colab runtime had already loaded before any pipeline code ran;
* writes case data for the visible test (candidate x evidence matrix, top-25 per molecule with every channel, all
  isomer alternatives, in-sample reference rank) and runs the fold-safe dev-case replay (replay.py, export_cases.py,
  build_v2_pdfs.py from CASMI26_colab/replay_bundle) to produce the same case PDFs as the v2s/v2r set;
* copies everything to CASMI26_colab/runs/<UTC>/.
Usage: build_colab_safe_v3.py --notebook safe_db239bc9.ipynb --out finalist-1-safe-060-v3-colab.ipynb
"""
import argparse, hashlib, json
from pathlib import Path

SAFE_SHA = 'db239bc9cbb6b206d3c0b0972405a32b8565e782ace56e31e6779cc4f96b6607'
RISKON_SHA = '81655c4883ef5df3cc4959adab5149d9f1bd79fc954ecf28b20a33721baf98a4'
PANDAS_OLD = 'assert _audit["pandas_imported"] is False'
PANDAS_NEW = ('assert _audit["pandas_imported"] is False or COLAB_ENV_PANDAS_PRELOADED, '
              '"pandas was imported by the pipeline"   # Colab: the runtime itself may load pandas before any pipeline code')

INTRO = """# Safe v3 in Colab — `Finalist-1-Safe-060` v3 (publiek LB 0,382, ref 59573514)

Deze notebook draait de **ingediende Safe v3-pijplijn ongewijzigd** (26 cellen; notebook-sha `db239bc9…`) in Colab, met:

1. **Colab-A** — T4-GPU-controle en Google Drive (`Mijn Drive/CASMI26_colab`, gedeeld vanuit ehhauwert).
2. **Colab-B** — invoer: de 6 datasets, 14 kernel-outputs en de wedstrijddata van de Kaggle-run. Staat een bron nog niet op
   Drive, dan haalt de cel hem één keer op van Kaggle. Daarvoor zijn de Colab-secrets `KAGGLE_API_TOKEN` of
   `KAGGLE_USERNAME` + `KAGGLE_KEY` nodig (sleutel-icoon links). Daarna komt hij uit Drive, met een SHA-256-manifest.
   Alles wordt gekopieerd naar dezelfde paden als op Kaggle (`/kaggle/input/...`).
3. **Stage 0–11** — de Safe v3-cellen. Enige wijziging: de laatste pandas-controle accepteert pandas dat Colab zelf al had
   geladen.
4. **Colab-D** — case-data van deze run: kandidaat × bewijsmatrix, top-25 per molecuul met alle kanalen, alle
   isomeer-alternatieven, en de in-sample referentierang (de zichtbare test bestaat uit train-kopieën, dus dit is
   géén kwaliteitsmaat).
5. **Colab-E** — de fold-veilige dev-casussen (R3DEV, gelabeld) via `replay.py` → `export_cases.py` → `build_v2_pdfs.py`.
   Dit levert dezelfde casus-PDF's als de v2s/v2r-set.

**Runtime:** standaard T4-GPU. Kies bij voorkeur ook *High-RAM*: Kaggle gaf 4 vCPU en 29 GB, standaard-Colab heeft 2 vCPU en
13 GB. Volledige run (400 moleculen): ongeveer 2,5–5 uur. Voor een snelle doorloop zet je `COLAB_MOLECULES = 40` in Colab-A.
Alle uitvoer komt in `CASMI26_colab/runs/<UTC>/`."""

CELL_A = r'''# Colab-A: T4 GPU, Google Drive, options (changes nothing in the Safe v3 cells below)
import os, sys, json, time, shutil, subprocess, hashlib, zipfile
from pathlib import Path
COLAB_ENV_PANDAS_PRELOADED = 'pandas' in sys.modules   # loaded by the Colab runtime itself, before any pipeline code
COLAB_MOLECULES = None      # None = all 400 visible-test molecules (as on Kaggle); e.g. 40 for a quick walk-through
RUN_DEV_CASES = True        # Colab-E: fold-safe dev-case replay + case PDFs
RUN_UTC = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
_gpu = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv,noheader'], capture_output=True, text=True)
print('GPU:', _gpu.stdout.strip() or 'geen')
assert _gpu.returncode == 0 and _gpu.stdout.strip(), 'Kies Runtime > Runtime-type wijzigen > T4 GPU'
print('CPU:', os.cpu_count(), 'vCPU; RAM:', round(os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 1e9, 1), 'GB; pandas al geladen door Colab:', COLAB_ENV_PANDAS_PRELOADED)
from google.colab import drive
drive.mount('/content/drive')
_roots = [Path('/content/drive/MyDrive/CASMI26_colab')] + sorted(Path('/content/drive/.shortcut-targets-by-id').glob('*/CASMI26_colab'))
DRIVE_ROOT = next((p for p in _roots if (p / 'inputs').exists()), None)
assert DRIVE_ROOT, 'Map CASMI26_colab niet gevonden: voeg de gedeelde map (ehhauwert) als snelkoppeling toe aan Mijn Drive'
DRIVE_INPUTS, DRIVE_RUN = DRIVE_ROOT / 'inputs', DRIVE_ROOT / 'runs' / RUN_UTC
DRIVE_RUN.mkdir(parents=True, exist_ok=True)
print(json.dumps({'drive_root': str(DRIVE_ROOT), 'run_dir': str(DRIVE_RUN)}))'''

CELL_B = r'''# Colab-B: inputs. Drive is the store; a missing input is fetched once from Kaggle (Colab secrets) with a SHA-256 manifest.
COMPETITION = 'enveda-CASMI26-molecule-id-mass-spectra'
DATASETS = %(datasets)s
KERNELS = %(kernels)s
SOURCES = [('competitions', COMPETITION)] + [('datasets', s) for s in DATASETS] + [('notebooks', s) for s in KERNELS]

def _kaggle():
    try:
        from google.colab import userdata
        for k in ('KAGGLE_API_TOKEN', 'KAGGLE_USERNAME', 'KAGGLE_KEY'):
            try:
                v = userdata.get(k)
            except Exception:
                v = None
            if v:
                os.environ[k] = v
    except ImportError:
        pass
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'kaggle==2.2.5'], check=True)
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate(); return api

def _retry(fn, what):   # Kaggle rate limit (429) and dropped connections: wait and retry, never skip
    for i in range(8):
        try:
            return fn()
        except Exception as e:
            if i < 7 and any(s in str(e) for s in ('429', 'Too Many', 'RemoteDisconnected', 'Connection')):
                print(f'{what}: {type(e).__name__}, opnieuw over {60 * (i + 1)} s'); time.sleep(60 * (i + 1)); continue
            raise

def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()

def _manifest(d):
    out = {}
    for p in sorted(d.rglob('*')):
        if p.is_file() and p.name != '.colab_complete.json':
            h = hashlib.sha256()
            with p.open('rb') as f:
                for b in iter(lambda: f.read(1 << 22), b''):
                    h.update(b)
            out[str(p.relative_to(d))] = {'bytes': p.stat().st_size, 'sha256': h.hexdigest()}
    return out

def sync(kind, slug):
    """One zip per input on Drive (inputs/<kind>/<slug>.zip + .manifest.json). Missing -> fetch once from Kaggle."""
    z = DRIVE_INPUTS / kind / f'{slug}.zip'; mf = DRIVE_INPUTS / kind / f'{slug}.manifest.json'
    if z.exists() and mf.exists():
        return 'drive', z
    api = globals().get('_KAGGLE_API') or _kaggle(); globals()['_KAGGLE_API'] = api
    tmp = Path('/content/dl') / kind / slug; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    if kind == 'datasets':
        _retry(lambda: api.dataset_download_files(f'develuse/{slug}', path=str(tmp), unzip=True, quiet=True), slug)
    elif kind == 'notebooks':
        tok = None
        while True:   # every page of the kernel output (page size 200 keeps the number of list calls low)
            _, tok = _retry(lambda: api.kernels_output(f'develuse/{slug}', str(tmp), force=True, quiet=True, page_token=tok, page_size=200), slug)
            if not tok:
                break
    else:
        _retry(lambda: api.competition_download_files(COMPETITION, path=str(tmp), quiet=True), slug)
        for zz in tmp.glob('*.zip'):
            zipfile.ZipFile(zz).extractall(tmp); zz.unlink()
    files = _manifest(tmp); z.parent.mkdir(parents=True, exist_ok=True)
    local_zip = Path('/content/dl') / f'{slug}.zip'
    with zipfile.ZipFile(local_zip, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
        for rel in files:
            zf.write(tmp / rel, rel)
    shutil.copy(local_zip, z)
    mf.write_text(json.dumps({'source': f'{kind}:{slug}', 'utc': time.strftime('%%FT%%TZ', time.gmtime()), 'zip_sha256': _sha(local_zip), 'files': files}, indent=1))
    shutil.rmtree(tmp, ignore_errors=True); local_zip.unlink()
    return 'kaggle', z

_status = {}
for kind, slug in SOURCES:
    t0 = time.monotonic(); how, z = sync(kind, slug); _status[f'{kind}/{slug}'] = how
    target = Path('/kaggle/input') / kind / (slug if kind == 'competitions' else f'develuse/{slug}')
    if not target.exists():
        target.mkdir(parents=True)
        with zipfile.ZipFile(z) as zf:   # local disk, like the Kaggle input mount
            zf.extractall(target)
        files = json.loads((z.parent / f'{slug}.manifest.json').read_text())['files']
        missing = [r for r in files if not (target / r).is_file() or (target / r).stat().st_size != files[r]['bytes']]
        assert not missing, f'{slug}: {len(missing)} files missing or wrong size after unzip'
    print(f'{kind}/{slug}: {how}, {round(time.monotonic() - t0)} s')

if COLAB_MOLECULES:   # quick walk-through: the first N molecules of sample_submission, test.parquet filtered to match
    import polars as pl
    comp = Path('/kaggle/input/competitions') / COMPETITION
    for p in [comp / 'test.parquet', comp / 'sample_submission.csv']:
        assert p.exists(), p
    ss = pl.read_csv(comp / 'sample_submission.csv'); keep = ss['molecule_id'].head(COLAB_MOLECULES)
    ss.filter(pl.col('molecule_id').is_in(keep)).write_csv(comp / 'sample_submission.csv')
    pl.read_parquet(comp / 'test.parquet').filter(pl.col('molecule_id').is_in(keep)).write_parquet(comp / 'test.parquet')
    print('snelle doorloop:', COLAB_MOLECULES, 'moleculen')

Path('/kaggle/working').mkdir(parents=True, exist_ok=True); os.chdir('/kaggle/working')
_tests = sorted(str(p) for p in Path('/kaggle/input').rglob('test.parquet'))
print(json.dumps({'inputs': len(SOURCES), 'from_kaggle': sum(v == 'kaggle' for v in _status.values()), 'test_parquet_files': _tests}))
assert len(_tests) >= 1'''

CELL_C = r'''# Colab-C: environment report (Kaggle ran the pinned docker image of the kernel metadata; Colab differs, so record it)
import importlib, platform
_env = {'python': platform.python_version()}
for _m in ('polars', 'pyarrow', 'numpy', 'scipy', 'torch', 'lightgbm', 'sklearn'):
    try:
        _env[_m] = importlib.import_module(_m).__version__
    except Exception as e:
        _env[_m] = f'missing: {type(e).__name__}'
print(json.dumps(_env)); (Path('/kaggle/working') / 'colab_environment.json').write_text(json.dumps(_env, indent=1))'''

CELL_D_MD = """## Colab-D — case-data van deze run (zichtbare test)

Per molecuul:
* de query-spectra (adduct, precursor, aantal pieken);
* de top-25 met elk bewijskanaal en de E5-leider;
* alle isomeer-alternatieven, niet afgekapt (de diagnostiek in de pijplijn houdt er maar 20 moleculen × 5 groepen);
* de in-sample referentierang.

De zichtbare test bestaat uit kopieën van train-spectra. Die referentierang is dus alleen voor inspectie en zegt niets over
de kwaliteit."""

CELL_D = r'''# Colab-D: case data of this run (visible test), written to /kaggle/working/cases and Drive
import polars as pl
CASES = Path('/kaggle/working/cases'); CASES.mkdir(exist_ok=True)
cand = CTX.candidates
cand.write_parquet(CASES / 'candidate_evidence_matrix.parquet')
ev_cols = [c for c in cand.columns if c.startswith('ev_') or c in ('e5_unbiased', 'mass_error_ppm', 'mass_error_ppm_bruker_corr', 'source_route', 'l2tims_score', 'pop_e1', 'baseline')]
key_col = next(c for c in ('cand_key', 'metric_key', 'ik14') if c in cand.columns)
smi_col = next(c for c in ('canonical_isomeric_smiles', 'output_smiles', 'cand_smiles') if c in cand.columns)
rows = []
for mid, top in _by_mid.items():
    for r, (smi, key) in enumerate(top, 1):
        rows.append({'molecule_id': mid, 'rank': r, 'smiles': smi, 'metric_key': key})
top25 = pl.DataFrame(rows)
best = cand.select('molecule_id', pl.col(key_col).alias('metric_key'), *ev_cols).group_by('molecule_id', 'metric_key').agg(pl.all().max())
top25 = top25.join(best, on=['molecule_id', 'metric_key'], how='left')
top25.write_parquet(CASES / 'top25_with_evidence.parquet'); top25.write_csv(CASES / 'top25_with_evidence.csv')
iso = cand.select('molecule_id', pl.col(key_col).alias('metric_key'), pl.col(smi_col).alias('isomer_smiles'), *[c for c in ('e5_unbiased', 'source_route') if c in cand.columns])
iso.join(top25.select('molecule_id', 'metric_key', 'rank'), on=['molecule_id', 'metric_key'], how='inner').sort('molecule_id', 'rank').write_parquet(CASES / 'isomer_alternatives_top25_all.parquet')
spec = _test_df.group_by('molecule_id').agg(pl.len().alias('spectra'), pl.col('adduct').unique().alias('adducts'), pl.col('precursor_mz').mean().alias('precursor_mz_mean'),
                                            pl.col('instrument_type').unique().alias('instruments'))
spec.write_parquet(CASES / 'query_spectra_summary.parquet')
# In-sample reference: the visible test copies train spectra; exact (precursor_mz, adduct, peak count) matches give the identity.
train_p = next(Path('/kaggle/input').rglob('train.parquet'))
tr = pl.read_parquet(train_p, columns=['inchikey14', 'precursor_mz', 'adduct', 'num_peaks']).with_columns(pl.col('precursor_mz').round(6))
te = _test_df.select('molecule_id', pl.col('precursor_mz').round(6), 'adduct', pl.col('ms2_mzs').list.len().alias('num_peaks'))
ref = te.join(tr, on=['precursor_mz', 'adduct', 'num_peaks'], how='inner').group_by('molecule_id').agg(pl.col('inchikey14').mode().first().alias('reference_ik14'))
ranked = ref.join(top25.select('molecule_id', 'rank', 'metric_key'), left_on=['molecule_id', 'reference_ik14'], right_on=['molecule_id', 'metric_key'], how='left')
ranked.write_parquet(CASES / 'in_sample_reference_rank.parquet')
_n = ranked.height; _rr = ranked['rank'].fill_null(0).map_elements(lambda r: 1.0 / r if r else 0.0, return_dtype=pl.Float64)
print(json.dumps({'molecules': top25['molecule_id'].n_unique(), 'candidates': cand.height, 'reference_matched': _n,
                  'in_sample_top1': int((ranked['rank'] == 1).sum()), 'in_sample_mrr25': round(float(_rr.mean()), 4) if _n else None}))
shutil.copytree('/kaggle/working', DRIVE_RUN / 'kaggle_working', dirs_exist_ok=True, ignore=shutil.ignore_patterns('*.whl', 'pinned'))
print('opgeslagen:', DRIVE_RUN / 'kaggle_working')'''

CELL_E_MD = """## Colab-E — dev-casussen (fold-veilig, met labels) en casus-PDF's

Hetzelfde proces als de v2s/v2r-casus-PDF's:
1. `replay.py` speelt Stage 6–11 van de exacte Safe v3- en RiskOn-notebooks opnieuw af op het bevroren R3DEV-frame. Elke
   view wordt gescoord door het cv5-foldmodel dat zijn identiteit nooit zag.
2. `export_cases.py` verzamelt het bewijs per casus.
3. `build_v2_pdfs.py` maakt de PDF's: één per casus, plus het overzicht en de performancematrix.

De invoer staat in `CASMI26_colab/replay_bundle/replay_bundle.zip` (104 MB)."""

CELL_E = r'''# Colab-E: fold-safe dev-case replay -> case evidence -> case PDFs (same scripts as the v2s/v2r PDF set)
if RUN_DEV_CASES:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'reportlab', 'pypdf'], check=True)
    B = DRIVE_ROOT / 'replay_bundle' / 'replay_bundle.zip'; R = Path('/content/replay'); shutil.rmtree(R, ignore_errors=True)
    with zipfile.ZipFile(B) as zf:   # inputs, fold-safe L2 scores, exact notebooks, scripts, cv5 fold configs (node2 finalist_replay_20261209)
        zf.extractall(R)
    assert hashlib.sha256((R / 'nb/safe_db239bc9.ipynb').read_bytes()).hexdigest() == '%(safe)s'
    assert hashlib.sha256((R / 'nb/riskon_81655c48.ipynb').read_bytes()).hexdigest() == '%(riskon)s'
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(PINNED), str(PROJECT)]), POLARS_MAX_THREADS=str(os.cpu_count()))
    for tag, nb, sha in (('safe', 'safe_db239bc9.ipynb', '%(safe)s'), ('riskon', 'riskon_81655c48.ipynb', '%(riskon)s')):
        t0 = time.monotonic()
        p = subprocess.run([sys.executable, 'src/replay.py', '--notebook', f'nb/{nb}', '--expect-sha', sha, '--inputs', 'inputs',
                            '--l2', 'l2_all/l2tims_score.parquet', '--out', f'replay_{tag}'], cwd=R, env=env, capture_output=True, text=True)
        print(tag, 'rc', p.returncode, round(time.monotonic() - t0), 's'); print(p.stdout[-1500:]); assert p.returncode == 0, p.stderr[-3000:]
    ex = (R / 'src/export_cases.py').read_text(); _cv = "CV = Path('/media/knight2/claude-data/knight1/trackb_20261207/cv5')"
    assert ex.count(_cv) == 1; (R / 'src/export_cases_colab.py').write_text(ex.replace(_cv, "CV = Path('cv5')   # fold configs copied from node2 into the bundle"))
    p = subprocess.run([sys.executable, 'src/export_cases_colab.py', '--inputs', 'inputs', '--l2', 'l2_all', '--safe', 'replay_safe', '--riskon', 'replay_riskon',
                        '--cases', 'src/cases.json', '--out', 'export/cases_evidence.json'], cwd=R, env=env, capture_output=True, text=True)
    print(p.stdout[-800:]); assert p.returncode == 0, p.stderr[-3000:]
    src = (R / 'src/build_v2_pdfs.py').read_text()
    fonts = sorted(Path('/usr/share/fonts').rglob('DejaVuSans.ttf')); assert fonts, 'DejaVu fonts missing'
    for old, new in (("Path('/System/Library/Fonts/Supplemental')", repr(str(fonts[0].parent)).join(('Path(', ')'))),
                     ("'Arial Unicode.ttf'", "'DejaVuSans.ttf'"), ("'Arial Bold.ttf'", "'DejaVuSans-Bold.ttf'")):
        assert src.count(old) == 1, old; src = src.replace(old, new)
    (R / 'src/build_v2_pdfs_colab.py').write_text(src)
    p = subprocess.run([sys.executable, 'src/build_v2_pdfs_colab.py', '--evidence', 'export/cases_evidence.json', '--out-root', 'pdf'], cwd=R, env=env, capture_output=True, text=True)
    print(p.stdout[-1500:]); assert p.returncode == 0, p.stderr[-3000:]
    shutil.copytree(R / 'pdf', DRIVE_RUN / 'case_pdfs', dirs_exist_ok=True)
    shutil.copytree(R / 'export', DRIVE_RUN / 'case_evidence', dirs_exist_ok=True)
    print('casus-PDF\'s:', DRIVE_RUN / 'case_pdfs')'''


def code(src):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': src.splitlines(keepends=True)}


def md(src):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': src.splitlines(keepends=True)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--notebook', type=Path, required=True); ap.add_argument('--metadata', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args()
    raw = a.notebook.read_bytes(); assert hashlib.sha256(raw).hexdigest() == SAFE_SHA, 'not the submitted Safe v3 notebook'
    nb = json.loads(raw); meta = json.loads(a.metadata.read_text())
    cells = nb['cells']; assert len(cells) == 26
    src25 = ''.join(cells[25]['source']); assert src25.count(PANDAS_OLD) == 1
    cells[25] = dict(cells[25], source=src25.replace(PANDAS_OLD, PANDAS_NEW).splitlines(keepends=True), outputs=[], execution_count=None)
    for c in cells:
        if c['cell_type'] == 'code':
            c['outputs'] = []; c['execution_count'] = None
    fill = {'datasets': json.dumps(meta['dataset_sources']), 'kernels': json.dumps([k.split('/', 1)[1] for k in meta['kernel_sources']]),
            'safe': SAFE_SHA, 'riskon': RISKON_SHA}
    for k in ('dataset_sources', 'kernel_sources'):
        assert all(x.startswith('develuse/') for x in meta[k])
    fill['datasets'] = json.dumps([d.split('/', 1)[1] for d in meta['dataset_sources']])
    new = [md(INTRO), code(CELL_A), code(CELL_B % fill), code(CELL_C)] + cells + [md(CELL_D_MD), code(CELL_D), md(CELL_E_MD), code(CELL_E % fill)]
    for c in new:
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), 'cell', 'exec')
    nb['cells'] = new
    nb['metadata'] = {'accelerator': 'GPU', 'colab': {'gpuType': 'T4', 'provenance': [], 'machine_shape': 'hm'},
                      'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}, 'language_info': {'name': 'python'}}
    nb['nbformat'], nb['nbformat_minor'] = 4, 0
    a.out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({'source_sha256': SAFE_SHA, 'out': str(a.out), 'out_sha256': hashlib.sha256(a.out.read_bytes()).hexdigest(),
                      'cells': len(new), 'changed_safe_cells': [25], 'inputs': len(meta['dataset_sources']) + len(meta['kernel_sources']) + 1}))


if __name__ == '__main__':
    main()
