#!/usr/bin/env python3
"""V27b = the scored V26a (0.377, nb 97fbd740) plus ICEBERG + GLACIER same-formula re-ranking (Claude, 28-11).

Why: the largest step of the public chain that our line lacks (77-arm table: ICEBERG/GLACIER union +0.010, GLACIER on
[M+H]+ only +0.006). Host thread 748270 allows GLACIER/ICEBERG and MassSpecGym. The weights are the ms-pred authors' open
MassSpecGym-trained checkpoints; the Kaggle copies (ahmedberatozer/casmi26-iceberg, -glacier) document the ms-pred commit,
MIT licence and the re-save; tensor identity with the primary Dropbox release is checked separately (casmi26-msp-ckpt-verify).
The runners (ice_runner.py / gl_runner.py, shipped inside those trusted datasets) run in their own subprocess with their own
RDKit 2025.03.6 site; our process keeps RDKit 2026.03.3. The glue below is our own code: no public notebook code.

Changes against V26a:
  1. driver: the final ordered list is kept to 60 entries in molecule_detail.jsonl (smiles60/keys60/scores60); the
     submission still uses the first 25, so baseline_submission.csv must be byte-identical to V26a's output (parity gate);
  2. a post-processing cell (block 11): per molecule, same-formula groups (>= 2 members) inside the top 60 are scored by
     ICEBERG ([M+H]+/[M+Na]+ positive spectra) and GLACIER ([M+H]+ only), and re-sorted by z(score) + 0.5 z(ICE) + 0.5 z(GL)
     inside the group, keeping the group's slots (z within the group, ddof 1, missing -> 0; a group needs >= 2 scored
     members). Any failure or a late clock keeps the baseline submission.
Window (pre-registered in AUDIT before the run): V27b - V26a in [-0.006, +0.025].
GPU notebook (T4); the driver itself stays on its CPU path (GPU=False), so only the re-scorers use the GPU.
Usage: python3 build_v27b.py [--push]"""
from __future__ import annotations
import ast, copy, hashlib, json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = ROOT/'experiments/s1_bayesian_scoring_20261127/kaggle/casmi26-v26a-v25c-csi-logodds-blend'
OUT_DIR = ROOT/'experiments/v27_extlib_20261128/kaggle/casmi26-v27b-v26a-iceberg-glacier'
SLUG = 'casmi26-v27b-v26a-iceberg-glacier'
CAND = 'V27b-V26a-CSIBayesLogOdds50-ICEBERG-GLACIER-SameFormula'
ICE = 'ahmedberatozer/casmi26-iceberg'; GLA = 'ahmedberatozer/casmi26-glacier'
POLICY_DIR = ROOT/'experiments/final_notebook'

LOOP_OLD = ("                seen.add(k); idx.append(int(i)); first = int(i) if first is None else first\n"
            "                if len(idx) == 25:\n"
            "                    break\n")
LOOP_NEW = ("                seen.add(k); idx.append(int(i)); first = int(i) if first is None else first\n"
            "                if len(idx) == 60:   # V27b: keep 60 for the ICEBERG/GLACIER re-rank; the submission still uses 25\n"
            "                    break\n"
            "            idx60 = list(idx); idx = idx[:25]\n")
DETAIL_OLD = "            detail.write(json.dumps({'molecule_id': mid, 'smiles': out, 'keys': keys, 'library_lock': lock}) + '\\n')\n"
DETAIL_NEW = ("            _sc = np.asarray(score, float)\n"
              "            detail.write(json.dumps({'molecule_id': mid, 'smiles': out, 'keys': keys, 'library_lock': lock,\n"
              "                                     'smiles60': [records[i]['output_smiles'] for i in idx60], 'keys60': [official_key(records[i]['output_smiles']) for i in idx60],\n"
              "                                     'scores60': [float(_sc[i]) if np.isfinite(_sc[i]) else None for i in idx60]}) + '\\n')\n")

POST = r'''
# Block 11 (V27b, Claude 28-11): ICEBERG + GLACIER same-formula re-rank; open MassSpecGym weights (ms-pred, MIT); own glue code
import csv as _csv, math as _math, shutil as _shutil, time as _time
V27B = {'status': 'skipped'}
EXPECTED_BASE = '5e918199f94001e53e755cb55cc953d5c7476ae480dcd4bca8e829a6e42a281e'   # V26a commit output (ref 59019327)
_base_sha = hashlib.file_digest((WORK/'submission.csv').open('rb'), 'sha256').hexdigest()
if not IS_RERUN:   # parity gate, outside every try: a driver drift fails the commit run
    assert _base_sha == EXPECTED_BASE, f'parity gate: baseline {_base_sha} != V26a {EXPECTED_BASE}'
_shutil.copy(WORK/'submission.csv', WORK/'baseline_submission.csv')
def _promote(rows, tag):   # stage, re-read, validate, then atomically replace; the caller restores the baseline on any exception
    tmp = WORK/f'submission.{tag}.tmp'
    with tmp.open('w', newline='') as fh:
        w_ = _csv.DictWriter(fh, fieldnames=['molecule_id', 'smiles']); w_.writeheader(); w_.writerows(rows)
    base = list(_csv.DictReader((WORK/'baseline_submission.csv').open())); new = list(_csv.DictReader(tmp.open()))
    assert [r['molecule_id'] for r in new] == [r['molecule_id'] for r in base], 'molecule ids or order changed'
    for r in new:
        c = [x for x in r['smiles'].split(';') if x]; assert 1 <= len(c) <= 25 and len(set(c)) == len(c), 'bad list ' + r['molecule_id']
    os.replace(tmp, WORK/'submission.csv')
def _z(vals):
    xs = [v for v in vals if v is not None and _math.isfinite(v)]
    if len(xs) < 2:
        return [0.0]*len(vals)
    mu = sum(xs)/len(xs); sd = _math.sqrt(sum((x-mu)**2 for x in xs)/(len(xs)-1))
    return [((v-mu)/sd) if (v is not None and _math.isfinite(v) and sd > 0) else 0.0 for v in vals]
def _runner(pkg, script, items, tag, budget, extra):
    wd = Path('/tmp/v27b')/tag; wd.mkdir(parents=True, exist_ok=True); fin, fout = wd/'in.json', wd/'out.json'
    fin.write_text(json.dumps(items)); t0 = _time.time()
    try:
        r = subprocess.run([sys.executable, str(pkg/script), str(pkg), str(fin), str(fout), '--device', 'cuda', '--budget', str(float(budget)), '--site', '/tmp/v27b/ice_site', *extra],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=budget+300)
        rc = r.returncode
    except subprocess.TimeoutExpired:
        rc = 'timeout'
    meta = json.loads(Path(str(fout)+'.meta.json').read_text()) if Path(str(fout)+'.meta.json').exists() else {}
    out = json.loads(fout.read_text()) if fout.exists() else {}
    return out, {'rc': rc, 'seconds': round(_time.time()-t0), **{k: meta.get(k) for k in ('status', 'n_mols', 'n_mols_scored', 'n_cands', 'n_scored', 'rdkit', 'device')}}
try:
    try:
        _left = 32400 - (_time.time() - __import__('psutil').Process(os.getpid()).create_time())
    except Exception:
        _left = 20000.0
    ICE_PKG = next(p.parent for p in INPUT.rglob('ice_runner.py') if 'casmi26-iceberg' in str(p))
    GL_PKG = next(p.parent for p in INPUT.rglob('gl_runner.py') if 'casmi26-glacier' in str(p))
    if _left < 5400:
        raise RuntimeError(f'late clock: {_left:.0f}s left')
    PIN = {'ice_runner.py': 'dc0d5d1e14053e2e7d9088817c620d6615372abc3afdd02be2fc7ff9ee0b2802', 'ckpt/gen.pt': 'deef0451c1870d2125653bb212c9d95c5b5d9bf80156dfa9b22fedda7db49bea',
           'ckpt/inten.pt': 'c49e330e049d3a8b0095026ed694fcf70045c24305354853732aaa5f89d55068'}
    PIN_GL = {'gl_runner.py': '5c4f74313ac54263d05d987c39d012d81ec57c5f35e1095ecd49a5bcb6440fca', 'ckpt/glacier.pt': '9192e4c2eeafe83317d5a2c2641e1fc4d68934488757a4faafeb66f2ab397a12'}
    for _pk, _pin in ((ICE_PKG, PIN), (GL_PKG, PIN_GL)):   # fail closed: weights = verified ms-pred MassSpecGym release (casmi26-msp-ckpt-verify)
        for _fn, _h in _pin.items():
            assert hashlib.file_digest((_pk/_fn).open('rb'), 'sha256').hexdigest() == _h, 'pinned hash mismatch: ' + _fn
    sys.path.insert(0, str(PINNED)); from rdkit import Chem as _Chem, RDLogger as _RDL; from rdkit.Chem.rdMolDescriptors import CalcMolFormula as _cmf
    _RDL.DisableLog('rdApp.*'); _form = {}
    def _f(s):
        if s not in _form:
            m = _Chem.MolFromSmiles(s); _form[s] = _cmf(m) if m is not None else None
        return _form[s]
    det = [json.loads(l) for l in (WORK/'molecule_detail.jsonl').open()]
    import pyarrow.parquet as _pq
    _t = _pq.read_table(TEST).to_pylist(); _by = {}
    for r in _t:
        _by.setdefault(str(r['molecule_id']), []).append(r)
    def _spec(r):
        return dict(mz=[float(x) for x in (r.get('ms2_mzs') or [])], it=[float(x) for x in (r.get('ms2_normalized_intensities') or [])], prec=float(r['precursor_mz']),
                    adduct=str(r.get('adduct') or '').strip(), mode=str(r.get('ionization_mode') or '').strip().lower(), instrument=str(r.get('instrument_type') or ''),
                    ce_ev=[float(x) for x in (r.get('collision_energy_ev') or [])] or None, ce_orig=str(r.get('collision_energy_orig') or ''), ce_units=str(r.get('collision_energy_orig_units') or ''))
    ice_items, gl_items, groups_n = [], [], 0
    for d in det:
        s60 = d.get('smiles60') or d['smiles']; f60 = [_f(s) for s in s60]; cnt = {}
        for f in f60:
            cnt[f] = cnt.get(f, 0) + 1
        cands = list(dict.fromkeys(s for s, f in zip(s60, f60) if f is not None and cnt[f] >= 2)); groups_n += sum(1 for f, c in cnt.items() if f is not None and c >= 2)
        if not cands:
            continue
        sp = [_spec(r) for r in _by.get(str(d['molecule_id']), [])]
        ice_sp = [x for x in sp if x['mode'] == 'positive' and x['adduct'] in ('[M+H]+', '[M+Na]+')]; gl_sp = [x for x in sp if x['mode'] == 'positive' and x['adduct'] == '[M+H]+']
        if ice_sp:
            ice_items.append(dict(mid=str(d['molecule_id']), spectra=ice_sp, cands=cands))
        if gl_sp:
            gl_items.append(dict(mid=str(d['molecule_id']), spectra=gl_sp, cands=cands))
    b_ice = min(2700.0, max(600.0, (_left-1800)*0.5)); b_gl = min(2400.0, max(600.0, (_left-1800)*0.4))
    ICE_S, ice_meta = _runner(ICE_PKG, 'ice_runner.py', ice_items, 'ice', b_ice, [])
    GL_S, gl_meta = _runner(GL_PKG, 'gl_runner.py', gl_items, 'gl', b_gl, ['--wheels', str(ICE_PKG/'wheels')])
    rows = list(_csv.DictReader((WORK/'baseline_submission.csv').open())); dmap = {str(d['molecule_id']): d for d in det}; moved = changed_r1 = 0
    for row in rows:
        d = dmap.get(str(row['molecule_id']))
        if d is None or not d.get('smiles60'):
            continue
        s60, sc = d['smiles60'], d.get('scores60') or [None]*len(d['smiles60']); f60 = [_f(s) for s in s60]
        ice, gl = ICE_S.get(str(row['molecule_id']), {}) or {}, GL_S.get(str(row['molecule_id']), {}) or {}
        order = list(range(len(s60))); grp = {}
        for i, f in enumerate(f60):
            if f is not None:
                grp.setdefault(f, []).append(i)
        for f, ix in grp.items():
            if len(ix) < 2:
                continue
            vi = [ice.get(s60[i]) for i in ix]; vg = [gl.get(s60[i]) for i in ix]
            if sum(v is not None for v in vi) + sum(v is not None for v in vg) < 2:
                continue
            zs, zi, zg = _z([sc[i] for i in ix]), _z(vi), _z(vg)
            fused = [a+.5*b+.5*c for a, b, c in zip(zs, zi, zg)]
            new = [ix[k] for k in sorted(range(len(ix)), key=lambda k: (-fused[k], k))]
            for slot, src in zip(ix, new):
                order[slot] = src
        new_s = [s60[i] for i in order][:25]
        if new_s != d['smiles'][:25]:
            moved += 1; changed_r1 += int(new_s[0] != d['smiles'][0]); row['smiles'] = ';'.join(new_s)
    _promote(rows, 'v27b')
    V27B = {'status': 'applied', 'ice': ice_meta, 'glacier': gl_meta, 'ice_items': len(ice_items), 'gl_items': len(gl_items), 'formula_groups': groups_n,
            'molecules_changed': moved, 'rank1_changed': changed_r1, 'baseline_submission_sha256': hashlib.file_digest((WORK/'baseline_submission.csv').open('rb'), 'sha256').hexdigest()}
except Exception as _e:
    _shutil.copy(WORK/'baseline_submission.csv', WORK/'submission.csv'); V27B = {'status': 'skipped', 'reason': repr(_e)[:300]}
AUDIT_KEY, STATE = 'v27b_iceberg_glacier', V27B
try:
    _aud = json.loads((WORK/'submission_audit.json').read_text()); _aud[AUDIT_KEY] = STATE
    _aud['submission_sha256'] = hashlib.file_digest((WORK/'submission.csv').open('rb'), 'sha256').hexdigest()
    (WORK/'submission_audit.json').write_text(json.dumps(_aud, indent=1))
except Exception:
    _shutil.copy(WORK/'baseline_submission.csv', WORK/'submission.csv'); raise
print(json.dumps({AUDIT_KEY: STATE, 'submission_sha256': _aud['submission_sha256']}))
assert (WORK/'submission.csv').exists()
'''


def once(s, o, n, what):
    assert s.count(o) == 1, f'{what}: {s.count(o)} matches'
    return s.replace(o, n, 1)


def reg_span(src):
    t = ast.parse(src); m = [n for n in t.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_registry' for x in n.targets)]
    assert len(m) == 1; return m[0].lineno-1, m[0].end_lineno


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith('97fbd740'), 'V26a source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    assert 'FULL_LIMIT_COMMIT=0' in ''.join(nb['cells'][2]['source']).replace(' ', '')
    c1 = ''.join(nb['cells'][1]['source'])
    m = re.search(r"\(PROJECT/'casmi_final\.py'\)\.write_text\(('(?:\\.|[^'])*')\)", c1); drv = ast.literal_eval(m.group(1)); old_sha = hashlib.sha256(drv.encode()).hexdigest()
    drv = once(drv, LOOP_OLD, LOOP_NEW, 'loop'); drv = once(drv, DETAIL_OLD, DETAIL_NEW, 'detail')
    compile(drv, 'casmi_final_v27b.py', 'exec'); new_sha = hashlib.sha256(drv.encode()).hexdigest()
    nb['cells'][1]['source'] = (c1[:m.start(1)] + repr(drv) + c1[m.end(1):]).splitlines(True)
    c3 = ''.join(nb['cells'][3]['source'])
    c3 = once(c3, "    foreign=sorted({str(p) for p in INPUT.glob('*/*') if p.is_dir() and p.parent.name in ('datasets','notebooks','models') and p.name!='develuse'})\n",
              f"    TRUSTED_EXT={{'{ICE}','{GLA}'}}   # owner rule 28-11 (AUDIT 70885da) + host thread 748270: exactly these external datasets\n"
              "    foreign=sorted({str(p) for p in INPUT.glob('*/*') if p.is_dir() and p.parent.name in ('notebooks','models') and p.name!='develuse'})\n"
              "    foreign+=sorted(f'{p.parent.name}/{p.name}' for p in INPUT.glob('datasets/*/*') if p.is_dir() and p.parent.name!='develuse' and f'{p.parent.name}/{p.name}' not in TRUSTED_EXT)\n",
              'zero-trust allowlist')
    c3 = re.sub(r"'candidate':'[^']*'", f"'candidate':'{CAND}'", c3, count=1); nb['cells'][3]['source'] = c3.splitlines(True)
    c2 = re.sub(r"'candidate':'[^']*'", f"'candidate':'{CAND}'", ''.join(nb['cells'][2]['source']), count=1); nb['cells'][2]['source'] = c2.splitlines(True)
    c5 = once(''.join(nb['cells'][5]['source']), old_sha, new_sha, 'manifest sha'); nb['cells'][5]['source'] = c5.splitlines(True)
    c4 = ''.join(nb['cells'][4]['source']); a0, a1 = reg_span(c4); ns = {}; exec(compile(''.join(c4.splitlines(True)[a0:a1]), 'reg', 'exec'), {}, ns); reg = ns['source_registry']
    reg['source:ms-pred-massspecgym'] = {'dependencies': [], 'evidence': 'ms-pred (coleygroup, MIT) open-source MassSpecGym-trained ICEBERG msg_all and GLACIER weights (README Dropbox links); NIST-trained weights are gated by the authors and not used; MassSpecGym (Bushuiev et al. 2024) is built from MoNA, MassBank, GNPS and MSnLib, no NIST library; host thread 748270 allows ICEBERG/GLACIER and MassSpecGym', 'nist_status': 'excluded_by_documented_lineage'}
    reg[ICE] = {'dependencies': ['source:ms-pred-massspecgym'], 'evidence': 'LICENSE-NOTICE: ms-pred commit 708148c2a8eb (MIT) inference subset; ckpt gen.pt/inten.pt = ICEBERG msg_all MassSpecGym weights re-saved as state_dict (tensors bit-identical claim, verified by casmi26-msp-ckpt-verify); wheels unmodified PyPI; owner rule 28-11 (AUDIT 70885da)', 'nist_status': 'excluded_by_documented_lineage'}
    reg[GLA] = {'dependencies': ['source:ms-pred-massspecgym'], 'evidence': 'LICENSE-NOTICE: ms-pred commit 708148c2a8eb (MIT) GLACIER inference subset; ckpt glacier.pt = open MassSpecGym GLACIER weights (best.ckpt sha256 5a47cecca707d3ab... re-saved, tensors bit-identical claim, verified by casmi26-msp-ckpt-verify); owner rule 28-11 (AUDIT 70885da)', 'nist_status': 'excluded_by_documented_lineage'}
    lines = c4.splitlines(True); lines[a0:a1] = ['source_registry = ' + repr(reg) + '\n']; c4 = ''.join(lines)
    vs = re.search(r"sp\.validate_sources\(\[", c4); assert vs; c4 = c4[:vs.end()] + f"'{ICE}', '{GLA}', " + c4[vs.end():]; nb['cells'][4]['source'] = c4.splitlines(True)
    nb['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': copy.deepcopy(nb['cells'][5].get('metadata', {})), 'outputs': [], 'source': POST.lstrip('\n').splitlines(True)})
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'V26a (public 0.377, nb 97fbd740) plus one change: ICEBERG + GLACIER (ms-pred open MassSpecGym weights) re-rank '
        'same-formula groups inside the top 60 by z(score) + 0.5 z(ICE) + 0.5 z(GL), keeping the group slots. The driver keeps its '
        'CPU path; baseline_submission.csv must equal V26a byte for byte. Pre-registered window V27b - V26a in [-0.006, +0.025].\n']
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    meta.update(id=f'develuse/{SLUG}', title='CASMI26 V27b V26a ICEBERG GLACIER', is_private=True, enable_gpu=True, enable_internet=False)
    meta['dataset_sources'] = list(dict.fromkeys([*meta.get('dataset_sources', []), ICE, GLA]))
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (OUT_DIR/'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    refs = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('status') or pol.get('source_policy'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol)
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': sha, 'generated_notebook_sha256': sha, 'driver_sha256': new_sha, 'base_driver_sha256': old_sha,
           'base': 'V26a nb 97fbd740 (public 0.377, ref 59019327)', 'parity_gate': 'baseline_submission.csv sha256 == V26a commit output 5e918199...', 'added_sources': [ICE, GLA],
           'registry_path': str((OUT_DIR/'source_registry.json').relative_to(ROOT)), 'registry_sha256': hashlib.sha256((OUT_DIR/'source_registry.json').read_bytes()).hexdigest(),
           'source_policy': st, 'snapshot_guard': snap, 'builder': 'claude', 'owner_rule': 'AUDIT 70885da (28-11)', 'gpu': True}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps({k: man[k] for k in ('notebook_sha256', 'driver_sha256', 'source_policy', 'snapshot_guard')}, indent=1))
    if '--push' in sys.argv:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
