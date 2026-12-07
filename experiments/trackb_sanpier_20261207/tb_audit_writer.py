"""Track B audit writer: the last code cell of every Track B kernel (Claude, 7 December 2026). Builders import CELL.

Codex review #1914 (bus, 07-12): a Track B guard profile keeps the mandatory audit/detail/policy artefacts, hashes of the
sources actually read, metric-unique output and complete query counts, and records per stage which fallback occurred,
instead of waiving checks. The verbatim public cells write none of the guard artefacts, so this cell writes them from
what the run left behind. It READS submission.csv and never writes it; every error is caught (status 'failed'), so it
cannot fail the scoring rerun. Fields that do not apply to a third-party stack are reported as they are, never faked:
pandas_imported is the truth, the public priors are listed (no pop_keys 0 claim), degraded counts molecules with a
recorded scorer input failure.
Writes /kaggle/working/{molecule_detail.jsonl, submission_audit.json, source_policy_report.json} and prints the
candidate line and the done line that submit_own.pass_criteria parses.
"""

CELL = r'''# Track B audit writer (Claude 07-12): guard artefacts from what the run left behind. Reads submission.csv, never writes it;
# any error is caught (status 'failed'), so this cell cannot fail the scoring rerun. Nothing is faked: pandas_imported is the
# truth, the public priors are listed, degraded = molecules with a recorded scorer input failure.
TB_AUDIT = __TB_AUDIT__


def _tb_audit_writer(work='/kaggle/working', inp='/kaggle/input'):
    import csv as _c, glob as _g, hashlib as _h, json as _j, os as _o, sys as _s, time as _t
    from pathlib import Path as _P
    w = _P(work); sub = w / 'submission.csv'; t0 = _t.time()
    rerun = bool(globals().get('IS_RERUN'))
    print(_j.dumps({'candidate': TB_AUDIT['label'], 'rerun': rerun, 'winner': TB_AUDIT['label'], 'track': 'B'}), flush=True)
    rows = list(_c.DictReader(sub.open(encoding='utf-8-sig', newline='')))
    from rdkit import Chem, RDLogger, rdBase
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*'); te = rdMolStandardize.TautomerEnumerator(); cache = {}

    def key(smi):   # the metric identity (and submit_own.audit_kernel_output's): RemoveStereo -> canonical tautomer -> IK14
        if smi not in cache:
            m = Chem.MolFromSmiles(smi)
            if m is None:
                cache[smi] = None
            else:
                Chem.RemoveStereochemistry(m); m = te.Canonicalize(m); k = Chem.MolToInchiKey(m); cache[smi] = k[:14] if k else None
        return cache[smi]
    n_bad_count = n_bad_smiles = n_dup = 0; ids = []
    tmp = w / 'molecule_detail.jsonl.tmp'
    with tmp.open('w', encoding='utf-8') as f:
        for r in rows:
            g = r['smiles'].split(';') if r.get('smiles') else []
            ks = [key(x) for x in g]; ids.append(r['molecule_id'])
            n_bad_count += not (1 <= len(g) <= 25); n_bad_smiles += any(k is None for k in ks)
            n_dup += len([k for k in ks if k]) != len({k for k in ks if k})
            f.write(_j.dumps({'molecule_id': r['molecule_id'], 'smiles': g, 'keys': ks}) + '\n')
    tmp.replace(w / 'molecule_detail.jsonl')
    # per-stage fallbacks recorded by the run itself
    fails = {}
    for p in sorted(w.glob('*.errors.json')):
        try:
            fails[p.name] = sorted({str(e.get('molecule_id')) for e in _j.loads(p.read_text()) if isinstance(e, dict)})
        except Exception as e:
            fails[p.name] = ['unreadable: ' + type(e).__name__]
    degraded_ids = sorted(set().union(*fails.values())) if fails else []
    markers = ('Traceback', 'FAILED', 'fallback', 'kept at baseline', 'skipped')
    log_marks = {}
    for p in sorted(list(w.glob('*.log')) + list(w.glob('*/*.log'))):
        try:
            txt = p.read_text(errors='replace')
        except Exception:
            continue
        hit = {m: txt.count(m) for m in markers if m in txt}
        if hit:
            log_marks[str(p.relative_to(w))] = hit
    # hashes of the weight/model/table files actually mounted for the registry's inputs (hash-on-read, capped)
    hashed, skipped, budget = {}, [], TB_AUDIT['hash_cap_bytes']
    suff = ('.pt', '.pth', '.ckpt', '.bin', '.safetensors', '.txt', '.json', '.npy', '.npz', '.pkl', '.joblib', '.parquet', '.zip')
    for root in sorted(_g.glob(inp + '/*')) + sorted(_g.glob(inp + '/*/*/*')):
        for p in sorted(_P(root).rglob('*')) if _P(root).is_dir() else []:
            if not p.is_file() or not p.name.endswith(suff) or str(p) in hashed:
                continue
            sz = p.stat().st_size
            if sz > budget:
                skipped.append([str(p), sz]); continue
            h = _h.sha256()
            with p.open('rb') as fh:
                for b in iter(lambda: fh.read(8 << 20), b''):
                    h.update(b)
            hashed[str(p)] = [sz, h.hexdigest()]; budget -= sz
    sub_sha = _h.sha256(sub.read_bytes()).hexdigest()
    samples = [x for x in _g.glob(inp + '/**/sample_submission.csv', recursive=True) if _P(x).with_name('test.parquet').is_file()]
    n_exp = sum(1 for _ in _c.DictReader(open(samples[0], encoding='utf-8-sig', newline=''))) if len(samples) == 1 else None
    ok = (len(rows) == len(set(ids)) and n_exp is not None and len(rows) == n_exp and n_bad_count == 0 and n_bad_smiles == 0 and n_dup == 0)
    audit = {'status': 'passed' if ok else 'failed', 'molecules': len(rows), 'expected_molecules_sample': n_exp, 'submission_sha256': sub_sha,
             'degraded': len(degraded_ids), 'degraded_molecule_ids': degraded_ids[:500], 'degraded_sources': {k: len(v) for k, v in fails.items()},
             'full_limit': 0, 'full_limit_note': 'not applicable: the Track B stack has no candidate-limit fallback',
             'rows_bad_count': n_bad_count, 'rows_bad_smiles': n_bad_smiles, 'rows_metric_duplicates': n_dup,
             'rdkit_version': rdBase.rdkitVersion, 'is_rerun': rerun, 'label': TB_AUDIT['label'], 'track': 'B',
             'pandas_imported': 'pandas' in _s.modules, 'pandas_scope': TB_AUDIT['pandas_scope'],
             'priors': TB_AUDIT['priors'], 'log_markers': log_marks, 'builder': 'claude', 'audit_seconds': round(_t.time() - t0, 1)}
    (w / 'submission_audit.json').write_text(_j.dumps(audit, indent=1), encoding='utf-8')
    pol = {'source_policy': TB_AUDIT['policy_status'], 'profile': 'trackb_owner_exception_sanpier (proposal; owner syncs guard inputs)',
           'registry_sha256': TB_AUDIT['registry_sha256'], 'inputs_attached': sorted(_o.listdir(inp)) if _o.path.isdir(inp) else [],
           'hashed_files': hashed, 'hash_skipped_over_cap': skipped}
    (w / 'source_policy_report.json').write_text(_j.dumps(pol, indent=1), encoding='utf-8')
    print(_j.dumps({'stage': 'done', 'status': audit['status'], 'molecules': len(rows), 'degraded': audit['degraded'], 'full_limit': 0,
                    'pop_keys': None, 'w_pop': None, 'priors': 'public stack priors, see submission_audit.json',
                    'pandas_imported': audit['pandas_imported'], 'submission_sha256': sub_sha, 'track': 'B'}), flush=True)
    print('[tb-audit]', _j.dumps({k: audit[k] for k in ('status', 'molecules', 'degraded', 'rows_metric_duplicates', 'rdkit_version')}),
          'hashed', len(hashed), 'files', flush=True)


try:
    _tb_audit_writer()
except Exception as _tb_e:
    print('[tb-audit] failed (submission.csv untouched):', repr(_tb_e)[:300], flush=True)
'''


def cell(label, registry_sha256, policy_status='pending_trackb_profile'):
    import json
    cfg = {'label': label, 'registry_sha256': registry_sha256, 'policy_status': policy_status, 'hash_cap_bytes': 20 * 1024 ** 3,
           'pandas_scope': 'third-party cells copied verbatim from the public notebook (manifest-bound); the Track B cells use none',
           'priors': ['dmitriigluzdov/casmi26-pubchem-popularity-prior (public pipeline)', 'K13 DocPrior / mass lead (public)',
                      'VT route prior vt_lp_e1.npy (ishankarnick/casmi26-vtlp)']}
    src = CELL.replace('__TB_AUDIT__', json.dumps(cfg))
    compile(src, 'tb_audit_writer', 'exec')
    return src
