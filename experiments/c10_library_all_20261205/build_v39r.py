#!/usr/bin/env python3
"""V39r (Claude, 04-12; mission 0.45 "Break the molbarier"; issue #15): C10 = library cap 3 -> every train spectrum.

ONE change against the base: the multi library asset develuse/casmi26-library-asset (<= 3 spectra per identity x polarity,
1.02 M rows) is replaced by develuse/casmi26-library-asset-all (same builder with --cap 0, 2.54 M rows; sources in this folder).
Everything else (driver, rankers, pools, priors, fusion) is byte-identical to the base notebook.
Built only after the pre-registered class-1 screen (PREREGISTRATION.md) passes.
Usage: python3 build_v39r.py --base v39m|v33a [--push]
"""
from __future__ import annotations
import argparse, ast, copy, hashlib, json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASES = {'v39m': (ROOT/'experiments/v39m_fp_raw_smiles_20261204/kaggle/casmi26-v39m-v33a-fp-raw-smiles', '91978cb9', 'V39m-V33a-FP-RawSMILES'),
         'v33a': (ROOT/'experiments/v33_bio5_m23_20261201/kaggle/casmi26-v33a-v26e-bio5-m23', '746be0ac', 'V33a-V26e-BIO5-M23')}
OLD_SRC, NEW_SRC = 'develuse/casmi26-library-asset', 'develuse/casmi26-library-asset-all'
POLICY_DIR = ROOT/'experiments/final_notebook'
sha = lambda b: hashlib.sha256(b).hexdigest()
ap = argparse.ArgumentParser(); ap.add_argument('--base', choices=sorted(BASES), required=True); ap.add_argument('--push', action='store_true'); A = ap.parse_args()
BASE_DIR, BASE_SHA, OLD_CAND = BASES[A.base]
CAND = f'V39r-{OLD_CAND.split("-")[0]}-LibAll'; SLUG = f'casmi26-v39r-{A.base}-library-all'; TITLE = f'CASMI26 V39r {A.base.upper()} Library All'


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith(BASE_SHA), 'base notebook changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    ks = list(meta['kernel_sources']); assert ks.count(OLD_SRC) == 1 and NEW_SRC not in ks
    meta['kernel_sources'] = [NEW_SRC if k == OLD_SRC else k for k in ks]
    # cell 4: registry literal gets the new asset (same lineage as the old one); in-run refs swap the asset
    c4 = ''.join(nb['cells'][4]['source']); t4 = ast.parse(c4)
    rn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_registry' for x in n.targets))
    reg = ast.literal_eval(rn.value); assert OLD_SRC in reg
    reg[NEW_SRC] = {**reg[OLD_SRC], 'evidence': reg[OLD_SRC]['evidence'] + '; C10 variant with every train spectrum (build_library_asset.py --cap 0, experiments/c10_library_all_20261205)'}
    refs = list(meta['dataset_sources']) + list(meta['kernel_sources']) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    lines = c4.splitlines(True)
    i0 = next(i for i, l in enumerate(lines) if l.startswith('source_registry = ')); lines[i0] = 'source_registry = ' + repr(reg) + '\n'
    i1 = next(i for i, l in enumerate(lines) if l.startswith('source_policy_report = sp.validate_sources(')); lines[i1] = 'source_policy_report = sp.validate_sources(' + repr(refs) + ', source_registry)\n'
    nb['cells'][4]['source'] = lines
    for k in (2, 3):
        s = ''.join(nb['cells'][k]['source'])
        if OLD_CAND in s:
            nb['cells'][k]['source'] = s.replace(OLD_CAND, CAND).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n', f'{OLD_CAND} (nb {BASE_SHA}) with one change: the multi library holds every train spectrum '
                                '(develuse/casmi26-library-asset-all, 2.54 M rows) instead of at most 3 per identity and polarity. '
                                'Replication: experiments/c10_library_all_20261205 (builder, kernel notebook, class-1 screen).\n']
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        if i not in (0, 2, 3, 4):
            assert c == b, f'cell {i} changed'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    meta.update(id=f'develuse/{SLUG}', title=TITLE, is_private=True, enable_internet=False)
    out = HERE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True); p = out/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (out/'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    rp = out/'source_registry.json'
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': sha(p.read_bytes()), 'registry_path': str(rp.relative_to(ROOT)), 'registry_sha256': sha(rp.read_bytes()),
           'base': f'{OLD_CAND} nb {BASE_SHA}', 'diff': f'kernel source {OLD_SRC} -> {NEW_SRC} (metadata, cell-4 registry + in-run refs); labels; nothing else',
           'enable_gpu': meta.get('enable_gpu'), 'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'claude'}
    (out/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if A.push:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(out)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
