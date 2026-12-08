"""Build the PUBLIC reproduction notebook of a Track B scorer dataset (Claude, 8 December 2026).

Owner rule (08-12): every develuse dataset gets a public reproduction notebook at the moment it is created.
Output: kaggle/casmi26-tb-scorer-<arm>-repro/{notebook.ipynb, kernel-metadata.json, build_manifest.json}.

The notebook has two modes.
* **verify** (default; runs on Kaggle CPU in minutes):
  * the published dataset's files match its manifest (sha256);
  * the 10 test adducts get ids > 0;
  * the checkpoint loads strictly into the shipped model;
  * the sanpier kit's own inference.Scorer scores competition train spectra with finite values (repro_verify_scorer.py).
* **full:** the exact node2 generation chain (the embedded scripts, byte-identical to git), with node2 paths mapped to
  /kaggle/working.
  * It needs two GPUs and many hours (measured on node2: L2 DDP 4 h 41 m on A6000 + A5000 over NVLink).
  * On 2 × T4 it exceeds Kaggle's 12-hour session, so on Kaggle it is documented and runnable but not executed by default.
  * Its final step compares the regenerated diagnostics with the published training_result.json at a stated delta.
Usage: python3 build_repro_scorer.py ARM   (ARM in RECIPES; reads kaggle/tb-scorer-manifests/ARM.json)
"""
import base64, hashlib, json, lzma, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = ['tb_train.py', 'tb_train_ddp.py', 'tb_eval_strata.py', 'tb_finetune.py', 'make_tb_scorer_dataset.py', 'gen_ddp_config.py',
           'repro_verify_scorer.py']
NODE2_TB = '/media/knight2/claude-data/knight1/trackb_20261207'
NODE2_TRAIN = '/home/knight2/casmi26/data/train.parquet'
L2_OVR = '{"width":512,"layers":8,"heads":8,"embedding":256}'
RECIPES = {
    'l2tims': {
        'title': 'CASMI26 TB scorer l2tims repro',
        'dataset': 'develuse/casmi26-tb-scorer-l2tims',
        'what': 'L2_tims: the sanpier-kit SpectrumCandidateModel scaled to width 512 / 8 layers / 8 heads / embedding 256 '
                '(adv adduct vocabulary, 19 ids), trained data-parallel on competition train.parquet, then fine-tuned on '
                'timsTOF spectra in the 10 hidden-test adducts.',
        'measured': [
            'S2 adv prepare + kit training (tb_train.py adv): node2, single GPU',
            'L2 (tb_train_ddp.py, 2 x 192 = global batch 384, 50 holdout + 46 refit epochs): 4 h 41 m on A6000 + A5000 over NVLink; '
            'best holdout diagnostic MRR@25 0.7625 (epoch 46)',
            'L2_tims fine-tune (tb_finetune.py, lr 5e-5, patience 3): 48 min on the A6000; holdout diagnostic MRR@25 0.8560 (epoch 9 of 12)',
            'Registered extended read (tb_eval_strata.py, s2_adv validation candidates): T 0.850 / ALL 0.767',
        ],
        'steps': [
            ('S2 adv: prepare cache + staged kit with the adduct-vocabulary fix', f'python3 -u src/tb_train.py adv {NODE2_TB}/s2_adv'),
            ('S2 eval: writes s2_adv/work/trackb_spectrum_meta.parquet (needed by the fine-tune)',
             f'python3 -u src/tb_eval_strata.py {NODE2_TB}/s2_adv/bundle {NODE2_TB}/s2_adv/work {NODE2_TB}/s2_adv/kit_staged {NODE2_TB}/eval/strata_s2_adv.json'),
            ('L2: two GPUs, data-parallel', f"CUDA_VISIBLE_DEVICES=0,1 TB_L_OVR='{L2_OVR}' python3 -m torch.distributed.run --nproc_per_node=2 --master_port 29654 src/tb_train_ddp.py {NODE2_TB}/l2_ddp_adv"),
            ('view dir for the fine-tune', f'mkdir -p {NODE2_TB}/view_l2_ddp_adv && ln -sfn {NODE2_TB}/l2_ddp_adv {NODE2_TB}/view_l2_ddp_adv/bundle && '
             f'ln -sfn {NODE2_TB}/s2_adv/work {NODE2_TB}/view_l2_ddp_adv/work && ln -sfn {NODE2_TB}/s2_adv/kit_staged {NODE2_TB}/view_l2_ddp_adv/kit_staged'),
            ('L2_tims: timsTOF / test-adduct fine-tune', f'python3 -u src/tb_finetune.py {NODE2_TB}/view_l2_ddp_adv {NODE2_TB}/l2_tims'),
            ('package as the dataset folder', f'python3 src/make_tb_scorer_dataset.py {NODE2_TB}/l2_tims/bundle l2tims {NODE2_TB}/datasets/tb-scorer-l2tims'),
        ],
        'compare': ('l2_tims/bundle/training_result.json', 'best_diagnostic_mrr25', 0.8560, 0.02),
    },
    'ltims': {
        'title': 'CASMI26 TB scorer ltims repro',
        'dataset': 'develuse/casmi26-tb-scorer-ltims',
        'what': 'L_tims: the sanpier-kit SpectrumCandidateModel at the tb_train_ddp.py default size (width 384 / 6 layers; '
                'adv adduct vocabulary, 19 ids), trained data-parallel on competition train.parquet, then fine-tuned on '
                'timsTOF spectra in the 10 hidden-test adducts. Member of the ens_l2l seed/size ensemble with L2_tims.',
        'measured': [
            'S2 adv prepare + kit training (tb_train.py adv): node2, single GPU',
            'L (tb_train_ddp.py defaults, 2 x 192 = global batch 384, 30 holdout + 26 refit epochs): 1 h 27 m on A6000 + A5000 over NVLink; '
            'best holdout diagnostic MRR@25 0.7210 (epoch 26)',
            'L_tims fine-tune (tb_finetune.py, lr 5e-5, patience 3): 36 min on one GPU; holdout diagnostic MRR@25 0.8194 (epoch 8 of 11)',
            'Registered extended read (tb_eval_strata.py, s2_adv validation candidates): T 0.821 / ALL 0.728; ens_l2l with L2_tims: T 0.854 / ALL 0.770',
        ],
        'steps': [
            ('S2 adv: prepare cache + staged kit with the adduct-vocabulary fix', f'python3 -u src/tb_train.py adv {NODE2_TB}/s2_adv'),
            ('S2 eval: writes s2_adv/work/trackb_spectrum_meta.parquet (needed by the fine-tune)',
             f'python3 -u src/tb_eval_strata.py {NODE2_TB}/s2_adv/bundle {NODE2_TB}/s2_adv/work {NODE2_TB}/s2_adv/kit_staged {NODE2_TB}/eval/strata_s2_adv.json'),
            ('L: two GPUs, data-parallel, default size', f'CUDA_VISIBLE_DEVICES=0,1 python3 -m torch.distributed.run --nproc_per_node=2 --master_port 29652 src/tb_train_ddp.py {NODE2_TB}/l_ddp_adv'),
            ('view dir for the fine-tune', f'mkdir -p {NODE2_TB}/l_base_view && ln -sfn {NODE2_TB}/l_ddp_adv {NODE2_TB}/l_base_view/bundle && '
             f'ln -sfn {NODE2_TB}/s2_adv/work {NODE2_TB}/l_base_view/work && ln -sfn {NODE2_TB}/s2_adv/kit_staged {NODE2_TB}/l_base_view/kit_staged'),
            ('L_tims: timsTOF / test-adduct fine-tune', f'python3 -u src/tb_finetune.py {NODE2_TB}/l_base_view {NODE2_TB}/l_tims'),
            ('package as the dataset folder', f'python3 src/make_tb_scorer_dataset.py {NODE2_TB}/l_tims/bundle ltims {NODE2_TB}/datasets/tb-scorer-ltims'),
        ],
        'compare': ('l_tims/bundle/training_result.json', 'best_diagnostic_mrr25', 0.8194, 0.02),
    },
}



def l2_seed_recipe(n, seed, port, measured, compare_value):
    """Recipe of an L2 seed member (PREREG addendum 6389240: exact L2 recipe, DDP 2 x 192, only TB_L_SEED differs).
    measured: list of measured lines (filled from the node2 logs after training, never estimated)."""
    arm = f'l2s{n}tims'; d = f'l2_s{n}'
    return arm, {
        'title': f'CASMI26 TB scorer {arm} repro',
        'dataset': f'develuse/casmi26-tb-scorer-{arm}',
        'what': f'L2_s{n}_tims: seed member of the L2 family (training seed {seed}; otherwise the exact L2 recipe: width 512 / 8 layers / '
                '8 heads / embedding 256, adv adduct vocabulary, data-parallel 2 x 192 on competition train.parquet), then fine-tuned on '
                'timsTOF spectra in the 10 hidden-test adducts. Member of the registered seed ensemble with L2_tims.',
        'measured': measured,
        'steps': [
            ('S2 adv: prepare cache + staged kit with the adduct-vocabulary fix', f'python3 -u src/tb_train.py adv {NODE2_TB}/s2_adv'),
            ('S2 eval: writes s2_adv/work/trackb_spectrum_meta.parquet (needed by the fine-tune)',
             f'python3 -u src/tb_eval_strata.py {NODE2_TB}/s2_adv/bundle {NODE2_TB}/s2_adv/work {NODE2_TB}/s2_adv/kit_staged {NODE2_TB}/eval/strata_s2_adv.json'),
            (f'L2_s{n}: two GPUs, data-parallel, seed {seed}',
             f"CUDA_VISIBLE_DEVICES=0,1 TB_L_SEED={seed} TB_L_OVR='{L2_OVR}' python3 -m torch.distributed.run --nproc_per_node=2 --master_port {port} src/tb_train_ddp.py {NODE2_TB}/{d}"),
            ('view dir for the fine-tune', f'mkdir -p {NODE2_TB}/view_{d} && ln -sfn {NODE2_TB}/{d} {NODE2_TB}/view_{d}/bundle && '
             f'ln -sfn {NODE2_TB}/s2_adv/work {NODE2_TB}/view_{d}/work && ln -sfn {NODE2_TB}/s2_adv/kit_staged {NODE2_TB}/view_{d}/kit_staged'),
            (f'L2_s{n}_tims: timsTOF / test-adduct fine-tune', f'python3 -u src/tb_finetune.py {NODE2_TB}/view_{d} {NODE2_TB}/{d}_tims'),
            ('package as the dataset folder', f'python3 src/make_tb_scorer_dataset.py {NODE2_TB}/{d}_tims/bundle {arm} {NODE2_TB}/datasets/tb-scorer-{arm}'),
        ],
        'compare': (f'{d}_tims/bundle/training_result.json', 'best_diagnostic_mrr25', compare_value, 0.02),
    }


def enc(p):
    raw = p.read_bytes()
    return base64.b85encode(lzma.compress(raw)).decode(), hashlib.sha256(raw).hexdigest()


def md(s):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': s}


def code(s):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': s}


def main():
    arm = sys.argv[1]; R = RECIPES[arm]
    man = json.loads((HERE / 'kaggle' / 'tb-scorer-manifests' / f'{arm}.json').read_text())
    src = {n: enc(HERE / n) for n in SOURCES}
    golden = json.loads((HERE / 'kaggle' / 'tb-scorer-manifests' / f'{arm}_golden_scores.json').read_text())
    out = HERE / 'kaggle' / f'casmi26-tb-scorer-{arm}-repro'; out.mkdir(parents=True, exist_ok=True)
    measured = '\n'.join(f'* {m}' for m in R['measured'])
    steps_md = '\n'.join(f'{i}. **{t}**: `{c}`' for i, (t, c) in enumerate(R['steps'], 1))
    shas = '\n'.join(f'* `{k}`: `{v}`' for k, v in man['sha256'].items())
    cells = [
        md(f"""# Reproduction notebook: `{R['dataset']}`

{R['what']}

**Provenance.**
* Training data: the competition `train.parquet` only (sha256 `9423f90e…`). No external spectra, no NIST data.
* Code: the sanpier training kit `casmi_spectrum_model_v1` (Apache-2.0; Kaggle dataset `sanpier/casmi-spectrum-model-v1`),
  used unchanged except the deltas documented in `tb_train.py`, plus the scripts embedded below. The scripts are
  byte-identical to our repository; each one is checked by sha256 when this notebook writes it out.
* Host ruling (#2063): generation code for every intermediate artefact. This notebook is that code for this dataset.

**Measured (node2):**
{measured}

**Published files (sha256):**
{shas}

**Modes.**
* `MODE = 'verify'` (default) checks the published dataset against its manifest, then scores fixed, seeded synthetic
  spectra (one per test adduct) against 25 well-known public structures with the kit's own `inference.Scorer`.
  * The scores must reproduce the golden scores written on node2 (atol 1e-2): an exact-output check of the checkpoint.
  * Kaggle does not allow a public notebook with the competition as a source before the competition ends, so verify
    mode needs no competition data.
* `MODE = 'full'` runs the complete generation chain below. It needs the competition `train.parquet` (attach the
  competition data after it ends, or run locally), 2 GPUs and many hours. On 2 × T4 it exceeds
  Kaggle's session limit, so run it on your own hardware with the same commands.
  * The last step compares the regenerated diagnostic with the published one.
  * GPU training is not bit-deterministic, so the comparison uses a delta of {R['compare'][3]}.

**Full chain:** run in order (node2 paths; the full-mode cell maps them to `/kaggle/working/tb`).
{steps_md}
"""),
        code(f"""MODE = 'verify'   # 'verify' | 'full'
import hashlib, json, os, subprocess, sys, base64, lzma, shutil
from pathlib import Path
INP = Path('/kaggle/input'); WORK = Path('/kaggle/working')
def _find(pattern, must=None):
    hits = sorted(Path(d) / pattern for d, _, fs in os.walk(INP, followlinks=True) if pattern in fs)   # follows symlinked inputs
    hits = [p for p in hits if must is None or must(p)]
    assert hits, f'input not found: {{pattern}}'
    return hits[0]
DS = _find('tb_scorer_manifest.json').parent
KIT = _find('inference.py', lambda p: (p.parent / 'prepare.py').exists() and (p.parent / 'train.py').exists()).parent
_tr = sorted(Path(d) / 'train.parquet' for d, _, fs in os.walk(INP, followlinks=True) if 'train.parquet' in fs and ('enveda' in d.lower() or 'casmi' in d.lower()))
TRAIN = _tr[0] if _tr else None   # only needed in full mode
print('dataset', DS); print('kit', KIT); print('train', TRAIN)
try:
    import rdkit; print('rdkit', rdkit.__version__)
except ImportError:
    tag = f'cp{{sys.version_info.major}}{{sys.version_info.minor}}'
    whl = sorted(Path(d) / f for d, _, fs in os.walk(INP, followlinks=True) for f in fs if f.startswith('rdkit') and f.endswith('.whl') and tag in f)
    assert whl, f'no RDKit wheel for {{tag}} (attach metric/rdkit-2026-3-3-wheel; the pinned image is Python 3.10)'
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '-q', str(whl[0])], check=True)
    import rdkit; print('rdkit', rdkit.__version__)
"""),
        code("# Embedded scripts (lzma + base85), each checked by sha256 against the repository version.\n"
             f"SOURCES = {json.dumps({n: v for n, v in src.items()}, indent=0)}\n"
             "SRC = WORK / 'src'; SRC.mkdir(exist_ok=True)\n"
             "for name, (blob, sha) in SOURCES.items():\n"
             "    raw = lzma.decompress(base64.b85decode(blob)); assert hashlib.sha256(raw).hexdigest() == sha, name\n"
             "    (SRC / name).write_bytes(raw)\n"
             "print('scripts written:', sorted(SOURCES))\n"),
        code(f"GOLDEN_SCORES = {json.dumps(golden)}\n" + """# VERIFY: published files = manifest, adduct ids > 0, strict load, synthetic scores = node2 golden scores.
GOLDEN = WORK / 'golden_scores.json'; GOLDEN.write_text(json.dumps(GOLDEN_SCORES))
r = subprocess.run([sys.executable, str(SRC / 'repro_verify_scorer.py'), str(DS), str(KIT), '-', str(WORK / 'verify'), str(GOLDEN)],
                   capture_output=True, text=True)
print(r.stdout[-4000:]); print(r.stderr[-2000:])
assert r.returncode == 0, 'verification did not pass'
res = json.loads(r.stdout.strip().splitlines()[-1]); json.dump(res, open(WORK / 'verify.json', 'w'), indent=1)
assert res['sha_ok'] and res['all_true_scores_finite'] and res['golden_checked']
print('VERIFY PASS', res['arm'], '- synthetic scores reproduce the node2 golden scores; adduct ids', res['adduct_ids'])
"""),
        code(f"""# FULL: the exact generation chain (only when MODE == 'full'; needs 2 GPUs and many hours).
STEPS = {json.dumps(R['steps'], indent=0)}
NODE2_TB, NODE2_TRAIN = {NODE2_TB!r}, {NODE2_TRAIN!r}
if MODE == 'full':
    assert TRAIN is not None, 'full mode needs the competition train.parquet attached'
    TB = WORK / 'tb'; (TB / 'kit_dl').mkdir(parents=True, exist_ok=True); (TB / 'eval').mkdir(exist_ok=True); (TB / 'cache').mkdir(exist_ok=True)
    shutil.copytree(KIT, TB / 'kit_dl' / 'casmi_spectrum_model_v1', dirs_exist_ok=True)
    for f in SRC.glob('*.py'):   # map node2 paths to this machine; nothing else in the scripts changes
        f.write_text(f.read_text().replace(NODE2_TB, str(TB)).replace(NODE2_TRAIN, str(TRAIN)))
    for title, cmd in STEPS:
        cmd = cmd.replace(NODE2_TB, str(TB)); print('==>', title, flush=True)
        subprocess.run(cmd, shell=True, check=True, cwd=WORK)
    rel, key, ref, delta = {list(R['compare'])!r}
    got = json.loads((TB / rel).read_text())[key]
    print(f'regenerated {{key}} = {{got:.4f}}, published {{ref:.4f}}, delta {{abs(got - ref):.4f}} (allowed {{delta}})')
    assert abs(got - ref) <= delta
else:
    print('MODE is verify: full chain not run (see the markdown above for commands and measured durations).')
"""),
    ]
    nb = {'cells': cells, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                                        'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
    (out / 'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    meta = {'id': f'develuse/casmi26-tb-scorer-{arm}-repro', 'title': R['title'], 'code_file': 'notebook.ipynb', 'language': 'python',
            'kernel_type': 'notebook', 'is_private': False,
            'docker_image': 'gcr.io/kaggle-private-byod/python@sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf',   # same pinned image as the TB kernels (Python 3.10, torch) 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False,
            'dataset_sources': [R['dataset'], 'sanpier/casmi-spectrum-model-v1', 'metric/rdkit-2026-3-3-wheel'],
            'competition_sources': [], 'kernel_sources': [], 'model_sources': []}
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=1))
    nbsha = hashlib.sha256((out / 'notebook.ipynb').read_bytes()).hexdigest()
    (out / 'build_manifest.json').write_text(json.dumps({'builder': 'claude', 'arm': arm, 'dataset': R['dataset'], 'notebook_sha256': nbsha,
                                                         'sources_sha256': {n: v[1] for n, v in src.items()}, 'public': True,
                                                         'rule': 'owner 08-12: public reproduction notebook per dataset at creation'}, indent=1))
    print(json.dumps({'out': str(out), 'nb': nbsha, 'cells': len(cells)}))


if __name__ == '__main__':
    main()
