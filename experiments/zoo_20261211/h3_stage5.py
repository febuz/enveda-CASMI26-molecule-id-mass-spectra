"""H3 (lineage e5, 11-12-2026, Claude 0440f7): run Safe Stage 5 of v40groksafe on node2.

The run calls casmi_final.main() with the cell-11 arguments of the Safe notebook, on CPU, in an
own output directory. Inputs are read-only. The owner approved this run on 11-12.

The inputs are found with the same predicates the notebook uses. Over the explicit Safe input set
(the rt/input mirror, which is byte-equal to the current kernel outputs, the 9 staged Safe datasets
and the 2 downloaded kernel outputs), every lookup must resolve to exactly one path, otherwise the
run stops.

The only change to the module set: three source flags (src_pubchem, src_catalog_vt, src_t2) are
added to the E5 dump dict, which needs --instrument. Nothing that is computed changes. The diff and
both shas go into the receipt.

Usage:
  PYTHONPATH=/mnt/pmem1/casmi26/runs/r3/src CUDA_VISIBLE_DEVICES= python3 -u h3_stage5.py \
      --test T --out DIR [--no-library-cap] [--budget 27000] [--instrument]
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path


def run():
    # Everything runs inside run(): casmi_final's process pool uses spawn, and a spawned worker re-imports this
    # file as __mp_main__. At import time it must do nothing.
    ap = argparse.ArgumentParser()
    ap.add_argument('--test', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--no-library-cap', action='store_true')
    ap.add_argument('--budget', default='27000')
    ap.add_argument('--instrument', action='store_true')
    a = ap.parse_args()

    ZOO = Path('/media/knight2/claude-data/knight1/zoo_20261211')
    MOD = ZOO / 'lineage' / 'v40groksafe_modules'
    RT = Path('/mnt/pmem1/casmi26/runs/rt/input')
    ST = Path('/media/knight2/claude-data/knight1/kaggle_input_stage_20261211')
    KO = ZOO / 'kernel_outputs'
    SAFE_DATASETS = ['casmi26-catalog-fp-20261207', 'casmi26-e5full-foldsafe', 'casmi26-ensemble-assets',
                     'casmi26-fpnet-v7-node2-a5000-20261128', 'casmi26-tb-scorer-ltims', 'casmi26-ultrams-head-20261206',
                     'casmi26-v39ag-nopope1-20261210', 'casmi26-v39ag-runtime-20261210', 'casmi26-v40a-panel-weights']
    SAFE_KERNELS = ['casmi26-fragment-ablation-and-audit', 'casmi26-canonical-structure-cache', 'casmi26-library-asset',
                    'casmi26-audit-v4-analysis', 'casmi26-own-pubchem', 'casmi26-own-prior-fast', 'casmi26-np-expansion-full',
                    'casmi26-quantized-np-library', 'casmi26-h2e-rkfix', 'casmi26-bio5-m234-evidence', 'casmi26-h2g-regularized-ranker',
                    'casmi26-library-asset-all', 'casmi26-atlas-fetch-20261205', 'casmi26-ultrams-unsup-fetch']   # kernel-metadata.json
    # Kernels: rt/input mirror (byte-equal to the current outputs on 20 manifests) or the 11-12 download. Datasets: the 11-12 staging only.
    ROOTS, MISSING = [], []
    for k in SAFE_KERNELS:
        hit = next((b / k for b in (RT, KO) if (b / k).is_dir()), None)
        (ROOTS.append(hit) if hit else MISSING.append(k))
    ROOTS += [ST / d for d in SAFE_DATASETS]
    for r in ROOTS:
        assert r.is_dir(), f'input root missing: {r}'
    assert set(MISSING) <= {'casmi26-atlas-fetch-20261205', 'casmi26-ultrams-unsup-fetch'}, f'Stage 5 inputs missing: {MISSING}'
    CFG = {'pubchem_popw': 1.0, 'pubchem_k': 150, 'pubchem_k2': 1500, 'catalog_k': 1700, 'full_limit_commit': 0}   # v40groksafe cell 1
    SHA_MODEL = 'e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff'
    SHA_CATVT = '69a57d511825ccca39edbe285f7899393894d0f4d8051f2d23d33e34ca35bfb6'
    SHA_VISIBLE_TEST = '2fa29c4aa06e93b48e0cd6619fd2de3f4e956f0019d242141678b7287f2b43e0'


    def sha(p):
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for b in iter(lambda: f.read(1 << 22), b''):
                h.update(b)
        return h.hexdigest()


    def files(match):
        out = []
        for r in ROOTS:
            for dp, _, fns in os.walk(r, followlinks=True):
                out += [Path(dp) / f for f in fns if match(Path(dp) / f)]
        return sorted(out)


    def one(match, what):
        hits = files(match)
        assert len(hits) == 1, f'{what}: {len(hits)} hits {[str(h) for h in hits[:5]]}'
        return hits[0]


    t0 = time.time()
    P = {}
    P['ASSETS'] = one(lambda p: p.name == 'references.parquet', 'references.parquet').parent
    _m = [p for p in files(lambda p: p.name == 'experimental_ranker.txt') if sha(p) == SHA_MODEL]
    assert _m, 'MODEL with the pinned sha not found'
    P['MODEL'] = _m[0]
    P['CACHE'] = one(lambda p: p.name == 'structure_cache_manifest.json', 'structure_cache_manifest.json').parent
    _libs = files(lambda p: p.name == 'library_manifest.json')
    P['LIB'] = one(lambda p: p in _libs and json.loads(p.read_text()).get('rule', '').startswith('C10: every train spectrum'), 'LIB').parent
    P['LIBCAP'] = one(lambda p: p in _libs and json.loads(p.read_text()).get('rule', '').startswith('production priority, <=3'), 'LIBCAP').parent
    P['FPNET_V7'] = one(lambda p: p.name == 'fpnet_tf.pt' and 'casmi26-fpnet-v7-node2-a5000-20261128' in str(p), 'FPNET_V7').parent
    P['RANKER'] = one(lambda p: p.name == 'final_config.json', 'final_config.json (RANKERS)').parent
    P['H2E'] = one(lambda p: p.name == 'h2e_report.json', 'h2e_report.json').parent
    P['E5R4'] = one(lambda p: p.name == 'h2g_regularized_report.json', 'h2g_regularized_report.json').parent
    P['BIO5_NP'] = one(lambda p: p.name == 'quantized_np_manifest.json', 'quantized_np_manifest.json').parent
    P['BIO5_M234'] = one(lambda p: p.name == 'm3_molecule_alphafold.parquet' and ('bio5-m234' in str(p) or 'bio5_m234' in str(p)), 'BIO5_M234').parent
    _popf = sorted(files(lambda p: p.name == 'own_pool_popularity.csv'), key=lambda p: 'prior-fast' not in str(p))
    _exps = sorted({str(p.parent) for p in files(lambda p: p.name.startswith('np_expansion_') and p.suffix == '.parquet')})
    assert len(_exps) <= 1, f'ambiguous expansion inputs: {_exps}'
    _ppf = sorted(files(lambda p: p.name == 'own_pool_popularity.parquet'), key=lambda p: 'prior-fast' not in str(p))
    _pcld = sorted({str(p.parent) for p in files(lambda p: p.name.startswith('pubchem_own_0') and p.suffix == '.parquet')})
    P['OWN_POPF'], P['EXPS'], P['PPF'], P['PCLD'] = _popf[0], _exps[0], _ppf[0], _pcld[0]
    P['CATVT'] = one(lambda p: p.name == 'catalog_subset.parquet', 'catalog_subset.parquet').parent
    assert sha(P['CATVT'] / 'catalog_subset.parquet') == SHA_CATVT, 'catalog_subset sha256'
    test_sha = sha(a.test)
    full_limit = CFG['full_limit_commit'] if test_sha == SHA_VISIBLE_TEST else 0   # Safe: 0 if IS_RERUN else full_limit_commit (both 0)

    WORK = a.out / 'work'
    PROJECT = a.out / 'project'
    for d in (WORK, PROJECT):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    for f in sorted(MOD.glob('*.py')):
        shutil.copy2(f, PROJECT / f.name)
    patch = None
    if a.instrument:
        src = (PROJECT / 'casmi_final.py').read_text(encoding='utf-8')
        old = "'expansion': isexp}"
        new = ("'expansion': isexp, 'src_pubchem': [bool(r.get('pubchem')) for r in records], "
               "'src_catalog_vt': [bool(r.get('catalog_vt')) for r in records], 'src_t2': [bool(r.get('t2')) for r in records]}")
        assert src.count(old) == 1, 'instrumentation anchor not unique'
        (PROJECT / 'casmi_final.py').write_text(src.replace(old, new, 1), encoding='utf-8')
        patch = {'old': old, 'new': new, 'sha_before': sha(MOD / 'casmi_final.py'), 'sha_after': sha(PROJECT / 'casmi_final.py')}

    args = ["--catalog-vt", str(P['CATVT']), "--catalog-k", str(CFG['catalog_k']),
            "--csi-max", "0",
            "--test", str(a.test), "--assets", str(P['ASSETS']), "--model", str(P['MODEL']), "--cache", str(P['CACHE']),
            "--library", str(P['LIB']), "--library-cap", str(P['LIBCAP']), "--fpnet", str(P['FPNET_V7']),
            "--fpnet-use-tf-mlp-mean", "--csi-logodds-blend", "0.5", "--out", str(WORK),
            "--budget", str(a.budget), "--full-limit", str(full_limit),
            "--ranker-dir", str(P['RANKER']), "--h2e-ranker-dir", str(P['H2E']), "--e5-r4-dir", str(P['E5R4']),
            "--bio5-np-dir", str(P['BIO5_NP']), "--bio5-w", "0.28", "--e5-weights", "0.40,0.20,0.15,0.10,0.15",
            "--bio5-m234-dir", str(P['BIO5_M234']), "--pop", str(P['OWN_POPF']), "--winner", "R+fp",
            "--expansion", P['EXPS'], "--parent-prior", str(P['PPF']), "--pubchem-layer", P['PCLD'],
            "--pubchem-k", str(CFG["pubchem_k"]), "--pubchem-popw", str(CFG["pubchem_popw"]), "--pubchem-k2", str(CFG["pubchem_k2"]),
            "--e5-dump", str(WORK / "e5_dump.parquet")]
    if a.no_library_cap:
        i = args.index('--library-cap')
        del args[i:i + 2]
    receipt = {'test': str(a.test), 'test_sha256': test_sha, 'no_library_cap': a.no_library_cap, 'budget': a.budget,
               'roots': [str(r) for r in ROOTS], 'kernels_not_mounted': MISSING,
               'assumption': 'atlas-fetch and ultrams-unsup-fetch hold none of the files the Stage 5 lookups search for',
               'paths': {k: str(v) for k, v in P.items()}, 'module_sha256': {f.name: sha(f) for f in sorted(PROJECT.glob('*.py'))},
               'instrumentation': patch, 'argv': args, 'resolve_seconds': round(time.time() - t0, 1),
               'env': {k: os.environ.get(k) for k in ('PYTHONPATH', 'CUDA_VISIBLE_DEVICES', 'OMP_NUM_THREADS', 'POLARS_MAX_THREADS')}}
    (a.out / 'h3_receipt.json').write_text(json.dumps(receipt, indent=1))
    print(json.dumps({'stage': 'resolved', **{k: str(v) for k, v in P.items()}}), flush=True)

    sys.path.insert(0, str(PROJECT))
    sys.argv = ['casmi_final.py', *args]
    import casmi_final  # noqa: E402
    t1 = time.time()
    casmi_final.main()
    print(json.dumps({'stage': 'casmi_final_done', 'seconds': round(time.time() - t1, 1)}), flush=True)

    # Checks on the production dump: e5 contract, pool size and source mix per molecule
    import numpy as np  # noqa: E402
    import polars as pl  # noqa: E402
    sys.path.append(str(ZOO / 'lineage'))
    import e5_contract as C  # noqa: E402
    df = pl.read_parquet(WORK / 'e5_dump.parquet')
    test_ids = pl.read_parquet(a.test, columns=['molecule_id'])['molecule_id'].unique().to_list()
    summary = {'check': C.check(df, test_ids)}
    flags = [c for c in ('expansion', 'src_pubchem', 'src_catalog_vt', 'src_t2') if c in df.columns]
    per = df.group_by('molecule_id').agg([pl.len().alias('pool')] + [pl.col(c).cast(pl.Int64).sum().alias(c) for c in flags])
    q = lambda s: {k: float(np.quantile(s, p)) for k, p in (('p05', .05), ('p25', .25), ('p50', .5), ('p75', .75), ('p95', .95))} | {'max': float(np.max(s))}
    summary['pool_per_molecule'] = {c: q(per[c].to_numpy()) for c in ['pool'] + flags}
    summary['rows'] = df.height
    summary['molecules_with_rows'] = per.height
    per.write_parquet(a.out / 'h3_pool_per_molecule.parquet')
    (a.out / 'h3_summary.json').write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps({'stage': 'done', 'rows': df.height, 'molecules': per.height, 'pass': summary['check'].get('pass')}), flush=True)


if __name__ == '__main__':
    run()
