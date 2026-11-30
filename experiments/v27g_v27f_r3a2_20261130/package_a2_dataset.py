"""Package the R3 A2 rankers as a private Kaggle dataset (Claude, 30-11; V27g, issue #15). FLAT file layout (earlier uploads were flat;
no directory upload): <K>__features.json and <K>__classmixed_ranker_seed<S>.txt for K in P/B/S/R4b/R4s, final_config.json (copied
byte-identically from casmi26-audit-v4-analysis) and r3_a2_manifest.json (sha256 per file). The V27g notebook rebuilds the directory layout
the V26e driver reads (prod/rankers/Rplusfp, h2e/rankers/E_bal|E_spec, r4/rankers/R4_extratrees_bal|spec) and verifies every hash.
Every feature list must equal the frozen ranker's list (drop-in), 3 seeds each. Manifest with sha256 per file.
Usage (node2): python3 package_a2_dataset.py --src runs/r3/retrain_a2/rankers_a2 --out DIR [--upload]"""
from __future__ import annotations
import argparse, hashlib, json, shutil, sys, time
from pathlib import Path
D = Path('/mnt/pmem1/casmi26/runs/s1v7/data'); SLUG = 'casmi26-r3-a2-rankers-20261130'
MAP = {'P': ('prod/rankers/Rplusfp', D/'casmi26-audit-v4-analysis/out/rankers/Rplusfp'),
       'B': ('h2e/rankers/E_bal', D/'casmi26-h2e-rkfix/out/rankers/E_bal'), 'S': ('h2e/rankers/E_spec', D/'casmi26-h2e-rkfix/out/rankers/E_spec'),
       'R4b': ('r4/rankers/R4_extratrees_bal', None), 'R4s': ('r4/rankers/R4_extratrees_spec', None)}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--src', type=Path, required=True); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--upload', action='store_true')
    a = ap.parse_args(); out = a.out/SLUG
    if out.exists():
        shutil.rmtree(out)
    r4ref = {n: next(q.parent for q in (D/'casmi26-h2g-regularized-ranker').rglob('features.json') if q.parent.name == n) for n in ('R4_extratrees_bal', 'R4_extratrees_spec')}
    for k, (dst, ref) in MAP.items():
        ref = ref or r4ref[Path(dst).name]; s = a.src/k
        f_new, f_ref = json.loads((s/'features.json').read_text()), json.loads((ref/'features.json').read_text())
        assert f_new == f_ref, f'{k}: feature list differs from the frozen ranker'
        seeds = sorted(s.glob('classmixed_ranker_seed*.txt')); assert len(seeds) == 3, (k, seeds)
        out.mkdir(parents=True, exist_ok=True); shutil.copy2(s/'features.json', out/f'{k}__features.json')
        for p in seeds:
            shutil.copy2(p, out/f'{k}__{p.name}')
    cfg_src = D/'casmi26-audit-v4-analysis/out/final_config.json'; shutil.copy2(cfg_src, out/'final_config.json')
    cfg = json.loads(cfg_src.read_text()); assert cfg['ranker_subdir'] == 'Rplusfp' and cfg['features'] == json.loads((out/'P__features.json').read_text())
    prov = {'what': 'R3 arm A2: PROD (Rplusfp) + E_bal + E_spec + R4_extratrees_bal/spec retrained with unchanged recipes on 1,110 fold-safe NP TRAIN identities',
            'builder': 'Claude 30-11', 'code': 'experiments/r3_e5_scale_20261129/r3_e5_retrain.py --mode a2save', 'issue': 'febuz/enveda-CASMI26-molecule-id-mass-spectra#15',
            'data': 'competition train.parquet panels (harness_t9, own assets); no external data, no NIST'}
    files = {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*')) if p.is_file()}
    (out/'r3_a2_manifest.json').write_text(json.dumps({**prov, 'final_config_source_sha256': sha(cfg_src), 'files': files}, indent=1))
    (out/'dataset-metadata.json').write_text(json.dumps({'title': 'casmi26 r3 a2 rankers 20261130', 'id': f'develuse/{SLUG}', 'licenses': [{'name': 'CC0-1.0'}]}, indent=1))
    print(json.dumps({'out': str(out), 'files': len(files), 'manifest_sha256': sha(out/'r3_a2_manifest.json')}))
    if a.upload:
        from kaggle.api.kaggle_api_extended import KaggleApi
        api = KaggleApi(); api.authenticate(); r = api.dataset_create_new(str(out), public=False, quiet=True, dir_mode='skip')
        print('UPLOAD', getattr(r, 'status', None), getattr(r, 'url', None), getattr(r, 'error', None))
        for _ in range(60):
            st = str(api.dataset_status(f'develuse/{SLUG}')); print('status', st, flush=True)
            if 'ready' in st.lower():
                break
            time.sleep(20)


if __name__ == '__main__':
    sys.exit(main())
