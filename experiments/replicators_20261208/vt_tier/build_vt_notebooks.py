#!/usr/bin/env python3
"""Builder of the private Kaggle CPU replicator notebooks for ishankarnick/casmi26-vt0 and casmi26-vtlp (prereg R3,
PREREG_REPLICAS.md, 08-12-2026). Claude, 08-12-2026.

  python build_vt_notebooks.py [--with-feat2]

Writes three push-ready folders next to this file:
  stageA_tier/   develuse/casmi26-rep-vt-tier   README steps 1-5, 11 + vt0 parity
  stageB_feat/   develuse/casmi26-rep-vt-feat   README step 6 (time-boxed, resumable)
  stageC_prior/  develuse/casmi26-rep-vt-prior  README steps 7-10 + vtlp parity
--with-feat2 adds stageB2_feat2/ (develuse/casmi26-rep-vt-feat2, continues step 6) and attaches it to stage C.

The author's scripts never run on this machine; the notebooks run them only inside Kaggle. The sha256 values below are
of the copy reviewed on 08-12 (dataset ishankarnick/casmi26-vt-training-code v3); a mismatch on Kaggle stops the run.
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = 'develuse'

EXPECTED_SHA = {
    'build_tier.py': 'c23777d612b9290b143fb54ef298c922d6243c2e1986269f59753281cce9600d',
    'export_pid.py': '5c7a9f0f1d8a6dfdcc37fa86ae00a9e5c67a4d3e1d6b21efedaa91b04dd2f0a0',
    'export_tier.py': '17047b8fb28f9bae2ae1fee2085cd28226292d2494ec2619202c6608c9171647',
    'gens.py': '0b76a1d6cbb1208dc068da968b920f1864bc47c5cf514f4d06207a93432af11d',
    'lp_feat.py': '2653d7e0f02ab4e86dcb61887d994400122f85554e6c7ffdf8bfd3968bc18305',
    'lprior.py': '18a4c667b827a1defe11c916cf684cdb79765adaf8a21eb5e2e4a722978c6b30',
    'make_e1.py': '64406ceaa637b78a9f1aa900587b5c42cfae32bfc14c0473e9caa5b018e33404',
    'merge_tier.py': '881cba93fd0737e1361a0037bfdeec6d63edba586372f481623bcd29a8ef34d0',
    'pool_cid.py': '8e52936cb1b135cfd955428a07d86fd390078dd2e87ac065d9d356bd3b332c9e',
    'pub.py': 'c24846caf8893355a1565a2afb2a38493e917642ff24706bc56145ad8ea8ea4c',
    'tf_logodds.py': 'd1a5282977a4e9968036224e0e39e02d7dcfe297adce5e46223e7cce88f1fc41',
    'tier_pc.py': '60ec9404411cbe8090559477813676709d7068ebdbab82bf3b5866f8d3dec0cd',
    'vt_core.py': '74914e9f78e37375efa52a71572715261b97d6aa6ff1f4ac8c2e904b58e541c4',
    'specbench_keys.parquet': 'e40ed16971a1af5be0907e99a2f35fd763b2cdc7d5e17be6c7ed6a6e530da63a',
    'README.md': '436c334daa3bafb94f24b26237bcadcb9880a544ed604a531fa047866daba3bc',
    'LICENSE': '8b01d7b931917c2ba7fd02a786e678e6453adb56c66224f127f0884de57109bf',
}

# Kaggle API on 08-12-2026 (current version, licence on the card). Kernel pushes mount the current version.
DATASETS_AT_PUSH = {
    'ishankarnick/casmi26-vt-training-code': dict(version=3, licence='MIT'),
    'dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets': dict(version=9, licence='CC BY-NC-SA 4.0 (mirror); mirrored originals: Other'),
    'dmitriigluzdov/casmi26-pubchem-popularity-prior': dict(version=13, licence='Other (specified in description)'),
    'dmitriigluzdov/casmi26-natural-product-panel-benchmark': dict(version=10, licence='Other (specified in description)'),
    'ishankarnick/casmi26-vt0': dict(version=1, licence='CC BY-NC-SA 4.0'),
    'ishankarnick/casmi26-vtpid': dict(version=1, licence='CC BY-NC-SA 4.0'),
    'ishankarnick/casmi26-vtlp': dict(version=2, licence='CC BY-NC-SA 4.0'),
}

PREREG_RULE = {
    'source': 'PREREG_REPLICAS.md section R3, written 08-12-2026 before any replica output; read once, reported as is',
    'vt0': 'set of structures (vt_smiles) identical; row count 47,702,392; >= 98.5 % of rows have the same parent and transform',
    'vtlp': 'Spearman rho(vt_lp_g1, rebuilt vs published) >= 0.999 and rho(vt_lp_e1) >= 0.99',
}

CODE_DS = 'ishankarnick/casmi26-vt-training-code'
MIRROR_DS = 'dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets'
PCP_DS = 'dmitriigluzdov/casmi26-pubchem-popularity-prior'
PANEL_DS = 'dmitriigluzdov/casmi26-natural-product-panel-benchmark'


def stages(with_feat2):
    feat_sources = [f'{OWNER}/casmi26-rep-vt-feat'] + ([f'{OWNER}/casmi26-rep-vt-feat2'] if with_feat2 else [])
    s = {
        'A': dict(folder='stageA_tier', slug=f'{OWNER}/casmi26-rep-vt-tier', title='CASMI26 Rep VT Tier',
                  datasets=[CODE_DS, MIRROR_DS, PCP_DS, 'ishankarnick/casmi26-vt0', 'ishankarnick/casmi26-vtpid'],
                  kernels=[], deadline_h=11.0),
        'B': dict(folder='stageB_feat', slug=f'{OWNER}/casmi26-rep-vt-feat', title='CASMI26 Rep VT Feat',
                  datasets=[CODE_DS, MIRROR_DS], kernels=[f'{OWNER}/casmi26-rep-vt-tier'], deadline_h=11.0),
        'C': dict(folder='stageC_prior', slug=f'{OWNER}/casmi26-rep-vt-prior', title='CASMI26 Rep VT Prior',
                  datasets=[CODE_DS, MIRROR_DS, PANEL_DS, 'ishankarnick/casmi26-vtlp'],
                  kernels=[f'{OWNER}/casmi26-rep-vt-tier'] + feat_sources, deadline_h=11.0),
    }
    if with_feat2:
        s['B2'] = dict(folder='stageB2_feat2', slug=f'{OWNER}/casmi26-rep-vt-feat2', title='CASMI26 Rep VT Feat2',
                       datasets=[CODE_DS, MIRROR_DS], kernels=[f'{OWNER}/casmi26-rep-vt-tier', f'{OWNER}/casmi26-rep-vt-feat'],
                       deadline_h=11.0)
    return s


# ----------------------------------------------------------------------------------------------------------------------
# Markdown
# ----------------------------------------------------------------------------------------------------------------------
MD_STAGE_ROLE = {
    'A': 'stage A of 3: tier build (README steps 1-5 and 11) and the vt0 parity read',
    'B': 'stage B of 3: structure features (README step 6)',
    'B2': 'stage B, continued: the rest of the structure features (README step 6)',
    'C': 'stage C of 3: the learned prior (README steps 7-10) and the vtlp parity read',
}

MD_INTRO = """# CASMI26 replicator: `casmi26-vt0` and `casmi26-vtlp` rebuilt with the author's code ({role})

**Purpose.** This notebook rebuilds two public datasets with their author's own published code and measures how close the rebuild comes to the published files:

- [`ishankarnick/casmi26-vt0`](https://www.kaggle.com/datasets/ishankarnick/casmi26-vt0) holds the 47.7 million virtual structures;
- [`ishankarnick/casmi26-vtlp`](https://www.kaggle.com/datasets/ishankarnick/casmi26-vtlp) holds the learned route prior.

**Credit.** All chemistry, feature and training code is by **ishankarnick**, in [`casmi26-vt-training-code`](https://www.kaggle.com/datasets/ishankarnick/casmi26-vt-training-code) (MIT, README of 2026-12-01). The transform set (`derive.py`) is by **ahmedberatozer**.

**What this notebook adds.** It does only three things, in its own cells:
1. lays out the folders the README asks for;
2. runs the author's scripts unchanged;
3. compares the result with the published files, using polars and numpy.

The notebook is private while the competition runs and becomes public afterwards. No competition submission is made from it.

| Stage | Notebook | README steps | Output |
|---|---|---|---|
| A | `develuse/casmi26-rep-vt-tier` | 1–5, 11, then the vt0 parity read | `vt0/vt_*.npy` (incl. `vt_pid.npy`), `rep/work/gold/tier0.parquet` |
| B | `develuse/casmi26-rep-vt-feat` (and `-feat2` if one session is not enough) | 6 | `rep/work/gold/lprior/desc_*.npy`, `fp_*.npy`, `pool_*.npy` |
| C | `develuse/casmi26-rep-vt-prior` | 7–10, then the vtlp parity read | `vtlp/vt_lp_g1.npy`, `vtlp/vt_lp_e1.npy` |

**Why three stages.** A Kaggle CPU session has 4 vCPUs, about 30 GB RAM and 12 hours. The author's logs, from an Apple Silicon Mac, give:
- step 2: 37 min on 10 cores;
- step 6: 94 min on 12 cores, about 68,000 core-seconds.

Step 6 alone therefore needs most of a 4-vCPU session.

Each stage reads the previous stage's output as a notebook input. When step 6 does not finish in one session, a second feature notebook picks up where it stopped. It relies on the script's own resume rule: a chunk whose `desc_XXX.npy` exists is skipped.
"""

MD_RULINGS = """## Why: host rulings
- [Discussion 748882](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/748882): shared weights and tables are allowed only when the code and the permitted data that produce them are available.
- [Discussion 756893](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/756893): code plus permitted data must regenerate such a table within a reasonable delta.
- [Discussion 762314](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/762314), Q6: `casmi26-vt0` and `casmi26-vtlp` were questioned as tables without a generator.
  - The author has since published the generator, `casmi26-vt-training-code`.
  - This notebook runs that generator on Kaggle, on the public inputs its README names, and reports the delta against the pre-registered rule below.
"""

MD_INPUTS = """## Inputs (public; versions as mounted on 2026-12-08)
| Input | Version | Licence (Kaggle card) | Files read | Stage |
|---|---|---|---|---|
| [ishankarnick/casmi26-vt-training-code](https://www.kaggle.com/datasets/ishankarnick/casmi26-vt-training-code) | 3 | MIT | 13 scripts, `specbench_keys.parquet` | A, B, C |
| [dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets](https://www.kaggle.com/datasets/dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets) | 9 | CC BY-NC-SA 4.0 for the mirror (note 1) | see note 2 | A, B, C |
| [dmitriigluzdov/casmi26-pubchem-popularity-prior](https://www.kaggle.com/datasets/dmitriigluzdov/casmi26-pubchem-popularity-prior) | 13 | Other (note 3) | `pc_ik14.npy`, `pc_cid.npy` | A |
| [dmitriigluzdov/casmi26-natural-product-panel-benchmark](https://www.kaggle.com/datasets/dmitriigluzdov/casmi26-natural-product-panel-benchmark) | 10 | Other (note 3) | `panel.parquet`, the 250 molecules kept out of training | C |
| RDKit Contrib `NP_Score` (`publicnp.model.gz`, ships with RDKit 2026.03.3) | – | RDKit (BSD-3-Clause) | natural-product likeness | B, C |
| [ishankarnick/casmi26-vt0](https://www.kaggle.com/datasets/ishankarnick/casmi26-vt0) | 1 | CC BY-NC-SA 4.0 | parity only | A |
| [ishankarnick/casmi26-vtpid](https://www.kaggle.com/datasets/ishankarnick/casmi26-vtpid) | 1 | CC BY-NC-SA 4.0 | parity only: published parent per row, the output of step 11 | A |
| [ishankarnick/casmi26-vtlp](https://www.kaggle.com/datasets/ishankarnick/casmi26-vtlp) | 2 | CC BY-NC-SA 4.0 | parity only | C |

**Notes**
1. The mirror holds byte-identical copies of [ahmedberatozer/casmi26-v2-pool](https://www.kaggle.com/datasets/ahmedberatozer/casmi26-v2-pool) and [ahmedberatozer/casmi26-v4b-models](https://www.kaggle.com/datasets/ahmedberatozer/casmi26-v4b-models).
   - The README reads these two through this mirror and states that the SHA-256 values match.
   - The originals' cards say "Other": non-commercial use with attribution; the competition-data components are CC BY-NC and COCONUT is CC BY 4.0 (see `SOURCE-LICENSES.md` in the mirror).
2. Files read from the mirror:
   - `casmi26-v2-pool/pool_meta.parquet` and `train_structs.parquet`, the 710,701 parents;
   - `casmi26-v4b-models/code/casmi/derive.py`, the transforms;
   - `rdkit-2026-3-3-wheel/*.whl`, which installs RDKit 2026.03.3.
3. "Other" here means the source licences apply: non-commercial use with attribution, per the dataset's `ATTRIBUTION.md`. The PubChem-derived arrays also carry PubChem's terms.

**Not attached.** The competition data is not attached, because no step reads it: its train structures enter through the pool files, as the README says. No step reads a spectrum or NIST data.
"""

MD_STEPS = """## Steps (author's README, 2026-12-01), as run here
| # | Command (author) | Output | Author's time | Stage |
|---|---|---|---|---|
| 1 | `python scripts/gold/pool_cid.py` | `pool_cid.parquet` | < 1 min | A |
| 2 | `python scripts/gold/build_tier.py --procs 10` → here `--procs 4` | parts, 48.5 M raw rows | 37 min, 10 cores | A |
| 3 | `python scripts/gold/merge_tier.py` | `tier0.parquet`, 47,954,533 structures | < 1 min | A |
| 4 | `tier_pc.py tier0`, then `export_tier.py tier0 OUT_DIR` | casmi26-vt0 files (47,702,392 rows) | minutes | A |
| 5 | `python scripts/gold/tf_logodds.py` | `tier0_tf_logodds.npy` | seconds | A |
| 6 | `lp_feat.py pool`, then `lp_feat.py full --procs 12` → here `--procs 4` | 52 descriptors + 1024-bit fingerprint per row | 94 min, 12 cores | B |
| 7 | `lprior.py prep` (after copying `specbench_keys.parquet` to `work/gold/specbench.parquet`) | `meta.npz` | minutes | C |
| 8 | `lprior.py gbm --tag g1` → here `--threads 4` | `model_g1.txt`, `score_g1.npy` | 13 min, 12 threads | C |
| 9 | `lprior.py mlp --tag m1`, `--tag m3 --seed 3`, `--tag m4 --seed 4` | `mlp_m*.pt`, `score_m*.npy` | ~4 min each (Apple MPS) | C |
| 10 | `python scripts/gold/make_e1.py OUT_DIR` | `vt_lp_e1.npy`, `vt_lp_g1.npy` | 1 min | C |
| 11 | `python scripts/gold/export_pid.py OUT_DIR VT0_DIR` | `vt_pid.npy` | 1 min | A |

### How the scripts are run
**Layout.** The folders follow the README:
- `rep/scripts/gold/` holds copies of the scripts;
- `rep/kaggle/vt/vt_core.py`;
- `rep/ext/<dataset>` holds symlinks to the mounted inputs. `ext/casmi26-v2-pool` points to the mirror's `casmi26-v2-pool/`, because `lprior.py prep` reads `train_structs.parquet` there;
- `rep/work/gold/` is the writable work folder.

**Provenance.** Before anything runs, the sha256 of every script is checked against the copy reviewed on 2026-12-08. A mismatch stops the notebook. The hashes are in `manifest.json`.

**Start method.** Each script runs as its own process: `python tools/mp_spawn_run.py scripts/gold/X.py ARGS`.
- The wrapper only sets the multiprocessing start method to *spawn* and then runs the script unchanged, as `__main__`, through `runpy`.
- Spawn is the macOS default the author ran under; `lp_feat.py` notes that its workers are spawned.
- Linux defaults to fork, and `lp_feat.py full` uses polars in the parent before forking workers, which can deadlock.

**Parallelism.**
- `--procs 4` in place of 10 or 12, and `lprior.py --threads 4` in place of 12, because the session has 4 vCPUs. LightGBM sums depend on the thread count.
- `merge_tier.py` has a hard-coded `Pool(10)`, which is left as is.

**Environment.**
- RDKit **2026.03.3** is the README's version and also the competition's metric pin. If the image lacks it, it is installed from the mirrored wheel with `--no-deps`.
- Every other package comes from the Kaggle image, unless a feature check fails. All versions are recorded in `manifest.json`.
- The MLPs train on CPU; the author trained them on Apple MPS.

**Housekeeping only.**
- The build parts `work/gold/tier0/part_*.parquet` are deleted after a successful merge, once their size has been recorded.
- Every step has a time budget inside the 12 h session; a step that would overrun is stopped and recorded.
- Step 6 keeps every finished chunk. Half-written files of an interrupted chunk are removed, so the next feature notebook recomputes that chunk.
- Symlinks are removed at the end, so the output holds only files made here.
"""

MD_GAPS = """## Known gaps (from the author's README) and what they mean here
- **MLP non-determinism.** The author trained the MLPs on Apple's MPS backend, which is not bit-reproducible. A retrain differs slightly, and this one runs on CPU.
- **Multi-route rows.** `merge_tier.py` keeps the first SMILES, parent and transform it meets for a structure with several routes, and that order is not fixed.
  - About 1.1 % of rows have several routes, so a rebuild can give those rows a different parent.
  - Rows of equal mass can come out in a different order.
  - `lprior.py prep` samples its 4,000,000 training negatives by row index with `numpy.random.default_rng(0)`. No step reads `lprior_split_keys.npz`. So a different row order gives a different training sample, and this notebook does not change that.
- **One-off scripts.** `tf_logodds.py`, `make_e1.py` and `export_pid.py` were one-off commands. The author wrote them up as scripts on 2026-12-01, from command history.
- **Edited files.**
  - `lp_feat.py` was edited after the feature run; the edit adds an optional output folder only.
  - `vt_core.py` is newer than the file of 2026-11-10; `lprior.py` only reads constants from it.
- **Not rerun by the author.** Steps 1–7 and the MLPs have not been rerun by the author since 2026-11-10.
- **Out of scope.** `vt_lp_j1.npy` in `casmi26-vtlp` is not produced by any README step, so it is not compared.
"""

MD_RULE = """## Pre-registered parity rule
Section R3 of `PREREG_REPLICAS.md`, written on 2026-12-08 before any replica output existed. The result is read once and reported as is, with no tuning.

**vt0**
- The set of structures (`vt_smiles`) is identical.
- The row count is **47,702,392**.
- At least **98.5 %** of rows have the same parent and transform. The README says about 1.1 % of rows have several routes, and their order is not fixed.

**vtlp**
- Spearman ρ of `vt_lp_g1`, rebuilt against published, is at least **0.999**.
- ρ of `vt_lp_e1` is at least **0.99**. The MLPs were trained on Apple MPS, which is not bit-reproducible.

**Outside these bounds** the result is reported as is.

### Operational definitions (fixed before the read; computed in our own polars/numpy cells)
**Matching rows.**
- Published and rebuilt rows are matched by their SMILES string (exact bytes).
- Each string is compared through two independent 64-bit polars hashes, with seeds 0 and 1.
- Repeated strings are matched as a multiset.

**Structure set identical.** Every published SMILES is matched and every rebuilt SMILES is matched.

**Same parent and transform.**
- The published files hold each row's parent (`vt_pid.npy`, from `casmi26-vtpid`) and the bitmask of transforms over all its routes (`vt_tfmask.npy`). They do not hold the first route's transform index.
- A row therefore counts when both `vt_pid` and `vt_tfmask` are equal on the matched pair.
- The denominator is the 47,702,392 published rows; an unmatched row counts as different.

**Spearman ρ.**
- Ties (the values are float16) get average ranks.
- It is computed over the matched rows, published against rebuilt values, using the row alignment that stage A wrote (`parity_align_pub2reb.npy`).
- Coverage is reported alongside.

**Reported but not gated (diagnostics).**
- Agreement per column: mass, `n_par`, PubChem flag, parent and transform mask, overall and separately for single-route and multi-route rows.
- Byte identity per file.
- InChIKey14 of the unmatched SMILES, computed the way `build_tier.py` does it. This counts how many unmatched SMILES on one side have the same InChIKey14 as an unmatched SMILES on the other side, i.e. the same structure with another SMILES kept by `merge_tier.py`.
"""

# ----------------------------------------------------------------------------------------------------------------------
# Code cells
# ----------------------------------------------------------------------------------------------------------------------
CELL_HELPERS = r'''# Helpers (our code). The author's scripts run only as subprocesses, through tools/mp_spawn_run.py.
import os, sys, json, time, glob, hashlib, shutil, subprocess, signal, re, platform, math
import importlib.metadata as md
from pathlib import Path
import psutil

T0 = time.time()
WK = Path('/kaggle/working'); ROOT = WK / 'rep'; LOGD = WK / 'logs'
for d in (ROOT, LOGD):
    d.mkdir(parents=True, exist_ok=True)
NPROC = str(min(4, os.cpu_count() or 4))
SPAWN = ROOT / 'tools' / 'mp_spawn_run.py'
ENV = dict(os.environ, PYTHONUNBUFFERED='1')


def utc(t=None):
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() if t is None else t))


def left_s():
    return DEADLINE_H * 3600 - (time.time() - T0)


MAN = dict(stage=STAGE, slug=SLUG, started_utc=utc(T0), deadline_h=DEADLINE_H, datasets_at_push=DATASETS_AT_PUSH,
           kernel_sources=KERNEL_SOURCES, prereg_rule=PREREG_RULE, steps=[], inputs={}, env={}, scripts={}, outputs={},
           notes=[], status='running')


def save_manifest():
    MAN['saved_utc'] = utc(); MAN['elapsed_s'] = round(time.time() - T0, 1)
    (WK / 'manifest.json').write_text(json.dumps(MAN, indent=1, default=str))


def sha256(p, bs=1 << 24):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(bs), b''):
            h.update(b)
    return h.hexdigest()


def find_input(name, marker, required=True):
    """Folder of an attached dataset or notebook output named `name` that contains `marker` (a relative path)."""
    for depth in range(4):
        for d in sorted(glob.glob('/kaggle/input/' + '*/' * depth + name)):
            if os.path.exists(os.path.join(d, marker)):
                return Path(d)
    for h in sorted(glob.glob(f'/kaggle/input/**/{marker}', recursive=True)):
        if f'/{name}/' in h:
            return Path(h[:-len(marker) - 1])
    if required:
        raise FileNotFoundError(f'input {name} (with {marker}) is not attached')
    return None


def record_input(key, path, hash_it=True):
    p = Path(path); MAN['inputs'][key] = dict(path=str(p), bytes=p.stat().st_size, sha256=sha256(p) if hash_it else None)


def tail(p, n=12):
    try:
        return Path(p).read_text(errors='replace').splitlines()[-n:]
    except Exception:
        return []


def tree_rss(pid):
    try:
        p = psutil.Process(pid); s = p.memory_info().rss
        for c in p.children(recursive=True):
            try:
                s += c.memory_info().rss
            except psutil.Error:
                pass
        return s
    except psutil.Error:
        return 0


def run_step(step, name, argv, reserve_s=900, max_s=None, outputs=()):
    """Run one author script unchanged (python tools/mp_spawn_run.py SCRIPT ARGS, cwd rep/) with a time budget."""
    rec = dict(step=step, name=name, cmd='python ' + ' '.join(map(str, argv)), start_utc=utc())
    if outputs and all((ROOT / o).exists() for o in outputs):
        rec['status'] = 'skipped_outputs_present'; MAN['steps'].append(rec); save_manifest(); print(name, rec['status']); return rec
    budget = left_s() - reserve_s
    if max_s:
        budget = min(budget, max_s)
    rec['budget_s'] = round(budget)
    if budget < 120:
        rec['status'] = 'skipped_no_time'; MAN['steps'].append(rec); save_manifest(); print(name, rec['status']); return rec
    log = LOGD / f'{name}.log'; t = time.time(); last = t; peak = 0; minav = psutil.virtual_memory().available
    print(f'[{utc()}] start {name}: {rec["cmd"]} (budget {budget / 3600:.2f} h)', flush=True)
    with open(log, 'w') as lf:
        p = subprocess.Popen([sys.executable, str(SPAWN), *map(str, argv)], cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT,
                             env=ENV, start_new_session=True)
        while True:
            try:
                rc = p.wait(timeout=5); break
            except subprocess.TimeoutExpired:
                pass
            peak = max(peak, tree_rss(p.pid)); minav = min(minav, psutil.virtual_memory().available)
            if time.time() - last > 600:
                last = time.time(); tl = tail(log, 1)
                print(f'[{utc()}] {name} {(last - t) / 60:.0f} min, peak rss {peak / 1e9:.1f} GB, min avail {minav / 1e9:.1f} GB | '
                      f'{tl[0][:160] if tl else ""}', flush=True)
            if time.time() - t > budget:
                for sig in (signal.SIGTERM, signal.SIGKILL):
                    try:
                        os.killpg(p.pid, sig)
                    except (ProcessLookupError, PermissionError):     # group already gone / only a zombie left
                        pass
                    time.sleep(15)
                p.wait(); rc = 'timeout'; break
    rec.update(rc=rc, seconds=round(time.time() - t, 1), peak_rss_gb=round(peak / 1e9, 2), min_avail_gb=round(minav / 1e9, 2),
               end_utc=utc(), log_tail=tail(log),
               working_gb=round(sum(f.stat().st_size for f in WK.rglob('*') if f.is_file() and not f.is_symlink()) / 1e9, 2))
    rec['status'] = 'ok' if rc == 0 else ('timeout' if rc == 'timeout' else 'failed')
    MAN['steps'].append(rec); save_manifest()
    print(json.dumps({k: rec[k] for k in ('step', 'name', 'status', 'rc', 'seconds', 'peak_rss_gb', 'min_avail_gb', 'working_gb')}), flush=True)
    print('\n'.join(rec['log_tail']), flush=True)
    return rec


def ok(*names):
    return all(any(s['name'] == n and s['status'] in ('ok', 'skipped_outputs_present') for s in MAN['steps']) for n in names)


save_manifest()
print('stage', STAGE, SLUG, 'cpus', os.cpu_count(), 'procs', NPROC, 'ram GB', round(psutil.virtual_memory().total / 1e9, 1))
'''

SPAWN_SRC = '''"""Run an author script with the multiprocessing start method set to 'spawn' (the macOS default the author ran
under). The script itself runs unchanged, as __main__, through runpy.  Usage: python mp_spawn_run.py SCRIPT [ARGS...]"""
import multiprocessing as mp, os, runpy, sys
mp.set_start_method('spawn', force=True)
script = sys.argv[1]
sys.argv = sys.argv[1:]
sys.path[0] = os.path.dirname(os.path.realpath(script))
runpy.run_path(script, run_name='__main__')
'''

CELL_PREFLIGHT = r'''# Preflight (fail fast): inputs, RDKit 2026.03.3, polars features, NP_Score model, other packages.
print('/kaggle/input:', sorted(os.listdir('/kaggle/input')))
for d in sorted(glob.glob('/kaggle/input/*/*'))[:40]:
    print('  ', d)
CODE = find_input('casmi26-vt-training-code', 'lprior.py')
MIRROR = find_input('casmi26-attributed-v4g-reproduction-assets', 'casmi26-v2-pool/pool_meta.parquet')
env = MAN['env']
env.update(python=sys.version.split()[0], platform=platform.platform(), cpu_count=os.cpu_count(),
           mem_total_gb=round(psutil.virtual_memory().total / 1e9, 1), disk_free_working_gb=round(shutil.disk_usage('/kaggle/working').free / 1e9, 1))


def ver(p):
    try:
        return md.version(p)
    except md.PackageNotFoundError:
        return None


def pyrun(code, timeout=900):
    """-> rc, last stdout line, stdout+stderr tail"""
    r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=timeout)
    lines = r.stdout.strip().splitlines()
    return r.returncode, (lines[-1] if lines else ''), (r.stdout + r.stderr).strip()[-1500:]


# RDKit: the README environment and the competition metric pin 2026.03.3. Never imported in this process before install.
env['rdkit_before'] = ver('rdkit')
if env['rdkit_before'] != '2026.3.3':
    tag = f'cp{sys.version_info[0]}{sys.version_info[1]}'
    whl = sorted(glob.glob(str(MIRROR / 'rdkit-2026-3-3-wheel' / f'rdkit-2026.3.3-{tag}-{tag}-*.whl')))
    if whl:
        env['rdkit_install'] = dict(source='mirror wheel', file=os.path.basename(whl[0]), sha256=sha256(whl[0]))
        cmd = [sys.executable, '-m', 'pip', 'install', '-q', '--no-deps', '--force-reinstall', whl[0]]
    else:
        env['rdkit_install'] = dict(source='PyPI', spec='rdkit==2026.3.3')
        cmd = [sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.3.3']
    r = subprocess.run(cmd, capture_output=True, text=True)
    env['rdkit_install'].update(rc=r.returncode, log=(r.stdout + r.stderr)[-1500:])
NPS_CHECK = ("import os, json, rdkit; from rdkit import RDConfig; p = os.path.join(RDConfig.RDContribDir, 'NP_Score', 'publicnp.model.gz'); "
             "print(json.dumps([rdkit.__version__, p, os.path.exists(p)]))")
rc, last, out = pyrun(NPS_CHECK); print(out)
info = json.loads(last) if rc == 0 else [None, '', False]
env['rdkit'] = info[0]
if env['rdkit'] != '2026.03.3':
    save_manifest(); raise RuntimeError(f'RDKit 2026.03.3 not available: {out[-500:]}')
nps_path = Path(info[1])
if not info[2]:
    # pip wheels may lack Contrib: fetch the same file from the RDKit release tag (record source and hash)
    url = 'https://raw.githubusercontent.com/rdkit/rdkit/Release_2026_03_3/Contrib/NP_Score/publicnp.model.gz'
    try:
        import urllib.request
        nps_path.parent.mkdir(parents=True, exist_ok=True); urllib.request.urlretrieve(url, nps_path)
        env['np_score_model_source'] = url
    except Exception as e:
        env['np_score_model_error'] = repr(e)
else:
    env['np_score_model_source'] = 'RDKit wheel Contrib'
env['np_score_model_sha256'] = sha256(nps_path) if nps_path.exists() else None

POLARS_CHECK = ("import polars as pl; d = pl.LazyFrame({'k': ['a', 'a', 'b'], 'm': ['1', '2', 'f']}).with_columns(pl.col('m').str.to_integer(base=16))"
                ".group_by('k').agg(pl.col('m').bitwise_or()).sort('k').collect(engine='streaming'); assert d['m'].to_list() == [3, 15], d; print(pl.__version__)")
rc, last, out = pyrun(POLARS_CHECK)
env['polars_check_first'] = dict(rc=rc, out=out[-400:])
if rc != 0:
    r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars==1.44.2'], capture_output=True, text=True)
    env['polars_install'] = dict(spec='polars==1.44.2 (README environment)', rc=r.returncode, log=(r.stdout + r.stderr)[-800:])
    rc, last, out = pyrun(POLARS_CHECK)
env['polars_ok'] = rc == 0; env['polars_check'] = out[-200:]

VERS = ("import json, importlib\nv = {}\nfor m in ('numpy', 'pandas', 'pyarrow', 'polars', 'lightgbm', 'torch', 'sklearn', 'psutil', 'rdkit'):\n"
        "    try:\n        v[m] = importlib.import_module(m).__version__\n    except Exception as e:\n        v[m] = 'ERROR ' + repr(e)[:120]\nprint(json.dumps(v))")
rc, last, out = pyrun(VERS)
env['versions'] = json.loads(last) if rc == 0 else out[-800:]
need = {'A': ['numpy', 'pandas', 'pyarrow', 'polars', 'rdkit'], 'B': ['numpy', 'polars', 'rdkit'], 'B2': ['numpy', 'polars', 'rdkit'],
        'C': ['numpy', 'polars', 'rdkit', 'lightgbm', 'torch', 'sklearn']}[STAGE]
bad = [m for m in need if not isinstance(env['versions'], dict) or str(env['versions'].get(m, 'ERROR')).startswith('ERROR')]
if not env['polars_ok']:
    bad.append('polars features (str.to_integer base 16, bitwise_or agg, collect(engine=streaming))')
if STAGE != 'A' and not env['np_score_model_sha256']:
    bad.append('NP_Score publicnp.model.gz')
env['later_stage_ready'] = dict(np_score=bool(env['np_score_model_sha256']),
                                lightgbm_torch_sklearn=isinstance(env['versions'], dict) and not any(str(env['versions'].get(m, 'ERROR')).startswith('ERROR') for m in ('lightgbm', 'torch', 'sklearn')))
save_manifest()
print(json.dumps(env, indent=1, default=str)[:4000])
if bad:
    raise RuntimeError(f'preflight failed: {bad}')
'''

CELL_LAYOUT = r'''# Layout of the README (scripts/gold, kaggle/vt, ext/<dataset>, work/gold) + provenance check of the author's code.
GOLD = ['pool_cid.py', 'build_tier.py', 'merge_tier.py', 'tier_pc.py', 'export_tier.py', 'tf_logodds.py', 'gens.py', 'pub.py',
        'lp_feat.py', 'lprior.py', 'make_e1.py', 'export_pid.py']
for sub in ('scripts/gold', 'kaggle/vt', 'ext', 'work/gold', 'tools'):
    (ROOT / sub).mkdir(parents=True, exist_ok=True)
mismatch = {}
for f, h in EXPECTED_SHA.items():
    got = sha256(CODE / f); MAN['scripts'][f] = got
    if got != h:
        mismatch[f] = got
if mismatch:
    save_manifest(); raise RuntimeError(f'author code differs from the reviewed copy (dataset updated?): {mismatch}')
for f in GOLD:
    shutil.copy2(CODE / f, ROOT / 'scripts' / 'gold' / f)
shutil.copy2(CODE / 'vt_core.py', ROOT / 'kaggle' / 'vt' / 'vt_core.py')
SPAWN.write_text(SPAWN_SRC)
MAN['scripts']['tools/mp_spawn_run.py (ours)'] = sha256(SPAWN)


def link(rel, target):
    l = ROOT / rel
    if l.is_symlink() or l.exists():
        l.unlink()
    l.symlink_to(target, target_is_directory=True)
    return l


link('ext/casmi26-attributed-v4g-reproduction-assets', MIRROR)
link('ext/casmi26-v2-pool', MIRROR / 'casmi26-v2-pool')          # lprior.py prep reads ext/casmi26-v2-pool/train_structs.parquet
record_input('derive.py', MIRROR / 'casmi26-v4b-models/code/casmi/derive.py')
record_input('pool_meta.parquet', MIRROR / 'casmi26-v2-pool/pool_meta.parquet')
PCP = find_input('casmi26-pubchem-popularity-prior', 'pc_ik14.npy', required=(STAGE == 'A'))
if PCP:
    link('ext/casmi26-pubchem-popularity-prior', PCP)
    if STAGE == 'A':
        record_input('pc_ik14.npy', PCP / 'pc_ik14.npy'); record_input('pc_cid.npy', PCP / 'pc_cid.npy')
PANEL = find_input('casmi26-natural-product-panel-benchmark', 'panel.parquet', required=(STAGE == 'C'))
if PANEL:
    link('ext/casmi26-natural-product-panel-benchmark', PANEL)
    if STAGE == 'C':
        record_input('panel.parquet', PANEL / 'panel.parquet'); record_input('train_structs.parquet', MIRROR / 'casmi26-v2-pool/train_structs.parquet')


def link_stage_outputs(slug):
    """Symlink every file of an earlier stage's rep/work/gold into ours (files we already have are kept)."""
    name = slug.split('/')[-1]; src = find_input(name, 'manifest.json'); base = src / 'rep' / 'work' / 'gold'; n = 0
    for dp, dn, fn in os.walk(base):
        for f in fn:
            p = Path(dp) / f; dst = ROOT / 'work' / 'gold' / p.relative_to(base)
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists() and not dst.is_symlink():
                dst.symlink_to(p); n += 1
    prev = json.loads((src / 'manifest.json').read_text())
    MAN['inputs'][slug] = dict(path=str(src), linked_files=n, stage=prev.get('stage'), status=prev.get('status'), saved_utc=prev.get('saved_utc'))
    print('linked', n, 'files from', slug, 'stage', prev.get('stage'), prev.get('status'))
    return src


PREV = {s: link_stage_outputs(s) for s in KERNEL_SOURCES}
save_manifest()
print(json.dumps(MAN['scripts'], indent=1))
'''

# --- stage A -----------------------------------------------------------------------------------------------------------
A_STEPS = [
    ('md', '### Step 1: pool with PubChem CIDs (`pool_cid.py`)'),
    ('code', "run_step(1, 'pool_cid', ['scripts/gold/pool_cid.py'])"),
    ('md', '### Step 2: every single-step derivative of every pool structure (`build_tier.py`)\nAuthor: 37 min on 10 cores, 48,521,872 raw rows. Here `--procs 4`; 1.5 h of the session are kept back for steps 3–5, 11 and the parity read.'),
    ('code', "if ok('pool_cid'):\n    run_step(2, 'build_tier', ['scripts/gold/build_tier.py', '--procs', NPROC], reserve_s=5400)"),
    ('md', '### Step 3: merge, deduplicate on InChIKey14, sort by mass (`merge_tier.py`)\nAuthor: 47,954,533 structures. The parts are deleted after a successful merge (their size is recorded).'),
    ('code', "if ok('build_tier'):\n    r = run_step(3, 'merge_tier', ['scripts/gold/merge_tier.py'], reserve_s=2400)\n"
             "    parts = sorted((ROOT / 'work/gold/tier0').glob('part_*.parquet'))\n"
             "    MAN['tier0_parts'] = dict(n=len(parts), bytes=sum(p.stat().st_size for p in parts))\n"
             "    if r['status'] == 'ok':\n        shutil.rmtree(ROOT / 'work/gold/tier0'); MAN['notes'].append('tier0 build parts deleted after the merge (intermediate files)')\n"
             "    save_manifest(); print(MAN['tier0_parts'])"),
    ('md', '### Step 4: PubChem flag (`tier_pc.py tier0`) and export of the casmi26-vt0 files (`export_tier.py tier0 /kaggle/working/vt0`)'),
    ('code', "if ok('merge_tier'):\n    run_step('4a', 'tier_pc', ['scripts/gold/tier_pc.py', 'tier0'], reserve_s=2000)\n"
             "if ok('tier_pc'):\n    (WK / 'vt0').mkdir(exist_ok=True)\n"
             "    run_step('4b', 'export_tier', ['scripts/gold/export_tier.py', 'tier0', str(WK / 'vt0')], reserve_s=2000)"),
    ('md', '### Step 5: transform log-odds (`tf_logodds.py`)'),
    ('code', "if ok('merge_tier'):\n    run_step(5, 'tf_logodds', ['scripts/gold/tf_logodds.py'], reserve_s=1800)"),
    ('md', '### Step 11: parent pid per published row (`export_pid.py /kaggle/working/vt0 /kaggle/working/vt0`)'),
    ('code', "if ok('export_tier'):\n    run_step(11, 'export_pid', ['scripts/gold/export_pid.py', str(WK / 'vt0'), str(WK / 'vt0')], reserve_s=1800)"),
]

CELL_PARITY_VT0 = r'''# vt0 parity read (our code: numpy + polars + pyarrow; RDKit only for the InChIKey14 diagnostic). Read once.
import numpy as np, polars as pl, pyarrow as pa
PAR = dict(rule=PREREG_RULE, stage='A', computed_utc=None, vt0={})


def vt_strings(d):
    off = np.load(d / 'vt_off.npy', mmap_mode='r'); buf = np.load(d / 'vt_smiles.npy', mmap_mode='r'); n = len(off) - 1
    return n, pl.from_arrow(pa.LargeStringArray.from_buffers(n, pa.py_buffer(off.view(np.int64)), pa.py_buffer(buf)))


def vt_hashes(d):
    n, s = vt_strings(d)
    h0 = s.hash(seed=0).to_numpy(); h1 = s.hash(seed=1).to_numpy(); del s
    return n, h0, h1


def align_rows(a0, a1, b0, b1):
    """Multiset match of (h0, h1) pairs -> (ip, ir) index pairs, plus duplicate counts per side."""
    def frame(h0, h1, col):
        return pl.DataFrame({'h0': h0, 'h1': h1, col: np.arange(len(h0), dtype=np.int32)}).with_columns(
            k=pl.int_range(pl.len(), dtype=pl.Int32).over(['h0', 'h1']))
    dp = frame(a0, a1, 'ip'); dr = frame(b0, b1, 'ir')
    dups = (int((dp['k'] > 0).sum()), int((dr['k'] > 0).sum()))
    j = dp.join(dr, on=['h0', 'h1', 'k'], how='inner').select('ip', 'ir')
    return j['ip'].to_numpy(), j['ir'].to_numpy(), dups


def smiles_at(d, idx):
    off = np.load(d / 'vt_off.npy', mmap_mode='r'); buf = np.load(d / 'vt_smiles.npy', mmap_mode='r')
    return [bytes(buf[int(off[i]):int(off[i + 1])]).decode() for i in idx]


def frac(x):
    return float(np.mean(x)) if len(x) else None


def vt0_parity(PUB, PID, REB, cap=100_000):
    v = PAR['vt0']; t = time.time()
    n_pub, a0, a1 = vt_hashes(PUB); n_reb, b0, b1 = vt_hashes(REB)
    ip, ir, dups = align_rows(a0, a1, b0, b1); del a0, a1, b0, b1
    matched = len(ip)
    v.update(n_published=n_pub, n_rebuilt=n_reb, matched=matched, only_published=n_pub - matched, only_rebuilt=n_reb - matched,
             duplicate_smiles_published=dups[0], duplicate_smiles_rebuilt=dups[1])
    align = np.full(n_pub, -1, np.int32); align[ip] = ir
    np.save(WK / 'parity_align_pub2reb.npy', align)
    pid_p = np.load(PID / 'vt_pid.npy'); pid_r = np.load(REB / 'vt_pid.npy')
    assert len(pid_p) == n_pub and len(pid_r) == n_reb
    tf_p = np.load(PUB / 'vt_tfmask.npy'); tf_r = np.load(REB / 'vt_tfmask.npy')
    same_pid = pid_p[ip] == pid_r[ir]; same_tf = tf_p[ip] == tf_r[ir]; same = same_pid & same_tf
    np_p = np.load(PUB / 'vt_npar.npy'); multi = np_p[ip] > 1
    v.update(same_parent_and_transform=int(same.sum()), frac_same_parent_and_transform=float(same.sum() / n_pub),
             diag=dict(frac_same_pid=float(same_pid.sum() / n_pub), frac_same_tfmask=float(same_tf.sum() / n_pub),
                       frac_same_mass=frac(np.load(PUB / 'vt_mass.npy')[ip] == np.load(REB / 'vt_mass.npy')[ir]),
                       frac_same_npar=frac(np_p[ip] == np.load(REB / 'vt_npar.npy')[ir]),
                       frac_same_pc=frac(np.load(PUB / 'vt_pc.npy')[ip] == np.load(REB / 'vt_pc.npy')[ir]),
                       matched_multi_route_rows=int(multi.sum()), frac_multi_route_rows=float(multi.sum() / max(matched, 1)),
                       frac_same_pid_single_route=frac(same_pid[~multi]), frac_same_pid_multi_route=frac(same_pid[multi]),
                       frac_same_pid_tf_single_route=frac(same[~multi]), frac_same_pid_tf_multi_route=frac(same[multi]),
                       rows_in_same_order=int((ip == ir).sum())))
    del same_pid, same_tf, same, multi, pid_p, pid_r, tf_p, tf_r, np_p
    # byte identity per file
    v['byte_identical'] = {}
    for f in ('vt_mass.npy', 'vt_off.npy', 'vt_smiles.npy', 'vt_npar.npy', 'vt_tfmask.npy', 'vt_pc.npy', 'vt_tf_names.json'):
        v['byte_identical'][f] = sha256(PUB / f) == sha256(REB / f)
    v['byte_identical']['vt_pid.npy'] = sha256(PID / 'vt_pid.npy') == sha256(REB / 'vt_pid.npy')
    # InChIKey14 diagnostic of unmatched SMILES (same structure, other SMILES kept?)
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')

    def ik14(s):
        m = Chem.MolFromSmiles(s)
        if m is None:
            return ''
        try:
            Chem.RemoveStereochemistry(m); return Chem.MolToInchiKey(m)[:14]
        except Exception:
            return ''
    rng = np.random.default_rng(0)
    mp_ = np.ones(n_pub, bool); mp_[ip] = False; up = np.flatnonzero(mp_)
    mr_ = np.ones(n_reb, bool); mr_[ir] = False; ur = np.flatnonzero(mr_)
    sp = np.sort(rng.choice(up, min(cap, len(up)), replace=False)) if len(up) else up
    sr = np.sort(rng.choice(ur, min(cap, len(ur)), replace=False)) if len(ur) else ur
    kp = [ik14(s) for s in smiles_at(PUB, sp)]; kr = [ik14(s) for s in smiles_at(REB, sr)]
    setr = set(kr) - {''}; setp = set(kp) - {''}
    v['unmatched_ik14_diag'] = dict(checked_published=len(sp), checked_rebuilt=len(sr), complete=bool(len(sp) == len(up) and len(sr) == len(ur)),
                                   published_with_rebuilt_key=int(sum(k in setr for k in kp)), rebuilt_with_published_key=int(sum(k in setp for k in kr)),
                                   examples=[dict(published=a, ik14=k) for a, k in zip(smiles_at(PUB, sp[:5]), kp[:5])])
    v['criteria'] = {'vt0_structure_set_identical': bool(matched == n_pub == n_reb),
                     'vt0_row_count_47702392': bool(n_reb == 47_702_392),
                     'vt0_same_parent_and_transform_ge_0.985': bool(v['frac_same_parent_and_transform'] >= 0.985)}
    v['pass'] = all(v['criteria'].values()); v['seconds'] = round(time.time() - t, 1)
    return v


if ok('export_tier', 'export_pid'):
    try:
        res = vt0_parity(find_input('casmi26-vt0', 'vt_smiles.npy'), find_input('casmi26-vtpid', 'vt_pid.npy'), WK / 'vt0')
    except Exception as e:
        import traceback; PAR['vt0']['error'] = traceback.format_exc()[-3000:]
else:
    PAR['vt0']['error'] = 'not computed: export_tier/export_pid did not finish'
PAR['computed_utc'] = utc(); MAN['parity'] = PAR
(WK / 'parity_vt.json').write_text(json.dumps(PAR, indent=1, default=str)); save_manifest()
print(json.dumps(PAR['vt0'], indent=1, default=str)[:6000])
'''

CELL_A_PROBE = r'''# Timing probe for stage B (author's read-only command `lp_feat.py time`: 3000 rows, one process). Not a README step.
if ok('merge_tier'):
    r = run_step('6-probe', 'lp_feat_time', ['scripts/gold/lp_feat.py', 'time'], reserve_s=900, max_s=1800)
    m = re.search(r'([0-9.]+) ms/row', '\n'.join(r.get('log_tail', [])))
    if m:
        ms = float(m.group(1)); MAN['step6_estimate'] = dict(ms_per_row_one_proc=ms, rows=47_954_533,
                                                             hours_at_4_procs_linear=round(ms * 47_954_533 / 4 / 3.6e6, 2))
        save_manifest(); print(MAN['step6_estimate'])
'''

# --- stage B -----------------------------------------------------------------------------------------------------------
B_STEPS = [
    ('md', '### Step 6a: features of the pool structures (`lp_feat.py pool --procs 4`)\nSkipped when an earlier feature notebook already made `pool_desc.npy` and `pool_fp.npy`.'),
    ('code', "run_step('6a', 'lp_feat_pool', ['scripts/gold/lp_feat.py', 'pool', '--procs', NPROC], reserve_s=2400,\n"
             "         outputs=['work/gold/lprior/pool_desc.npy', 'work/gold/lprior/pool_fp.npy'])"),
    ('md', '### Step 6b: features of all tier rows (`lp_feat.py full --procs 4`), time-boxed\n'
           'The script works in chunks of 500,000 rows and skips every chunk whose `desc_XXX.npy` exists (its own resume rule; chunks from an earlier feature notebook are linked in).\n'
           'If the session budget runs out, the script is stopped, finished chunks are kept and the half-written files of the interrupted chunk (`fp_XXX.npy` without `desc_XXX.npy`, `desc_XXX.tmp.npy`) are removed; a continuation notebook does the rest.'),
    ('code', r'''import polars as pl
n_rows = pl.scan_parquet(ROOT / 'work/gold/tier0.parquet').select(pl.len()).collect().item()
n_chunks = (n_rows + 500_000 - 1) // 500_000
L = ROOT / 'work/gold/lprior'
before = sorted(int(p.name[5:8]) for p in L.glob('desc_???.npy'))
if ok('lp_feat_pool'):
    run_step('6b', 'lp_feat_full', ['scripts/gold/lp_feat.py', 'full', '--procs', NPROC], reserve_s=2400)
removed = []
for p in L.glob('desc_*.tmp.npy'):
    p.unlink(); removed.append(p.name)
for p in L.glob('fp_???.npy'):
    if not p.is_symlink() and not (L / f'desc_{p.name[3:6]}.npy').exists():
        p.unlink(); removed.append(p.name)
have = sorted(int(p.name[5:8]) for p in L.glob('desc_???.npy') if (L / f'fp_{p.name[5:8]}.npy').exists())
new = sorted(int(p.name[5:8]) for p in L.glob('desc_???.npy') if not p.is_symlink())
MAN['step6'] = dict(tier_rows=n_rows, chunks_total=n_chunks, chunks_before=len(before), chunks_new=len(new), new_chunk_ids=new,
                    chunks_present=len(have), missing=[i for i in range(n_chunks) if i not in set(have)], removed_partial=removed,
                    complete=len(have) == n_chunks)
save_manifest(); print(json.dumps(MAN['step6'], default=str)[:2000])'''),
]

# --- stage C -----------------------------------------------------------------------------------------------------------
C_STEPS = [
    ('md', '### Before step 7: all feature chunks present; copy `specbench_keys.parquet` to `work/gold/specbench.parquet` (README)'),
    ('code', r'''import polars as pl
L = ROOT / 'work/gold/lprior'
n_rows = pl.scan_parquet(ROOT / 'work/gold/tier0.parquet').select(pl.len()).collect().item(); n_chunks = (n_rows + 500_000 - 1) // 500_000
missing = [i for i in range(n_chunks) if not ((L / f'desc_{i:03d}.npy').exists() and (L / f'fp_{i:03d}.npy').exists())]
FEAT_OK = not missing and (L / 'pool_desc.npy').exists() and (L / 'pool_fp.npy').exists()
MAN['features'] = dict(tier_rows=n_rows, chunks=n_chunks, missing=missing, pool=(L / 'pool_desc.npy').exists(), ok=FEAT_OK)
shutil.copy2(CODE / 'specbench_keys.parquet', ROOT / 'work/gold/specbench.parquet')
save_manifest(); print(MAN['features'])'''),
    ('md', '### Step 7: hold-out sets and training sample (`lprior.py prep`)'),
    ('code', "if FEAT_OK:\n    run_step(7, 'lprior_prep', ['scripts/gold/lprior.py', 'prep'], reserve_s=1800, outputs=['work/gold/lprior/meta.npz'])"),
    ('md', '### Step 8: LightGBM prior g1 (`lprior.py gbm --tag g1 --threads 4`)\nAuthor: validation AUC 0.9754 after 1500 rounds, early stopping not triggered.'),
    ('code', "if ok('lprior_prep'):\n    run_step(8, 'lprior_gbm_g1', ['scripts/gold/lprior.py', 'gbm', '--tag', 'g1', '--threads', NPROC], reserve_s=1800,\n"
             "             outputs=['work/gold/lprior/model_g1.txt', 'work/gold/lprior/score_g1.npy'])"),
    ('md', '### Step 9: MLP priors m1, m3, m4 (`lprior.py mlp --tag m1`, `--tag m3 --seed 3`, `--tag m4 --seed 4`), on CPU\nAuthor (Apple MPS): validation AUC 0.9795, 0.9790, 0.9794.'),
    ('code', "for tag, seed in (('m1', None), ('m3', '3'), ('m4', '4')):\n    if ok('lprior_prep'):\n"
             "        run_step(9, f'lprior_mlp_{tag}', ['scripts/gold/lprior.py', 'mlp', '--tag', tag] + (['--seed', seed] if seed else []), reserve_s=1500,\n"
             "                 outputs=[f'work/gold/lprior/mlp_{tag}.pt', f'work/gold/lprior/score_{tag}.npy'])"),
    ('md', '### Step 10: ensemble e1 and the casmi26-vtlp files (`make_e1.py /kaggle/working/vtlp`)'),
    ('code', "if ok('lprior_gbm_g1', 'lprior_mlp_m1', 'lprior_mlp_m3', 'lprior_mlp_m4'):\n    (WK / 'vtlp').mkdir(exist_ok=True)\n"
             "    run_step(10, 'make_e1', ['scripts/gold/make_e1.py', str(WK / 'vtlp')], reserve_s=1200)"),
]

CELL_PARITY_VTLP = r'''# vtlp parity read (our code: numpy + polars). Rows aligned with stage A's parity_align_pub2reb.npy. Read once.
import numpy as np, polars as pl
A = PREV[KERNEL_SOURCES[0]]
PAR = json.loads((A / 'parity_vt.json').read_text()) if (A / 'parity_vt.json').exists() else dict(rule=PREREG_RULE, vt0={'error': 'stage A parity file missing'})
PAR['stage'] = 'C'; PAR['vtlp'] = {}


def spearman(x, y):
    rx = pl.Series(x).rank('average').to_numpy(); ry = pl.Series(y).rank('average').to_numpy()
    return float(np.corrcoef(rx, ry)[0, 1])


def vtlp_parity(PUBLP, REBLP, align):
    v = PAR['vtlp']; m = align >= 0; n_pub = len(align); t = time.time()
    v['coverage'] = float(m.sum() / n_pub); v['matched'] = int(m.sum())
    for name, thr in (('vt_lp_g1', 0.999), ('vt_lp_e1', 0.99)):
        pub = np.load(PUBLP / f'{name}.npy'); reb = np.load(REBLP / f'{name}.npy')
        assert len(pub) == n_pub, (name, len(pub), n_pub)
        x = pub[m].astype(np.float64); y = reb[align[m]].astype(np.float64); fin = np.isfinite(x) & np.isfinite(y)
        x, y = x[fin], y[fin]
        rho = spearman(x, y)
        v[name] = dict(spearman=rho, threshold=thr, n=int(len(x)), non_finite_dropped=int((~fin).sum()), n_rebuilt=int(len(reb)),
                       pearson=float(np.corrcoef(x, y)[0, 1]), mean_abs_diff=float(np.mean(np.abs(x - y))),
                       frac_equal_float16=float(np.mean(x == y)), byte_identical=sha256(PUBLP / f'{name}.npy') == sha256(REBLP / f'{name}.npy'))
    v['criteria'] = {'vtlp_g1_spearman_ge_0.999': bool(v['vt_lp_g1']['spearman'] >= 0.999),
                     'vtlp_e1_spearman_ge_0.99': bool(v['vt_lp_e1']['spearman'] >= 0.99)}
    v['pass'] = all(v['criteria'].values()); v['seconds'] = round(time.time() - t, 1)
    return v


if ok('make_e1') and (A / 'parity_align_pub2reb.npy').exists():
    try:
        vtlp_parity(find_input('casmi26-vtlp', 'vt_lp_e1.npy'), WK / 'vtlp', np.load(A / 'parity_align_pub2reb.npy'))
    except Exception:
        import traceback; PAR['vtlp']['error'] = traceback.format_exc()[-3000:]
else:
    PAR['vtlp']['error'] = 'not computed: make_e1 did not finish or stage A alignment missing'
PAR['computed_utc_vtlp'] = utc(); MAN['parity'] = PAR
(WK / 'parity_vt.json').write_text(json.dumps(PAR, indent=1, default=str)); save_manifest()
print(json.dumps(PAR['vtlp'], indent=1, default=str)[:4000])
'''

CELL_FINAL = r'''# Outputs, hashes, cleanup of symlinks, manifest, one JSON line.
for dp, dn, fn in os.walk(WK):
    for x in dn + fn:
        p = Path(dp) / x
        if p.is_symlink():
            p.unlink()
outs = {}
for dp, dn, fn in os.walk(WK):
    for f in fn:
        p = Path(dp) / f; rel = str(p.relative_to(WK))
        if rel in ('manifest.json',):
            continue
        rec = dict(bytes=p.stat().st_size)
        if left_s() > 600 and not rel.startswith('logs/'):
            rec['sha256'] = sha256(p)
        outs[rel] = rec
MAN['outputs'] = outs
rows = {}
for d in ('vt0', 'vtlp'):
    for f in sorted((WK / d).glob('vt_*.npy')) if (WK / d).exists() else []:
        rows[f'{d}/{f.name}'] = int(np.load(f, mmap_mode='r').shape[0]) if 'np' in globals() else None
MAN['row_counts'] = rows
steps_ok = all(s['status'] in ('ok', 'skipped_outputs_present') for s in MAN['steps'] if s['step'] != '6-probe')
MAN['status'] = 'complete' if steps_ok and MAN['steps'] else 'incomplete'
if STAGE in ('B', 'B2'):
    MAN['status'] = 'complete' if MAN.get('step6', {}).get('complete') else 'partial'
MAN['working_gb'] = round(sum(r['bytes'] for r in outs.values()) / 1e9, 2)
save_manifest()
par = MAN.get('parity', {})
line = dict(stage=STAGE, slug=SLUG, status=MAN['status'], hours=round((time.time() - T0) / 3600, 2), working_gb=MAN['working_gb'],
            steps={s['name']: [s['status'], s.get('seconds')] for s in MAN['steps']},
            vt0=par.get('vt0', {}).get('criteria'), vt0_frac_parent_transform=par.get('vt0', {}).get('frac_same_parent_and_transform'),
            vtlp=par.get('vtlp', {}).get('criteria') if par.get('vtlp') else None,
            rho_g1=par.get('vtlp', {}).get('vt_lp_g1', {}).get('spearman') if par.get('vtlp') else None,
            rho_e1=par.get('vtlp', {}).get('vt_lp_e1', {}).get('spearman') if par.get('vtlp') else None,
            step6=MAN.get('step6', {}).get('chunks_present'))
print(json.dumps(line, default=str))
'''


def config_cell(key, st):
    cfg = dict(STAGE=key, SLUG=st['slug'], DEADLINE_H=st['deadline_h'], KERNEL_SOURCES=st['kernels'],
               DATASETS_AT_PUSH={k: v for k, v in DATASETS_AT_PUSH.items() if k in st['datasets']},
               EXPECTED_SHA=EXPECTED_SHA, PREREG_RULE=PREREG_RULE, SPAWN_SRC=SPAWN_SRC)
    lines = ['# Configuration of this stage (generated by build_vt_notebooks.py)']
    lines += [f'{k} = {v!r}' for k, v in cfg.items()]
    return '\n'.join(lines)


def notebook(key, st):
    cells = [('md', MD_INTRO.format(role=MD_STAGE_ROLE[key])), ('md', MD_RULINGS), ('md', MD_INPUTS), ('md', MD_STEPS),
             ('md', MD_GAPS), ('md', MD_RULE), ('md', '## Run'), ('code', config_cell(key, st)), ('code', CELL_HELPERS),
             ('code', CELL_PREFLIGHT), ('code', CELL_LAYOUT)]
    if key == 'A':
        cells += A_STEPS + [('md', '## vt0 parity read (pre-registered rule, definitions above)'), ('code', CELL_PARITY_VT0),
                            ('md', '### Timing probe for stage B'), ('code', CELL_A_PROBE)]
    elif key in ('B', 'B2'):
        cells += B_STEPS
    else:
        cells += C_STEPS + [('md', '## vtlp parity read (pre-registered rule, definitions above)'), ('code', CELL_PARITY_VTLP)]
    cells += [('md', '## Outputs and manifest\n`manifest.json` lists script hashes, input versions and hashes, package versions, every step (command, '
                     'status, time, peak memory, log tail), row counts and output hashes; `parity_vt.json` holds the parity read. '
                     'The last line printed is one JSON summary.'), ('code', 'import numpy as np\n' + CELL_FINAL)]
    nb_cells = []
    for kind, src in cells:
        c = dict(cell_type='markdown' if kind == 'md' else 'code', metadata={}, source=src.strip('\n').splitlines(keepends=True))
        if kind == 'code':
            c.update(execution_count=None, outputs=[])
        nb_cells.append(c)
    return dict(cells=nb_cells, nbformat=4, nbformat_minor=5,
                metadata=dict(kernelspec=dict(display_name='Python 3', language='python', name='python3'),
                              language_info=dict(name='python')))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--with-feat2', action='store_true'); a = ap.parse_args()
    for key, st in stages(a.with_feat2).items():
        d = HERE / st['folder']; d.mkdir(exist_ok=True)
        (d / 'notebook.ipynb').write_text(json.dumps(notebook(key, st), indent=1))
        meta = dict(id=st['slug'], title=st['title'], code_file='notebook.ipynb', language='python', kernel_type='notebook',
                    is_private=True, enable_gpu=False, enable_tpu=False, enable_internet=True, dataset_sources=st['datasets'],
                    competition_sources=[], kernel_sources=st['kernels'], model_sources=[])
        (d / 'kernel-metadata.json').write_text(json.dumps(meta, indent=1))
        print('wrote', d)


if __name__ == '__main__':
    main()
