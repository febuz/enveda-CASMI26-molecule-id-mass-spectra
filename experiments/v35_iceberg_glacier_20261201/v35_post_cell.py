# Block 11 (V35a, Claude 01-12): ICEBERG + GLACIER same-formula re-rank on the GPU with the own environment (develuse/casmi26-msp-env).
# Own glue code; ms-pred 708148c2a8eb (MIT) runs in its own CPython 3.12 process. Fails loudly: no silent fallback to the baseline.
import csv as _csv, math as _math, shutil as _shutil, tarfile as _tarfile, time as _time
EXPECTED_BASE = '065b87673e28c6c49fd560a829dc476d2bb98deab4127d6bcc1efa1b66c65e21'   # V26e commit output (ref 59042373)
ENV_TAR_SHA = '__ENV_TAR_SHA__'
_t_start = _time.time()
_base_sha = hashlib.file_digest((WORK/'submission.csv').open('rb'), 'sha256').hexdigest()
V26E_FP = json.loads(__V26E_FP__)   # per molecule: sha256[:10] of the V26e rank-1 SMILES and of its sorted top-5 set (commit output 065b8767)
_parity = {'exact': _base_sha == EXPECTED_BASE, 'rerun': bool(IS_RERUN)}
if not IS_RERUN:   # parity gate, equivalence form: GPU-machine CPUs reorder near-ties below rank 5 (v1: 388/400 lists identical, rank 1 all equal)
    _h = lambda s: hashlib.sha256(s.encode()).hexdigest()[:10]
    _rows0 = {r['molecule_id']: r['smiles'].split(';') for r in _csv.DictReader((WORK/'submission.csv').open())}
    _parity.update(n=len(V26E_FP), rank1_equal=sum(_h(_rows0[m][0]) == v[0] for m, v in V26E_FP.items() if m in _rows0),
                   top5_set_equal=sum(_h('|'.join(sorted(_rows0[m][:5]))) == v[1] for m, v in V26E_FP.items() if m in _rows0))
    assert _parity['rank1_equal'] == len(V26E_FP) and _parity['top5_set_equal'] >= len(V26E_FP) - 2, f'parity gate: {_parity}'
print(json.dumps({'v35_parity': _parity}), flush=True)
_shutil.copy(WORK/'submission.csv', WORK/'baseline_submission.csv')


def _promote(rows, tag):
    from rdkit import Chem
    from rdkit.Chem.MolStandardize import rdMolStandardize

    tmp = WORK/f'submission.{tag}.tmp'
    with tmp.open('w', newline='') as fh:
        w_ = _csv.DictWriter(fh, fieldnames=['molecule_id', 'smiles']); w_.writeheader(); w_.writerows(rows)
    base = list(_csv.DictReader((WORK/'baseline_submission.csv').open())); new = list(_csv.DictReader(tmp.open()))
    assert [r['molecule_id'] for r in new] == [r['molecule_id'] for r in base], 'molecule ids or order changed'
    details_path = WORK/'molecule_detail.jsonl'
    details = [json.loads(line) for line in details_path.read_text().splitlines() if line.strip()]
    assert len({d['molecule_id'] for d in details}) == len(details), 'duplicate detail ids'
    by_id = {d['molecule_id']: d for d in details}
    assert len({r['molecule_id'] for r in new}) == len(new) and set(by_id) == {r['molecule_id'] for r in new}, 'detail ids differ'
    tautomer = rdMolStandardize.TautomerEnumerator()
    staged_details = []
    for r in new:
        c = r['smiles'].split(';')
        assert 1 <= len(c) <= 25 and all(c), 'bad list ' + r['molecule_id']
        keys = []
        for smiles in c:
            molecule = Chem.MolFromSmiles(smiles)
            assert molecule is not None, 'invalid SMILES ' + r['molecule_id']
            Chem.RemoveStereochemistry(molecule)
            key = Chem.MolToInchiKey(tautomer.Canonicalize(molecule))
            assert key, 'missing metric identity ' + r['molecule_id']
            keys.append(key[:14])
        assert len(set(keys)) == len(keys), 'duplicate metric identities ' + r['molecule_id']
        detail = dict(by_id[r['molecule_id']])
        detail['library_lock'] = bool(detail.get('library_lock') and detail['keys'][0] == keys[0])
        detail.update(smiles=c, keys=keys)
        staged_details.append(detail)
    detail_tmp = WORK/f'molecule_detail.{tag}.tmp'
    detail_tmp.write_text(''.join(json.dumps(d) + '\n' for d in staged_details))
    reread = [json.loads(line) for line in detail_tmp.read_text().splitlines()]
    assert all(r['molecule_id'] == d['molecule_id'] and r['smiles'].split(';') == d['smiles'] for r, d in zip(new, reread)), 'staged CSV/detail mismatch'
    audit_path = WORK/'submission_audit.json'
    audit = json.loads(audit_path.read_text())
    audit['submission_sha256'] = hashlib.sha256(tmp.read_bytes()).hexdigest()
    audit['molecule_detail_sha256'] = hashlib.sha256(detail_tmp.read_bytes()).hexdigest()
    audit_tmp = WORK/f'submission_audit.{tag}.tmp'
    audit_tmp.write_text(json.dumps(audit, indent=1))
    staged = [(tmp, WORK/'submission.csv'), (detail_tmp, details_path), (audit_tmp, audit_path)]
    originals = {target: target.read_bytes() for _, target in staged}
    try:
        for source, target in staged:
            os.replace(source, target)
    except Exception:
        for target, content in originals.items():
            rollback = target.with_name(target.name + '.rollback')
            rollback.write_bytes(content)
            os.replace(rollback, target)
        raise


def _z(vals):
    xs = [v for v in vals if v is not None and _math.isfinite(v)]
    if len(xs) < 2:
        return [0.0]*len(vals)
    mu = sum(xs)/len(xs); sd = _math.sqrt(sum((x-mu)**2 for x in xs)/(len(xs)-1))
    return [((v-mu)/sd) if (v is not None and _math.isfinite(v) and sd > 0) else 0.0 for v in vals]


# environment: one tar, one sha256
_man_p = next(INPUT.rglob('msp_env_manifest.json')); _man = json.loads(_man_p.read_text()); _tar = _man_p.parent/'msp_env.tar'
assert _man['tar_sha256'] == ENV_TAR_SHA and hashlib.file_digest(_tar.open('rb'), 'sha256').hexdigest() == ENV_TAR_SHA, 'msp env tar hash mismatch'
_TMP = Path('/kaggle/tmp'); _TMP.mkdir(exist_ok=True)
with _tarfile.open(_tar) as _tf:
    _tf.extractall(_TMP, filter='data')
_shutil.copy(_man_p, _TMP/'msp_env_manifest.json'); (_TMP/'msp_score.py').write_text(__MSP_SCORE_SRC__)
sys.path.insert(0, str(PINNED)); from rdkit import Chem as _Chem, RDLogger as _RDL; from rdkit.Chem.rdMolDescriptors import CalcMolFormula as _cmf
_RDL.DisableLog('rdApp.*'); _form = {}


def _f(s):
    if s not in _form:
        m = _Chem.MolFromSmiles(s); _form[s] = _cmf(m) if m is not None else None
    return _form[s]


det = [json.loads(l) for l in (WORK/'molecule_detail.jsonl').open()]
import pyarrow.parquet as _pq
_by = {}
for r in _pq.read_table(TEST).to_pylist():
    _by.setdefault(str(r['molecule_id']), []).append(r)
_items = {'ice': [], 'gl': []}; groups_n = 0
for d in det:
    s60 = d['smiles60']; f60 = [_f(s) for s in s60]; cnt = {}
    for f in f60:
        cnt[f] = cnt.get(f, 0) + 1
    cands = list(dict.fromkeys(s for s, f in zip(s60, f60) if f is not None and cnt[f] >= 2)); groups_n += sum(1 for f, c in cnt.items() if f is not None and c >= 2)
    if not cands:
        continue
    for k, r in enumerate(_by.get(str(d['molecule_id']), [])):
        ad = str(r.get('adduct') or '').strip(); mode = str(r.get('ionization_mode') or '').strip().lower()
        ces = [float(x) for x in (r.get('collision_energy_ev') or []) if x is not None and x == x]
        it = {'qid': f"{d['molecule_id']}|{k}", 'gid': str(d['molecule_id']), 'adduct': ad, 'precursor': float(r['precursor_mz']),
              'ce': float(sorted(ces)[len(ces)//2]) if ces else None, 'instrument': str(r.get('instrument_type') or 'Orbitrap'),
              'peaks': [[float(m), float(v)] for m, v in zip(r.get('ms2_mzs') or [], r.get('ms2_normalized_intensities') or [])], 'cands': cands}
        if mode == 'positive' and ad in ('[M+H]+', '[M+Na]+'):
            _items['ice'].append(it)
        if mode == 'positive' and ad == '[M+H]+':
            _items['gl'].append(it)
_meta = {}
MODELS = __MODELS__   # V35a: ('gl', 'ice'); V35b: ('gl',) because ICEBERG crashed on CUDA in the eval kernel (01-12)
_S = {'ice': {}, 'gl': {}}
for _m in MODELS:
    _wd = _TMP/f'v35_{_m}'; _wd.mkdir(exist_ok=True); (_wd/'items.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in _items[_m]))
    _t0 = _time.time()
    _r = subprocess.run([_man['python'], str(_TMP/'msp_score.py'), '--model', _m, '--items', str(_wd/'items.jsonl'), '--out', str(_wd/'scores.jsonl'),
                         '--env', str(_TMP/'msp'), '--work', str(_wd/'work'), '--gpu', '--batch', '64'], capture_output=True, text=True)
    _rep = json.loads((_wd/'scores.report.json').read_text()) if (_wd/'scores.report.json').exists() else {}
    _meta[_m] = {'rc': _r.returncode, 'seconds': round(_time.time()-_t0), 'items': len(_items[_m]), 'n_pairs': _rep.get('n_pairs'), 'n_scored': _rep.get('n_scored'),
                 'unique_predictions': _rep.get('unique_predictions'), 'stderr_tail': (_r.stderr or '')[-1500:]}
    print(json.dumps({_m: _meta[_m]})[:3000], flush=True)
    assert _r.returncode == 0 and _rep.get('n_pairs') and _rep['n_scored'] >= 0.9*_rep['n_pairs'], f'{_m}: scored {_rep.get("n_scored")} of {_rep.get("n_pairs")} pairs (rc {_r.returncode})'
    acc = {}
    for l in (_wd/'scores.jsonl').open():
        x = json.loads(l)
        if x['cos'] is not None:
            acc.setdefault(x['gid'], {}).setdefault(x['smiles'], []).append(x['cos'])
    _S[_m] = {g: {s: sum(v)/len(v) for s, v in dd.items()} for g, dd in acc.items()}
rows = list(_csv.DictReader((WORK/'baseline_submission.csv').open())); dmap = {str(d['molecule_id']): d for d in det}; moved = changed_r1 = 0
for row in rows:
    d = dmap[str(row['molecule_id'])]
    s60, sc = d['smiles60'], d.get('scores60') or [None]*len(d['smiles60']); f60 = [_f(s) for s in s60]
    ice, gl = _S['ice'].get(str(row['molecule_id']), {}), _S['gl'].get(str(row['molecule_id']), {})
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
        fused = [a + .5*b + .5*c for a, b, c in zip(zs, zi, zg)]
        new = [ix[k] for k in sorted(range(len(ix)), key=lambda k: (-fused[k], k))]
        for slot, src in zip(ix, new):
            order[slot] = src
    new_s = [s60[i] for i in order][:25]
    if new_s != d['smiles'][:25]:
        moved += 1; changed_r1 += int(new_s[0] != d['smiles'][0]); row['smiles'] = ';'.join(new_s)
_promote(rows, 'v35')
STATE = {'status': 'applied', 'parity': _parity, 'models': _meta, 'formula_groups': groups_n, 'molecules_changed': moved, 'rank1_changed': changed_r1, 'seconds': round(_time.time()-_t_start),
         'env_tar_sha256': ENV_TAR_SHA, 'baseline_submission_sha256': hashlib.file_digest((WORK/'baseline_submission.csv').open('rb'), 'sha256').hexdigest()}
_aud = json.loads((WORK/'submission_audit.json').read_text()); _aud['v35_iceberg_glacier'] = STATE
_aud['submission_sha256'] = hashlib.file_digest((WORK/'submission.csv').open('rb'), 'sha256').hexdigest()
(WORK/'submission_audit.json').write_text(json.dumps(_aud, indent=1))
print(json.dumps({'v35_iceberg_glacier': {k: v for k, v in STATE.items() if k != 'models'}, 'submission_sha256': _aud['submission_sha256']}))
assert (WORK/'submission.csv').exists()
