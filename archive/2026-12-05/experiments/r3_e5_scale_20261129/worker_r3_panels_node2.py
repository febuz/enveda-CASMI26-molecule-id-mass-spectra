"""R3 panel worker for node2 (Claude, 29-11): production-faithful T9 panels for the R3 cohorts ("H2h at scale").
Sources = the T1-cc B5 source set (FILES of experiments/t1cc_b5_20261126/worker_t1cc.py, byte-identical; the same harness that built the
FRESHDEV panels) + harness_t9_r3.py. Harness flags identical to the FRESHDEV panels (PCP K500 + K2 300 popw 0.3, T2 k80 two-step 20,
novel-hide truth); the PCP300 production view is applied at scoring time, exactly as for FRESHDEV. FPNet = v7 (all R3 identities fold-safe).
Assets: node2 copies where present (ensemble assets, fragment model e82e3775, FPNet v7), else Kaggle kernel output (polite, sequential).
Runs NPARTS harness parts at nice 19 with capped threads (node2 is shared with CAS9 and the owner's jobs).
Usage (node2): python3 worker_r3_panels_node2.py [--nparts 8] [--stage-only]"""
from __future__ import annotations
import argparse, ast, hashlib, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

T0 = time.time(); HERE = Path(__file__).resolve().parent
BASE = Path('/mnt/pmem1/casmi26/runs/r3'); DATA = BASE/'data'; SRC = BASE/'src'; PAN = BASE/'panels'; LOGS = BASE/'logs'
TRAIN = Path('/home/knight2/casmi26/data/train.parquet'); TEST = Path('/home/knight2/casmi26/data/test.parquet')
ENS = Path('/mnt/pmem1/casmi26/data/ensemble_assets'); V7 = Path('/home/knight2/casmi26/runs/fpnet_v7/out')
V5 = Path('/mnt/pmem1/casmi26/runs/r3/data/casmi26-fpnet-foldsafe-v5/fpnet')   # amendment 30-11: panel FPNet = the FRESHDEV panels' v5 (same exclusions)
MODEL_SHA = 'e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff'
KERNELS = ['casmi26-canonical-structure-cache', 'casmi26-t9-expansion', 'casmi26-own-pubchem']


def log(**k):
    print(json.dumps({'t': round(time.time()-T0), **k}, default=str), flush=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def stage_sources():
    s = (HERE/'worker_t1cc.py').read_text()
    files = ast.literal_eval(re.search(r'^FILES = (\{.*?\})$', s, re.M | re.S).group(1))
    SRC.mkdir(parents=True, exist_ok=True)
    for n, t in files.items():
        (SRC/n).write_text(t)
    for n in ('harness_t9_r3.py', 'r3_manifest.py'):
        (SRC/n).write_text((HERE/n).read_text())
    (SRC/'sitecustomize.py').write_text((HERE/'sitecustomize_node2.py').read_text())   # fix 29-11: ImportError blocker instead of None
    log(stage='sources', n=len(files)+2, harness_t9=sha(SRC/'harness_t9.py')[:12])
    return files


def stage_kernels():
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate()

    def polite(fn, *a, **k):
        for i in range(8):
            try:
                return fn(*a, **k)
            except Exception as e:
                if '429' not in str(e) or i == 7:
                    raise
                log(stage='rate_limited', wait=30*2**i); time.sleep(30*2**i)
    for slug in KERNELS:
        d = DATA/slug
        if (d/'.complete').exists():
            continue
        d.mkdir(parents=True, exist_ok=True); tok = None
        while True:
            _, tok = polite(api.kernels_output, 'develuse/'+slug, str(d), force=True, quiet=True, page_token=tok, page_size=100); time.sleep(1)
            if not tok:
                break
        (d/'.complete').write_text(time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
        log(stage='kernel', slug=slug, files=sum(1 for q in d.rglob('*') if q.is_file()))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--nparts', type=int, default=8); ap.add_argument('--stage-only', action='store_true'); a = ap.parse_args()
    for d in (DATA, PAN, LOGS):
        d.mkdir(parents=True, exist_ok=True)
    stage_sources(); stage_kernels()
    model = next(p for p in Path('/mnt/pmem1/casmi26/runs/s1v7/data').rglob('experimental_ranker.txt') if sha(p) == MODEL_SHA)
    cache = next(p.parent for p in (DATA/'casmi26-canonical-structure-cache').rglob('structure_cache_manifest.json'))   # fix 29-11: the loader needs structures/
    expd = next(p.parent for p in (DATA/'casmi26-t9-expansion').rglob('np_expansion_0000.parquet'))
    layer = next(p.parent for p in (DATA/'casmi26-own-pubchem').rglob('pubchem_own_0300.parquet'))
    audit = json.loads((HERE/'z5_sources.json').read_text())['audit_keys_json']
    (BASE/'audit_keys.json').write_text(audit)
    man = BASE/'r3_manifest.parquet'
    if not man.exists():
        subprocess.run([sys.executable, str(SRC/'r3_manifest.py'), '--train', str(TRAIN), '--test', str(TEST), '--validation-manifest', str(ENS/'validation_manifest.parquet'),
                        '--audit-keys', str(BASE/'audit_keys.json'), '--coconut', str(ENS/'coconut_catalog.parquet'), '--v7-excl', str(V7/'fpnet_excluded_identities.json'),
                        '--fresh-manifest', '/mnt/pmem1/casmi26/submit_repo/reports/fresh_np_manifest/fresh_np_manifest.parquet', '--out', str(man)], check=True)
    inputs = {'train': sha(TRAIN), 'test': sha(TEST), 'model': MODEL_SHA, 'manifest': sha(man), 'fpnet_v7_tf': sha(V7/'fpnet_tf.pt'), 'fpnet_v7_mlp': sha(V7/'fpnet_mlp.pt'),
              'cache': str(cache), 'expansion': str(expd), 'layer': str(layer), 'layer_0300': sha(layer/'pubchem_own_0300.parquet')}
    (BASE/'inputs.json').write_text(json.dumps(inputs, indent=1)); log(stage='inputs', **{k: (v[:12] if len(v) == 64 else v) for k, v in inputs.items()})
    if a.stage_only:
        return 0
    env = {**os.environ, 'PYTHONPATH': str(SRC), 'PYTHONUNBUFFERED': '1', 'CASMI_R3_MANIFEST': str(man), 'CUDA_VISIBLE_DEVICES': '',
           'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'OPENBLAS_NUM_THREADS': '2', 'POLARS_MAX_THREADS': '4'}

    def part(p):
        o = PAN/f'p{p:02d}'; o.mkdir(exist_ok=True)
        if (o/'.done').exists():
            return p, 0
        args = ['--train', str(TRAIN), '--test', str(TEST), '--assets', str(ENS), '--model', str(model), '--cache', str(cache), '--out', str(o),
                '--validation-manifest', str(ENS/'validation_manifest.parquet'), '--audit-keys-json', audit, '--part', 'train', '--budget', '80000',
                '--expansion', str(expd), '--t9-cap', '5000', '--fpnet', str(V5), '--t9-part', str(p), '--t9-nparts', str(a.nparts), '--t9-split', 'R3',
                '--t2-k', '80', '--t2-two-step-top', '20', '--novel-hide', 'truth',
                '--pubchem-layer', str(layer), '--pubchem-k', '500', '--pubchem-popw', '0.3', '--pubchem-k2', '300']
        with open(LOGS/f'harness_p{p:02d}.log', 'w') as fh:
            rc = subprocess.run(['nice', '-n', '19', sys.executable, str(SRC/'harness_t9_r3.py'), *args], cwd=str(SRC), env=env, stdout=fh, stderr=subprocess.STDOUT).returncode
        if rc == 0:
            (o/'.done').write_text('ok')
        return p, rc
    with ThreadPoolExecutor(a.nparts) as ex:
        res = list(ex.map(part, range(a.nparts)))
    log(stage='done', results=res, seconds=round(time.time()-T0)); return 0 if all(rc == 0 for _, rc in res) else 3


if __name__ == '__main__':
    sys.exit(main())
