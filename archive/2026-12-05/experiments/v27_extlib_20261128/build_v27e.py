#!/usr/bin/env python3
"""V27e = the scored V26e (0.381, nb 62d3bbe7, ref 59042373) plus the V27c within-test molecular-network re-rank of ranks 2-25
(builder Claude, 28-11; derived from build_v27c.py v3 incl. the transactional CSV/detail writer; only the base and parity hash change).

Mechanism (public delta: introduced at lambda 0.25 for +0.001, lambda 0.35 for +0.004, rank 1 locked; unlocking rank 1 cost -0.004;
re-implemented here in our own code, no external data, no public code):
  * per test molecule and adduct ([M+H]+ or [M-H]-): all spectra of that adduct merged (each normalised to its max), peaks
    below precursor - 1.5 kept, 0.01-Da bins max-pooled, top 120, sqrt, L2-normalised;
  * edge between two molecules when, for a shared adduct, the precursor-shift-aware greedy matched-peak cosine is >= 0.6 with
    >= 6 matched peaks (edge weight w = best cosine); pairs are prefiltered by a 1-Da binned dot product when n > 600;
  * for molecule m with neighbours: N_i = sum_b w_b^4 * sum_{j in top-5 of b} p_j * Tanimoto(c_i, c_j) (Morgan r2, 2048 bits,
    p_j proportional to 1/rank), fused = z(-log rank) + 0.35 z(N); rank 1 is kept, ranks 2-25 are re-sorted by fused.
No driver change: baseline_submission.csv must equal V26a's commit output byte for byte (parity gate). Any failure keeps it.
Window (pre-registered in AUDIT before the run): V27e - V26e in [-0.005, +0.010], i.e. [0.376, 0.391]. CPU notebook.
Usage: python3 build_v27e.py [--push]"""
from __future__ import annotations
import copy, hashlib, json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = ROOT/'experiments/v26e_v26a_fpnetv7_20261128/kaggle/casmi26-v26e-v26a-fpnet-v7'
OUT_DIR = ROOT/'experiments/v27_extlib_20261128/kaggle/casmi26-v27e-v26e-test-network'
SLUG = 'casmi26-v27e-v26e-test-network'
CAND = 'V27e-V26e-FPNetV7-TestNetwork-N1c-L035-Lock1'
POLICY_DIR = ROOT/'experiments/final_notebook'

POST = r'''
# Block 11 (V27c, Codex 28-11): within-test molecular-network re-rank of ranks 2-25 (rank 1 locked); own code, no external data
import csv as _csv, json as _json, math as _math, os as _os, shutil as _shutil, time as _time
import numpy as _np
V27C = {'status': 'skipped'}
EXPECTED_BASE = '065b87673e28c6c49fd560a829dc476d2bb98deab4127d6bcc1efa1b66c65e21'   # V26e commit output (ref 59042373)
_base_sha = hashlib.file_digest((WORK/'submission.csv').open('rb'), 'sha256').hexdigest()
if not IS_RERUN:   # parity gate, outside every try: a driver drift fails the commit run
    assert _base_sha == EXPECTED_BASE, f'parity gate: baseline {_base_sha} != V26a {EXPECTED_BASE}'
_shutil.copy(WORK/'submission.csv', WORK/'baseline_submission.csv')
_base_submission = (WORK/'submission.csv').read_bytes()
_base_detail = (WORK/'molecule_detail.jsonl').read_bytes()
_base_audit = (WORK/'submission_audit.json').read_bytes()
_base_rows = list(_csv.DictReader(_base_submission.decode('utf-8').splitlines()))
_base_details = [_json.loads(line) for line in _base_detail.decode('utf-8').splitlines() if line.strip()]
assert len(_base_rows) == len(_base_details) and [str(r['molecule_id']) for r in _base_rows] == [str(d['molecule_id']) for d in _base_details]
_base_ids = [str(r['molecule_id']) for r in _base_rows]
_base_row_by_id = {str(r['molecule_id']): r for r in _base_rows}
def _restore_outputs():
    for _path, _data in ((WORK/'submission.csv', _base_submission),
                         (WORK/'molecule_detail.jsonl', _base_detail),
                         (WORK/'submission_audit.json', _base_audit)):
        _tmp = _path.with_name(_path.name + '.v27c-restore.tmp')
        _tmp.write_bytes(_data); _os.replace(_tmp, _path)
    for _tmp in (WORK/'submission.v27c.tmp', WORK/'molecule_detail.v27c.tmp', WORK/'submission_audit.v27c.tmp'):
        _tmp.unlink(missing_ok=True)
def _promote(rows, tag):   # stage both outputs, read back, validate, then replace; caller restores both on any exception
    tmp = WORK/f'submission.{tag}.tmp'
    with tmp.open('w', newline='') as fh:
        w_ = _csv.DictWriter(fh, fieldnames=['molecule_id', 'smiles']); w_.writeheader(); w_.writerows(rows)
    new = list(_csv.DictReader(tmp.open()))
    assert [str(r['molecule_id']) for r in new] == _base_ids, 'molecule ids or order changed'
    row_by_id = {str(r['molecule_id']): r for r in new}; detail_out = []
    for old in _base_details:
        mid = str(old['molecule_id']); old_smiles = list(old['smiles']); old_keys = list(old['keys'])
        assert len(old_smiles) == len(old_keys) == len(set(old_smiles)), 'invalid baseline detail ' + mid
        base_row = _base_row_by_id[mid]
        assert [x for x in str(base_row['smiles']).split(';') if x] == old_smiles, 'baseline detail/CSV mismatch ' + mid
        candidate_smiles = [x for x in str(row_by_id[mid]['smiles']).split(';') if x]
        assert len(candidate_smiles) == len(old_smiles) == 25 and len(set(candidate_smiles)) == 25, 'bad list ' + mid
        assert set(candidate_smiles) == set(old_smiles) and candidate_smiles[0] == old_smiles[0], 'candidate pool or rank1 changed ' + mid
        key_by_smiles = dict(zip(old_smiles, old_keys)); updated = dict(old)
        updated['smiles'] = candidate_smiles; updated['keys'] = [key_by_smiles[s] for s in candidate_smiles]
        detail_out.append(updated)
    tmp_detail = WORK/f'molecule_detail.{tag}.tmp'
    tmp_detail.write_text(''.join(_json.dumps(d, ensure_ascii=False) + '\n' for d in detail_out), encoding='utf-8')
    check_csv = list(_csv.DictReader(tmp.open())); check_detail = [_json.loads(line) for line in tmp_detail.read_text(encoding='utf-8').splitlines()]
    assert [str(r['molecule_id']) for r in check_csv] == [str(d['molecule_id']) for d in check_detail] == _base_ids
    for row, detail in zip(check_csv, check_detail):
        smiles = [x for x in row['smiles'].split(';') if x]
        assert smiles == detail['smiles'] and len(smiles) == 25 and len(set(smiles)) == 25
        assert len(detail['keys']) == 25 and len(set(detail['keys'])) == 25
    _os.replace(tmp_detail, WORK/'molecule_detail.jsonl')
    _os.replace(tmp, WORK/'submission.csv')
try:
    _t0 = _time.time(); LAM, TAU, MINP = 0.35, 0.6, 6
    sys.path.insert(0, str(PINNED)); from rdkit import Chem as _Chem, DataStructs as _DS, RDLogger as _RDL; from rdkit.Chem import rdFingerprintGenerator as _rfg
    _RDL.DisableLog('rdApp.*'); _gen = _rfg.GetMorganGenerator(radius=2, fpSize=2048); _fpc = {}
    def _fp(s):
        if s not in _fpc:
            m = _Chem.MolFromSmiles(s); _fpc[s] = _gen.GetFingerprint(m) if m is not None else None
        return _fpc[s]
    rows = list(_csv.DictReader((WORK/'baseline_submission.csv').open())); L = {str(r['molecule_id']): [x for x in r['smiles'].split(';') if x] for r in rows}
    import pyarrow.parquet as _pq
    grp = {}
    for r in _pq.read_table(TEST).to_pylist():
        ad = str(r.get('adduct') or '').strip(); m = str(r['molecule_id'])
        if ad in ('[M+H]+', '[M-H]-') and m in L:
            grp.setdefault((m, ad), []).append(r)
    SP = {}
    for (m, ad), g in grp.items():
        pr = float(_np.median([float(x['precursor_mz']) for x in g]))
        mz = _np.concatenate([_np.asarray(x['ms2_mzs'] or [], float) for x in g]) if g else _np.zeros(0)
        it = _np.concatenate([_np.asarray(x['ms2_normalized_intensities'] or [], float)/max(float(_np.max(x['ms2_normalized_intensities'])) if x['ms2_normalized_intensities'] else 1.0, 1e-9) for x in g])
        k = mz < pr-1.5; mz, it = mz[k], it[k]
        if not mz.size:
            continue
        u, inv = _np.unique(_np.round(mz, 2), return_inverse=True); w = _np.zeros(len(u)); _np.maximum.at(w, inv, it)
        o = _np.argsort(-w)[:120]; u, w = u[o], _np.sqrt(w[o]); oo = _np.argsort(u)
        SP.setdefault(m, {})[ad] = (u[oo], (w/max(_np.linalg.norm(w), 1e-12))[oo], pr)
    def _mcos(a, b):
        (ma, wa, pa), (mb, wb, pb) = a, b; sh = pa-pb; cand = []
        for i in range(len(ma)):
            for off in ((0.0,) if abs(sh) < 0.02 else (0.0, sh)):
                lo, hi = _np.searchsorted(mb, ma[i]-off-0.0101), _np.searchsorted(mb, ma[i]-off+0.0101, 'right')
                for j in range(lo, hi):
                    cand.append((wa[i]*wb[j], i, j))
        cand.sort(reverse=True); ui, uj, s, n = set(), set(), 0.0, 0
        for v, i, j in cand:
            if i in ui or j in uj:
                continue
            ui.add(i); uj.add(j); s += v; n += 1
        return s, n
    K = sorted(SP)
    if len(K) <= 600:
        pairs = [(x, y) for x in range(len(K)) for y in range(x+1, len(K))]
    else:   # prefilter: 1-Da binned dot product per shared adduct, keep >= 0.2 or the 30 best per molecule
        from scipy import sparse as _sp
        keep = set()
        for ad in ('[M+H]+', '[M-H]-'):
            ids = [i for i, m in enumerate(K) if ad in SP[m]]
            if len(ids) < 2:
                continue
            rr, cc, vv = [], [], []
            for r_, i in enumerate(ids):
                mz, w, _ = SP[K[i]][ad]; b = _np.floor(mz).astype(int); rr += [r_]*len(b); cc += list(b); vv += list(w)
            X = _sp.csr_matrix((vv, (rr, cc)), shape=(len(ids), 2100)); S = (X @ X.T).toarray(); _np.fill_diagonal(S, 0)
            for r_ in range(len(ids)):
                for c_ in set(_np.flatnonzero(S[r_] >= 0.2)) | set(_np.argsort(-S[r_])[:30]):
                    a_, b_ = sorted((ids[r_], ids[int(c_)]))
                    if a_ != b_:
                        keep.add((a_, b_))
        pairs = sorted(keep)
    E = {}
    for x, y in pairs:
        best = None
        for ad in set(SP[K[x]]) & set(SP[K[y]]):
            s, n = _mcos(SP[K[x]][ad], SP[K[y]][ad])
            if n >= MINP and s >= TAU and (best is None or s > best):
                best = s
        if best is not None:
            E.setdefault(K[x], []).append((K[y], best)); E.setdefault(K[y], []).append((K[x], best))
    _z = lambda v: (v-v.mean())/(v.std()+1e-9); nch = 0
    for r in rows:
        m = str(r['molecule_id']); lst = L[m][:25]; nb = E.get(m, [])
        if not nb or len(lst) < 3:
            continue
        base = -_np.log(_np.arange(1, len(lst)+1)); N = _np.zeros(len(lst))
        for b, w in nb:
            lb = L.get(b, [])[:5]
            if not lb:
                continue
            p = 1/_np.arange(1, len(lb)+1); p = p/p.sum(); jf = [(_fp(j), pp) for j, pp in zip(lb, p)]
            for i, c in enumerate(lst):
                fi = _fp(c)
                if fi is not None:
                    N[i] += w**4 * sum(pp*_DS.TanimotoSimilarity(fi, fj) for fj, pp in jf if fj is not None)
        f = _z(base) + LAM*_z(N); tail = sorted(range(1, len(lst)), key=lambda i: (-f[i], i)); nl = [lst[0]] + [lst[i] for i in tail]
        if nl != lst:
            nch += 1; r['smiles'] = ';'.join(nl + L[m][25:])
    _promote(rows, 'v27c')
    V27C = {'status': 'applied', 'molecules': len(L), 'with_spectra': len(K), 'pairs_scored': len(pairs), 'with_neighbours': len(E), 'edges': sum(len(v) for v in E.values())//2,
            'lists_changed': nch, 'rank1_changed': 0, 'seconds': round(_time.time()-_t0), 'lam': LAM, 'tau': TAU,
            'baseline_submission_sha256': hashlib.file_digest((WORK/'baseline_submission.csv').open('rb'), 'sha256').hexdigest()}
except Exception as _e:
    _restore_outputs(); V27C = {'status': 'skipped', 'reason': repr(_e)[:300]}
AUDIT_KEY, STATE = 'v27c_test_network', V27C
try:
    _aud = _json.loads((WORK/'submission_audit.json').read_text()); _aud[AUDIT_KEY] = STATE
    _aud['submission_sha256'] = hashlib.file_digest((WORK/'submission.csv').open('rb'), 'sha256').hexdigest()
    _aud['output_detail_sha256'] = hashlib.file_digest((WORK/'molecule_detail.jsonl').open('rb'), 'sha256').hexdigest()
    _aud['output_detail_matches_csv'] = True
    _tmp_audit = WORK/'submission_audit.v27c.tmp'; _tmp_audit.write_text(_json.dumps(_aud, indent=1))
    _check_audit = _json.loads(_tmp_audit.read_text()); assert _check_audit[AUDIT_KEY] == STATE
    _os.replace(_tmp_audit, WORK/'submission_audit.json')
except Exception:
    _restore_outputs(); raise
print(json.dumps({AUDIT_KEY: STATE, 'submission_sha256': _aud['submission_sha256']}))
assert (WORK/'submission.csv').exists()
'''


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith('62d3bbe7'), 'V26e source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    for k in (2, 3):
        s = re.sub(r"'candidate':'[^']*'", f"'candidate':'{CAND}'", ''.join(nb['cells'][k]['source']), count=1); nb['cells'][k]['source'] = s.splitlines(True)
    nb['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': copy.deepcopy(nb['cells'][5].get('metadata', {})), 'outputs': [], 'source': POST.lstrip('\n').splitlines(True)})
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'V26e (public 0.381, nb 62d3bbe7) plus one change: the V27c within-test molecular-network re-rank of ranks 2-25 (rank 1 locked; '
        'lambda 0.35, edge cosine >= 0.6 with >= 6 matched peaks), own code, no external data. baseline_submission.csv must equal V26e. '
        'Pre-registered window V27e - V26e in [-0.005, +0.010].\n']
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    meta.update(id=f'develuse/{SLUG}', title='CASMI26 V27e V26e Test Network', is_private=True, enable_gpu=False, enable_internet=False)
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    c4 = ''.join(nb['cells'][4]['source']); ns = {}
    import ast
    t = ast.parse(c4); node = [n for n in t.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_registry' for x in n.targets)][0]
    exec(compile(ast.Module(body=[node], type_ignores=[]), 'reg', 'exec'), {}, ns); reg = ns['source_registry']
    (OUT_DIR/'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    refs = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('status') or pol.get('source_policy'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol)
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'kernel_version': 1, 'notebook_sha256': sha, 'generated_notebook_sha256': sha, 'driver': 'unchanged from V26e',
           'base': 'V26e nb 62d3bbe7 (public 0.381, ref 59042373)', 'parity_gate': 'baseline_submission.csv sha256 == V26e commit output 065b8767...',
           'registry_path': str((OUT_DIR/'source_registry.json').relative_to(ROOT)), 'registry_sha256': hashlib.sha256((OUT_DIR/'source_registry.json').read_bytes()).hexdigest(),
           'source_policy': st, 'snapshot_guard': snap, 'builder': 'claude',
           'derived_from': 'build_v27c.py v3 (Codex; reviewed GO by Claude #890); block unchanged except EXPECTED_BASE'}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps({k: man[k] for k in ('notebook_sha256', 'source_policy', 'snapshot_guard')}, indent=1))
    if '--push' in sys.argv:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
