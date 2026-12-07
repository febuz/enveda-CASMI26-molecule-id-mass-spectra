"""Track B audit writer: the last code cell of every Track B kernel (Claude, 7 December 2026). Builders import CELL.

Codex review #1914 (bus, 07-12): a Track B guard profile keeps the mandatory audit/detail/policy artefacts, hashes of the
sources actually read, metric-unique output and complete query counts, and records per stage which fallback occurred,
instead of waiving checks. The verbatim public cells write none of the guard artefacts, so this cell writes them from
what the run left behind. It READS submission.csv and never writes it; every error is caught (status 'failed'), so it
cannot fail the scoring rerun. Fields that do not apply to a third-party stack are reported as they are, never faked:
pandas_imported is the truth, the public priors are listed (no pop_keys 0 claim), degraded counts molecules with a
recorded scorer input failure. Input hashes: consumed_receipts only where the consumed path is known (the neural bundles
and the VT scorers resolved by the VT's own rule); everything else is a mounted inventory with no consumption claim
(Codex review #1940).
Writes /kaggle/working/{molecule_detail.jsonl, submission_audit.json, source_policy_report.json, input_hashes.json} and
prints the candidate line, the done line and the source-policy line that submit_own parses. The source policy is the
proposed Track B source_policy.py (source_policy_trackb.patch on the canonical blob), embedded with the frozen registry
and the kernel's references, so the guard's recomputation from kernel-metadata + registry must give the same report.
"""

CELL = r'''# Track B audit writer (Claude 07-12): guard artefacts from what the run left behind. Reads submission.csv, never writes it;
# any error is caught (status 'failed'), so this cell cannot fail the scoring rerun. Nothing is faked: pandas_imported is the
# truth, the public priors are listed, degraded = molecules with a recorded scorer input failure.
TB_AUDIT = __TB_AUDIT__
TB_REFERENCES = __TB_REFERENCES__
TB_REGISTRY = __TB_REGISTRY__
TB_POLICY_SRC = __TB_POLICY_SRC__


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
    def fhash(p):
        h = _h.sha256()
        with open(p, 'rb') as fh:
            for b in iter(lambda: fh.read(8 << 20), b''):
                h.update(b)
        return [_o.path.getsize(p), h.hexdigest()]
    # (a) CONSUMED receipts, only where the consumed path is known: the three neural bundles the K9 stages loaded
    # (PUB_BUNDLE = public anchor, V80_BUNDLE/OURS_BUNDLE = second scorer, tb_own_bundle in ours builds) and the VT scorer
    # checkpoints resolved by the VT's own rule (shortest glob hit below /kaggle/input). Everything else is NOT covered here.
    consumed = {}
    for gname in ('PUB_BUNDLE', 'V80_BUNDLE', 'OURS_BUNDLE'):
        d = globals().get(gname)
        if d and _P(str(d)).is_dir():
            consumed[gname] = {'dir': str(d), 'files': {q.name: fhash(q) for q in sorted(_P(str(d)).iterdir()) if q.is_file()}}
    own = _P(work) / 'tb_own_bundle'
    if own.is_dir():
        consumed['tb_own_bundle'] = {'dir': str(own), 'files': {q.name: fhash(q) for q in sorted(own.iterdir()) if q.is_file()}}
    vt = {}
    for pat, wgt in (globals().get('VT_CFG') or {}).get('NEURAL', []) or []:
        pat = str(pat)
        hits = [pat] if _o.path.isabs(pat) else sorted(_g.glob(f'{inp}/**/{pat}', recursive=True), key=len)
        vt[pat] = {'weight': wgt, 'resolved': hits[0] if hits else None, 'sha': fhash(hits[0]) if hits and _o.path.isfile(hits[0]) else None}
    consumed['vt_neural_resolved_by_vt_rule'] = vt
    # (b) MOUNTED inventory: every model/table file under /kaggle/input up to a cap. Says nothing about consumption.
    mounted, skipped, budget = {}, [], TB_AUDIT['hash_cap_bytes']
    suff = ('.pt', '.pth', '.ckpt', '.bin', '.safetensors', '.txt', '.json', '.npy', '.npz', '.pkl', '.joblib', '.parquet', '.zip')
    for root in sorted(_g.glob(inp + '/*')) + sorted(_g.glob(inp + '/*/*/*')):
        for p in sorted(_P(root).rglob('*')) if _P(root).is_dir() else []:
            if not p.is_file() or not p.name.endswith(suff) or str(p) in mounted:
                continue
            sz = p.stat().st_size
            if sz > budget:
                skipped.append([str(p), sz]); continue
            mounted[str(p)] = fhash(p); budget -= sz
    # (c) per-stage scored coverage from the stage outputs themselves (molecules present / molecules with neural_ok)
    cover = {}
    try:
        import pyarrow.parquet as _pq
        for name in ('frozen_candidate_evidence.parquet', 'neural_public.parquet', 'neural_ours.parquet', 'neural_candidate_features.parquet',
                     'outsider_public.parquet', 'outsider_ours.parquet', 'outsider_neural_features.parquet'):
            q = w / name
            if not q.is_file():
                cover[name] = None; continue
            cols = [c for c in ('molecule_id', 'neural_ok') if c in _pq.read_schema(q).names]
            t = _pq.read_table(q, columns=cols).to_pydict(); mids = [str(x) for x in t.get('molecule_id', [])]
            ok_m = {m for m, k in zip(mids, t.get('neural_ok', [])) if k} if 'neural_ok' in t else None
            cover[name] = {'rows': len(mids), 'molecules': len(set(mids)), 'molecules_neural_ok': len(ok_m) if ok_m is not None else None}
    except Exception as e:
        cover['error'] = repr(e)[:200]
    vl = w / 'vt_lists.json'
    try:
        cover['vt_lists.json'] = {'molecules': len(_j.loads(vl.read_text()))} if vl.is_file() else None
    except Exception as e:
        cover['vt_lists.json'] = {'unreadable': type(e).__name__}
    sub_sha = _h.sha256(sub.read_bytes()).hexdigest()
    # the competition's own sample (base v1 on Kaggle found no unique hit with glob('**'); the competition mount is explicit)
    comp = 'enveda-CASMI26-molecule-id-mass-spectra'
    samples = [str(q) for q in (_P(inp) / 'competitions' / comp / 'sample_submission.csv', _P(inp) / comp / 'sample_submission.csv') if q.is_file()]
    if not samples:
        samples = sorted({str(q) for q in _P(inp).rglob('sample_submission.csv') if q.with_name('test.parquet').is_file()})
    exp_ids = [r['molecule_id'] for r in _c.DictReader(open(samples[0], encoding='utf-8-sig', newline=''))] if samples else None
    ids_exact = exp_ids is not None and len(ids) == len(set(ids)) == len(exp_ids) == len(set(exp_ids)) and set(ids) == set(exp_ids) and all(ids)
    ok = ids_exact and n_bad_count == 0 and n_bad_smiles == 0 and n_dup == 0
    audit = {'status': 'passed' if ok else 'failed', 'molecules': len(rows), 'ids_match_sample_exactly': ids_exact,
             'expected_molecules_sample': len(exp_ids) if exp_ids is not None else None, 'sample_paths': samples, 'submission_sha256': sub_sha,
             'stage_coverage': cover, 'consumed_receipts': consumed,
             'degraded': len(degraded_ids), 'degraded_molecule_ids': degraded_ids[:500], 'degraded_sources': {k: len(v) for k, v in fails.items()},
             'full_limit': 0, 'full_limit_note': 'not applicable: the Track B stack has no candidate-limit fallback',
             'rows_bad_count': n_bad_count, 'rows_bad_smiles': n_bad_smiles, 'rows_metric_duplicates': n_dup,
             'rdkit_version': rdBase.rdkitVersion, 'is_rerun': rerun, 'label': TB_AUDIT['label'], 'track': 'B',
             'pandas_imported': 'pandas' in _s.modules, 'pandas_scope': TB_AUDIT['pandas_scope'],
             'priors': TB_AUDIT['priors'], 'log_markers': log_marks, 'builder': 'claude', 'audit_seconds': round(_t.time() - t0, 1)}
    (w / 'submission_audit.json').write_text(_j.dumps(audit, indent=1), encoding='utf-8')
    (w / 'input_hashes.json').write_text(_j.dumps({'inputs_attached': sorted(_o.listdir(inp)) if _o.path.isdir(inp) else [],
                                                   'consumed_receipts': consumed,
                                                   'mounted_inventory': mounted, 'mounted_inventory_skipped_over_cap': skipped,
                                                   'mounted_inventory_note': 'mounted files, NOT a consumption claim; consumed coverage beyond consumed_receipts is unknown'},
                                                  indent=1), encoding='utf-8')
    # source policy: the embedded (proposed Track B) source_policy.py on the embedded frozen registry and this kernel's inputs;
    # the guard recomputes the same report from kernel-metadata + registry and requires equality
    import types as _ty
    _pm = _ty.ModuleType('tb_source_policy'); exec(compile(TB_POLICY_SRC, 'tb_source_policy', 'exec'), _pm.__dict__)
    try:
        pol = _pm.validate_sources(TB_REFERENCES, TB_REGISTRY)
    except ValueError as e:
        pol = {'source_policy': 'refused', 'error': str(e)[:300]}
    (w / 'source_policy_report.json').write_text(_j.dumps(pol, indent=1), encoding='utf-8')
    print(_j.dumps(pol), flush=True)
    print(_j.dumps({'stage': 'done', 'status': audit['status'], 'molecules': len(rows), 'degraded': audit['degraded'], 'full_limit': 0,
                    'pop_keys': None, 'w_pop': None, 'priors': 'public stack priors, see submission_audit.json',
                    'pandas_imported': audit['pandas_imported'], 'submission_sha256': sub_sha, 'track': 'B'}), flush=True)
    print('[tb-audit]', _j.dumps({k: audit[k] for k in ('status', 'molecules', 'ids_match_sample_exactly', 'degraded', 'rows_metric_duplicates', 'rdkit_version', 'stage_coverage')}),
          'consumed', sorted(consumed), 'mounted', len(mounted), 'files', flush=True)


try:
    _tb_audit_writer()
except Exception as _tb_e:
    print('[tb-audit] failed (submission.csv untouched):', repr(_tb_e)[:300], flush=True)
'''


def patched_policy_text(repo, base_blob, patch_path):
    """Canonical source_policy.py (git blob) + source_policy_trackb.patch, as text (nothing written to the repo)."""
    import subprocess, tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / 'source_policy.py'
        base.write_text(subprocess.check_output(['git', 'cat-file', '-p', base_blob], cwd=repo, text=True))
        new = Path(td) / 'patched.py'
        subprocess.run(['patch', '-s', '-o', str(new), str(base), str(patch_path)], check=True, capture_output=True)
        return new.read_text()


def cell(label, registry, references, policy_src):
    import hashlib, json
    reg_sha = hashlib.sha256((json.dumps(registry, indent=2, sort_keys=True) + '\n').encode()).hexdigest()
    cfg = {'label': label, 'registry_sha256': reg_sha, 'hash_cap_bytes': 20 * 1024 ** 3,
           'pandas_scope': 'third-party cells copied verbatim from the public notebook (manifest-bound); the Track B cells use none',
           'priors': ['dmitriigluzdov/casmi26-pubchem-popularity-prior (public pipeline)', 'K13 DocPrior / mass lead (public)',
                      'VT route prior vt_lp_e1.npy (ishankarnick/casmi26-vtlp)']}
    src = (CELL.replace('__TB_AUDIT__', json.dumps(cfg)).replace('__TB_REFERENCES__', json.dumps(references))
           .replace('__TB_REGISTRY__', repr(json.loads(json.dumps(registry)))).replace('__TB_POLICY_SRC__', repr(policy_src)))
    compile(src, 'tb_audit_writer', 'exec')
    return src
