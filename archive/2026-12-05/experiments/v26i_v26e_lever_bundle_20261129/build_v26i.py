#!/usr/bin/env python3
"""V26i = the scored V26e (0.381, nb 62d3bbe7) + one appended cell: the lever bundle overlay (NPX + APRIOR + MASS) on the frozen
V26e lists (ranks 2-25, rank 1 locked, pools unchanged). Builder: Claude (29-11). No new inputs: competition train set, our
ensemble-assets COCONUT catalogue and quantized NP library (already V26e inputs).
Guards: cells 1-5 byte-identical to V26e, labels in cells 0/2/3 only, registry and dataset sources unchanged, compile check.
Cell 6 snapshots the V26e outputs, runs the overlay as a subprocess, and on any failure restores + hash-checks the exact V26e files;
commit run fails closed, hidden rerun falls back to V26e (pattern of V26f v2, reviewed #896).
Usage: python3 build_v26i.py [--push]"""
from __future__ import annotations
import copy, hashlib, json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v26e_v26a_fpnetv7_20261128/kaggle/casmi26-v26e-v26a-fpnet-v7'
OVERLAY = HERE/'bundle_overlay.py'; OUT_DIR = HERE/'kaggle/casmi26-v26i-v26e-lever-bundle'; SLUG = 'casmi26-v26i-v26e-lever-bundle'
CAND = 'V26i-V26e-LeverBundle-NPX-APRIOR-MASS'; POLICY_DIR = ROOT/'experiments/final_notebook'


def sha(b):
    return hashlib.sha256(b).hexdigest()


CELL6 = '''# V26i (Claude 29-11): lever bundle overlay (NPX + APRIOR + MASS) on the frozen V26e lists; ranks 2-25 only, pools unchanged.
BUNDLE_SOURCE = {src!r}
BUNDLE_SCRIPT = PROJECT / 'bundle_overlay.py'
BUNDLE_SCRIPT.write_text(BUNDLE_SOURCE, encoding='utf-8')
assert hashlib.file_digest(BUNDLE_SCRIPT.open('rb'), 'sha256').hexdigest() == {sha!r}, 'bundle overlay source hash'
_np_tables = [next(INPUT.rglob('coconut_catalog.parquet')), next(p for p in INPUT.rglob('meta.parquet') if 'quantized' in str(p).lower())]
_train = next(p for p in INPUT.rglob('train.parquet') if 'enveda' in str(p).lower() or 'casmi' in str(p).lower())
_source_manifest = json.loads((WORK / 'source_manifest.json').read_text()); _source_manifest['bundle_overlay.py'] = {sha!r}
(WORK / 'source_manifest.json').write_text(json.dumps(_source_manifest, indent=2))
_v26i_outputs = {{_n: WORK / _n for _n in ('submission.csv', 'molecule_detail.jsonl', 'submission_audit.json')}}
assert all(_p.is_file() for _p in _v26i_outputs.values()), 'V26e baseline outputs missing'
_v26i_base = {{_n: _p.read_bytes() for _n, _p in _v26i_outputs.items()}}
_v26i_hash = {{_n: hashlib.sha256(_d).hexdigest() for _n, _d in _v26i_base.items()}}
try:
    subprocess.run([sys.executable, str(BUNDLE_SCRIPT), '--test', str(TEST), '--train', str(_train), '--work', str(WORK), '--pinned', str(PINNED),
                    '--np-tables', *[str(p) for p in _np_tables]], check=True, timeout=5400)
    _v26i_audit = json.loads((WORK / 'v26i_bundle_audit.json').read_text())
except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as _error:
    for _n, _p in _v26i_outputs.items():
        _tmp = _p.with_name(_p.name + '.v26i_recover.tmp'); _tmp.write_bytes(_v26i_base[_n]); os.replace(_tmp, _p)
    assert {{_n: hashlib.file_digest(_p.open('rb'), 'sha256').hexdigest() for _n, _p in _v26i_outputs.items()}} == _v26i_hash, 'V26e recovery hash mismatch'
    if not IS_RERUN:
        raise
    _v26i_audit = {{'status': 'skipped', 'reason': type(_error).__name__, 'fallback': 'exact V26e outputs restored'}}
_aud = json.loads((WORK / 'submission_audit.json').read_text()); _aud['v26i_bundle'] = _v26i_audit
_aud['submission_sha256'] = hashlib.file_digest((WORK / 'submission.csv').open('rb'), 'sha256').hexdigest()
_tmp_a = WORK / 'submission_audit.v26i.tmp'; _tmp_a.write_text(json.dumps(_aud, indent=1)); os.replace(_tmp_a, WORK / 'submission_audit.json')
print(json.dumps({{'v26i_bundle': _v26i_audit}}, indent=1))
assert (WORK / 'submission.csv').exists()
'''


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith('62d3bbe7'), 'V26e source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    src = OVERLAY.read_text(); src_sha = sha(src.encode())
    old_cand = {}
    for k in (2, 3):
        s = ''.join(nb['cells'][k]['source']); old_cand[k] = re.search(r"'candidate':'([^']+)'", s).group(1)
        nb['cells'][k]['source'] = re.sub(r"'candidate':'[^']*'", f"'candidate':'{CAND}'", s, count=1).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n', 'V26e (public 0.381, nb 62d3bbe7) plus one appended cell: NPX + APRIOR + MASS as an additive score on '
                                'the frozen lists (ranks 2-25; rank 1 and the pools unchanged); fail-safe fallback to V26e. FRESHDEV lever lab: +0.0033 (lo90 +0.0011).\n']
    cell6 = copy.deepcopy(next(c for c in base['cells'] if c['cell_type'] == 'code')); cell6['source'] = CELL6.format(src=src, sha=src_sha).splitlines(True)
    cell6['outputs'] = []; cell6['execution_count'] = None; nb['cells'].append(cell6)
    assert len(nb['cells']) == len(base['cells']) + 1 and base.get('metadata') == nb.get('metadata')
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        if i == 0:
            continue
        cs = ''.join(c['source']); cs = cs.replace(CAND, old_cand[i]) if i in old_cand else cs
        assert cs == ''.join(b['source']), f'unexpected change in cell {i}'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    meta.update(id=f'develuse/{SLUG}', title='CASMI26 V26i V26e Lever Bundle', is_private=True, enable_gpu=False, enable_internet=False)
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    reg_src = BASE_DIR/'source_registry.json'; (OUT_DIR/'source_registry.json').write_bytes(reg_src.read_bytes()); reg = json.loads(reg_src.read_text())
    refs = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    rp = OUT_DIR/'source_registry.json'
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': sha(p.read_bytes()), 'registry_path': str(rp.relative_to(ROOT)), 'registry_sha256': sha(rp.read_bytes()),
           'base': 'V26e nb 62d3bbe7 (public 0.381, ref 59042373)', 'overlay_sha256': src_sha, 'baseline_delta_guard': 'passed (cells 1-5 identical; cell 6 appended)',
           'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'claude', 'single_change': 'appended lever-bundle overlay on frozen V26e lists'}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if '--push' in sys.argv:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
