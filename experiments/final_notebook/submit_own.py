"""Official submission of one zero-trust final-notebook version (own inputs only), with log pre-checks and a receipt.

Pre-checks (all must pass, else nothing is submitted):
  1. kernel version COMPLETE; its commit log shows: commit mode (rerun false), the expected winner, a passed 'done'
     report for all molecules with zero degraded rows and full_limit 0, the expected prior setting, no pandas,
     no Traceback, and no zero-trust violation;
  2. downloaded kernel artifacts match the official sample IDs, the molecule detail, audit hash, and source policy;
  3. the kernel metadata attaches no third-party dataset;
  4. fewer than 5 submissions today (UTC); the window is recorded in the receipt before the score exists;
  5. Contingency 1 (race & dedup): exclusive flock + no duplicate (kernel, version)/notebook_sha256/label +
     uncontested AgentBus claim by --agent >= --claim-wait-minutes (default 10 min) old;
  6. Contingency 2 (own build & role separation): mandatory --agent <claude|codex|gemini|zcode>,
     builder == --agent (unless explicit verified --handoff-offset from builder on AgentBus), and reviewer != --agent.
  7. --profile trackb (owner 07-12: the sanpier stack in at most 1 of the 2 finals; Codex design review bus #1914):
     only for a notebook sha listed in experiments/registry/trackb_kernel_allowlist.json by a reviewer who is neither
     --agent nor the builder.
     It replaces exactly three default checks and keeps every other one (see trackb_profile below).
Usage: python submit_own.py --agent gemini --kernel develuse/casmi26-v24-x --version 1 --winner R+fp --window 0.35,0.38
       --authorization "<owner words>" --label V24 [--handoff-offset N] [--claim-wait-minutes 10] [--profile trackb] [--dry-run]
"""
from pathlib import Path
import argparse, csv, datetime, hashlib, json, re, sys
COMP = 'enveda-CASMI26-molecule-id-mass-spectra'; ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
from submit_fusion import kernel_log   # noqa: E402  (single-call log fetch, avoids the 429-prone output listing)
from submission_guards import (   # noqa: E402
    VALID_AGENTS,
    acquire_submit_lock,
    check_builder_ownership,
    check_bus_claim,
    check_no_duplicate,
    check_reviewer_separation,
    detect_builder_agent,
    estimate_rerun_from_commit,
    file_sha256,
    load_bus_messages,
)


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def pass_criteria(text, winner, molecules, expect_prior=False):
    # The notebook emits a candidate configuration object whose first key is
    # "candidate" (not "rerun"). Parse JSON log lines and select the first
    # configuration record explicitly, rather than depending on key order.
    head = {}
    for line in text.splitlines():
        if line.startswith('{'):
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if 'candidate' in item and 'rerun' in item:
                head = item
                break
    done = {}
    for line in text.splitlines():
        if '"stage": "done"' in line:
            try:
                done = json.loads(line[line.index('{'):])
            except (ValueError, json.JSONDecodeError):
                pass
    try:
        no_degraded_fallback = int(done.get('degraded')) == 0
        no_full_limit = int(done.get('full_limit')) == 0
    except (TypeError, ValueError):
        no_degraded_fallback = no_full_limit = False
    return {'commit_mode': head.get('rerun') is False, 'winner_logged': f'"winner": "{winner}"' in text,
            'done_passed': done.get('status') == 'passed', 'all_molecules': done.get('molecules') == molecules,
            'no_degraded_fallback': no_degraded_fallback, 'no_full_limit': no_full_limit,
            **({'own_prior_loaded': (done.get('pop_keys') or 0) > 0 and abs(float(done.get('w_pop') or 0)-.15) < 1e-9} if expect_prior else {'no_prior': done.get('pop_keys') == 0}), 'no_pandas': done.get('pandas_imported') is False,
            'no_traceback': 'Traceback' not in text, 'zero_trust_guard': 'zero-trust violation' not in text}, done


TRACKB_ALLOWLIST = ROOT/'experiments/registry/trackb_kernel_allowlist.json'
PANDAS_IMPORT = re.compile(r'^\s*(import\s+pandas\b|from\s+pandas\b)|import\s+[\w ,]*\bpandas\b', re.M)


def trackb_profile(a, nb_path, nb_sha, build_manifest, meta, done, allowlist):
    """Track B profile: exact reviewed notebook SHAs only, no global relaxation (Codex review #1914).

    Replaces exactly three default checks; every other check (commit mode, winner, done passed for all molecules, degraded 0,
    full_limit 0, no Traceback, source policy logged == recomputed, kernel output audit, recipe contract, contingencies)
    stays unchanged:
    * no_third_party_dataset -> trackb_inputs_in_inventory: third-party inputs on the allowlist or in the frozen sanpier
      inventory (source_policy.SANPIER_INVENTORY, proposal source_policy_trackb.patch);
    * no_pandas -> trackb_cells_manifest_bound: every code cell is a verbatim third-party cell listed in the build manifest
      (external_code_cells, sha256) or a Track B cell (id tb-*, listed in trackb_cells) that does not import pandas;
    * no_prior / own_prior_loaded -> trackb_priors_declared: the public priors are declared in the done line (pop_keys null).
    Plus: the notebook sha is in the reviewed Track B allowlist for this kernel and label, entered by a reviewer who is
    neither --agent nor the build manifest's builder (also under a handoff), and the build manifest marks track B for this
    exact notebook.
    """
    from source_policy import SANPIER_INVENTORY
    entry = json.loads(TRACKB_ALLOWLIST.read_text(encoding='utf-8')).get('kernels', {}).get(nb_sha) or {}
    nb = json.loads(nb_path.read_text(encoding='utf-8'))
    src = lambda c: ''.join(c['source']) if isinstance(c['source'], list) else c['source']
    sh = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()
    ext = {x['index']: x['sha256'] for x in build_manifest.get('external_code_cells', [])}
    tbc = {x['index']: x['sha256'] for x in build_manifest.get('trackb_cells', [])}
    unbound, tb_pandas = [], []
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] != 'code':
            continue
        h = sh(src(c))
        if ext.get(i) == h:
            continue
        if tbc.get(i) == h and str(c.get('id', '')).startswith('tb-'):
            if PANDAS_IMPORT.search(src(c)):
                tb_pandas.append(i)
            continue
        unbound.append(i)
    third = [d for d in meta['dataset_sources'] + meta['kernel_sources'] if not d.startswith('develuse/')]
    checks = {
        'trackb_exact_sha_reviewed': bool(entry) and entry.get('kernel') == a.kernel and entry.get('label') == a.label
                                     and bool(build_manifest.get('builder'))
                                     and entry.get('reviewer') not in (None, '', a.agent, build_manifest.get('builder')),
        'trackb_manifest_matches': build_manifest.get('track') == 'B' and build_manifest.get('notebook_sha256') == nb_sha,
        'trackb_inputs_in_inventory': all(d in allowlist or d in SANPIER_INVENTORY for d in third),
        'trackb_cells_manifest_bound': bool(ext) and not unbound and not tb_pandas,
        'trackb_priors_declared': bool(done.get('priors')) and done.get('pop_keys') is None,
    }
    info = {'allowlist_entry': entry, 'third_party_inputs': third, 'unbound_code_cells': unbound, 'tb_cells_importing_pandas': tb_pandas,
            'replaced_default_checks': ['no_third_party_dataset', 'no_pandas', 'no_prior/own_prior_loaded']}
    return checks, info


def find_kernel_metadata(kernel):
    """Resolve the exact registered kernel ID, independent of its local folder slug."""
    candidates = []
    for path in sorted((ROOT/'experiments').rglob('kernel-metadata.json')):
        try:
            meta = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError):
            continue
        if meta.get('id') != kernel:
            continue
        code_file = meta.get('code_file')
        notebook = path.parent / code_file if isinstance(code_file, str) else None
        if notebook is None or not notebook.is_file():
            continue
        actual_sha = file_sha256(notebook)
        manifest_path = path.parent / 'build_manifest.json'
        expected_sha = None
        if manifest_path.is_file():
            try:
                expected_sha = json.loads(manifest_path.read_text(encoding='utf-8')).get('generated_notebook_sha256')
            except (OSError, json.JSONDecodeError):
                continue
        candidates.append((path, actual_sha, expected_sha))

    verified = [path for path, actual, expected in candidates if expected and expected == actual]
    if len(verified) == 1:
        return verified[0]
    if len(verified) > 1:
        raise SystemExit(f'Ambiguous exact kernel metadata for {kernel}: {[str(p) for p in verified]}')

    unmanifested = [path for path, _actual, expected in candidates if not expected]
    if len(candidates) == 1 and len(unmanifested) == 1:
        return unmanifested[0]
    if not candidates:
        raise SystemExit(f'No local kernel metadata with exact id {kernel!r} and an existing code_file')
    raise SystemExit(f'No unique notebook-hash-verified metadata for {kernel}: {[str(p) for p, _a, _e in candidates]}')


def audit_kernel_output(api, kernel, competition, destination, molecules):
    """Cross-check the completed kernel bundle against official input IDs and its own audit artifacts."""
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    files, next_page = api.kernels_output(kernel, str(destination), force=True, quiet=True)
    by_name = {Path(name).name: Path(name) for name in files}
    required = {'submission.csv', 'submission_audit.json', 'molecule_detail.jsonl'}
    missing = sorted(required - set(by_name))
    if next_page or missing:
        raise ValueError(f'Incomplete kernel output bundle: missing={missing}, more_pages={bool(next_page)}')

    submission_path = by_name['submission.csv']
    audit = json.loads(by_name['submission_audit.json'].read_text(encoding='utf-8'))
    policy_path = next((by_name[n] for n in ('source_policy_report.json', 'source_policy_audit.json') if n in by_name), None)
    if policy_path is None:
        raise ValueError('Kernel output bundle has no source-policy audit artifact')
    policy = json.loads(policy_path.read_text(encoding='utf-8'))

    reference_dir = destination / 'competition_reference'
    reference_dir.mkdir(parents=True, exist_ok=True)
    api.competition_download_file(competition, 'sample_submission.csv', str(reference_dir),
                                  force=True, quiet=True, unzip=True)
    reference_path = reference_dir / 'sample_submission.csv'
    if not reference_path.is_file():
        raise ValueError('Could not retrieve official sample_submission.csv')

    def csv_records(path):
        with path.open('r', encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != ['molecule_id', 'smiles']:
                raise ValueError(f'Unexpected CSV header in {path.name}: {reader.fieldnames}')
            return list(reader)

    expected_rows = csv_records(reference_path)
    output_rows = csv_records(submission_path)
    expected_ids = [row.get('molecule_id', '') for row in expected_rows]
    output_ids = [row.get('molecule_id', '') for row in output_rows]
    ids_match = (len(expected_rows) == molecules and len(output_rows) == molecules
                 and all(expected_ids) and len(expected_ids) == len(set(expected_ids))
                 and len(output_ids) == len(set(output_ids)) and set(output_ids) == set(expected_ids))

    detail = {}
    with by_name['molecule_detail.jsonl'].open('r', encoding='utf-8') as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            mid = row.get('molecule_id')
            if not mid or mid in detail:
                raise ValueError('Duplicate or empty molecule_id in molecule_detail.jsonl')
            detail[mid] = row

    candidate_counts = []
    smiles_valid = True
    metric_unique = True
    details_match = len(detail) == molecules and set(detail) == set(output_ids)
    rdkit_version = None
    try:
        import rdkit
        from rdkit import Chem, RDLogger
        from rdkit.Chem.MolStandardize import rdMolStandardize
        RDLogger.DisableLog('rdApp.*')
        rdkit_version = rdkit.__version__
        if rdkit_version != '2026.03.3':
            raise ValueError(f'RDKit version mismatch: {rdkit_version}')
        tautomer = rdMolStandardize.TautomerEnumerator()
        identity_cache = {}
        for row in output_rows:
            mid = row['molecule_id']
            guesses = row['smiles'].split(';') if row.get('smiles') else []
            candidate_counts.append(len(guesses))
            drow = detail.get(mid, {})
            listed = drow.get('smiles')
            stored_keys = drow.get('keys')
            if not (1 <= len(guesses) <= 25) or any(not s.strip() for s in guesses):
                smiles_valid = False
                metric_unique = False
                continue
            if guesses != listed or not isinstance(stored_keys, list) or len(stored_keys) != len(guesses):
                details_match = False
                continue
            computed_keys = []
            for smi in guesses:
                if smi not in identity_cache:
                    mol = Chem.MolFromSmiles(smi)
                    if mol is None:
                        identity_cache[smi] = None
                    else:
                        Chem.RemoveStereochemistry(mol)
                        mol = tautomer.Canonicalize(mol)
                        key = Chem.MolToInchiKey(mol)
                        identity_cache[smi] = key[:14] if key else None
                computed_keys.append(identity_cache[smi])
            if any(not key for key in computed_keys):
                smiles_valid = False
                metric_unique = False
            elif computed_keys != stored_keys:
                details_match = False
            if len(computed_keys) != len(set(computed_keys)):
                metric_unique = False
    except Exception as exc:
        raise ValueError(f'RDKit output validation failed: {type(exc).__name__}: {exc}') from exc

    digest = hashlib.sha256(submission_path.read_bytes()).hexdigest()
    checks = {
        'output_ids_match_official_sample': ids_match,
        'output_detail_matches_csv': details_match,
        'output_smiles_valid_rdkit_2026_03_3': smiles_valid and rdkit_version == '2026.03.3',
        'output_metric_keys_unique': metric_unique,
        'output_candidate_counts_1_to_25': len(candidate_counts) == molecules and all(1 <= n <= 25 for n in candidate_counts),
        'output_hash_matches_kernel_audit': audit.get('submission_sha256') == digest,
        'output_audit_passed': audit.get('status') == 'passed' and audit.get('molecules') == molecules,
        'output_no_degraded_fallback': audit.get('degraded') == 0,
        'output_no_full_limit': audit.get('full_limit') == 0,
        'output_source_policy_passed': policy.get('source_policy') == 'passed',
    }
    summary = {'downloaded_files': sorted(by_name), 'submission_sha256': digest,
               'official_sample_ids': len(expected_ids), 'output_rows': len(output_rows),
               'detail_rows': len(detail), 'candidate_count_min': min(candidate_counts) if candidate_counts else None,
               'candidate_count_max': max(candidate_counts) if candidate_counts else None,
               'rdkit_version': rdkit_version, 'submission_audit': audit, 'source_policy': policy}
    return checks, summary


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for n in ('kernel', 'winner', 'window', 'authorization', 'label'):
        p.add_argument('--'+n, required=True)
    p.add_argument('--agent', required=True, choices=VALID_AGENTS, help='Submitting agent identity (Contingency 2)')
    p.add_argument('--handoff-offset', type=int, default=None, help='Verified AgentBus handoff offset from builder to --agent')
    p.add_argument('--claim-wait-minutes', type=float, default=10.0, help='Minimum AgentBus claim age in minutes before live submit')
    p.add_argument('--version', type=int, required=True); p.add_argument('--molecules', type=int, default=400); p.add_argument('--expect-prior', action='store_true'); p.add_argument('--dry-run', action='store_true')
    p.add_argument('--profile', choices=['default', 'trackb'], default='default', help='trackb: reviewed exact-SHA Track B kernels only (see trackb_profile)')
    a = p.parse_args()
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate(); slug = a.kernel.split('/')[1]
    out = ROOT/'reports/official_submission'/slug; out.mkdir(parents=True, exist_ok=True)
    versioned_kernel = f'{a.kernel}/{a.version}'
    status = str(api.kernels_status(versioned_kernel).status).split('.')[-1]
    assert status == 'COMPLETE', f'kernel not complete ({status})'
    text = kernel_log(api, versioned_kernel); (out/f'v{a.version}_commit_log.txt').write_text(text)
    checks, done = pass_criteria(text, a.winner, a.molecules, a.expect_prior)
    policy_lines = [line for line in text.splitlines() if line.startswith('{') and '"source_policy"' in line]
    policies = [json.loads(line) for line in policy_lines]
    checks['source_policy_passed'] = bool(policies) and policies[-1].get('source_policy') == 'passed'
    metadata_path = find_kernel_metadata(a.kernel)
    meta = json.loads(metadata_path.read_text())
    nb_path = metadata_path.parent / meta['code_file']
    nb_sha = file_sha256(nb_path) if nb_path.is_file() else ''
    # Owner decision 03-12 (AUDIT 912e90f): third-party inputs only when named in the reviewed allowlist; everything else still fails.
    _allow = json.loads((ROOT/'experiments/registry/third_party_allowlist.json').read_text())['allowed']
    _third = [d for d in meta['dataset_sources'] + meta['kernel_sources'] if not d.startswith('develuse/')]
    checks['no_third_party_dataset'] = all(d in _allow for d in _third)
    third_party_used = {d: _allow[d] for d in _third if d in _allow}
    from source_policy import validate_sources
    # Validate against the registry frozen with this exact candidate build. The
    # shared registry can lag a candidate-specific asset registration; silently
    # substituting it would either reject a reviewed build or invite a bypass.
    manifest_path = metadata_path.parent / 'build_manifest.json'
    registry_path = metadata_path.parent / 'source_registry.json'
    if not manifest_path.is_file() or not registry_path.is_file():
        raise SystemExit('Candidate build manifest or frozen source registry is missing')
    build_manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    registry_bytes = registry_path.read_bytes()
    actual_registry_sha = hashlib.sha256(registry_bytes).hexdigest()
    if actual_registry_sha != build_manifest.get('registry_sha256'):
        raise SystemExit('Candidate source registry hash differs from its build manifest')
    declared_registry = build_manifest.get('registry_path')
    if declared_registry and Path(declared_registry).as_posix() != registry_path.relative_to(ROOT).as_posix():
        raise SystemExit('Candidate source registry path differs from its build manifest')
    registry = json.loads(registry_bytes)
    references = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:'+c for c in meta['competition_sources']]
    expected_policy = validate_sources(references, registry)
    snapshot_policy=None
    if policies and policies[-1] != expected_policy:
        from submission_policy_snapshot import validate_snapshot_policy
        snapshot_policy=validate_snapshot_policy(nb_path,references,registry,policies[-1])
        checks['source_policy_matches_inputs']=snapshot_policy['matches_logged_snapshot']
        checks['source_policy_approvals_unchanged']=snapshot_policy['reachable_approvals_unchanged']
    else:
        checks['source_policy_matches_inputs'] = bool(policies) and policies[-1] == expected_policy
    trackb_info = None
    if a.profile == 'trackb':
        if a.expect_prior:
            raise SystemExit('--profile trackb declares the public priors; --expect-prior does not apply')
        tb_checks, trackb_info = trackb_profile(a, nb_path, nb_sha, build_manifest, meta, done, _allow)
        for k in ('no_third_party_dataset', 'no_pandas', 'no_prior', 'own_prior_loaded'):
            checks.pop(k, None)
        checks.update(tb_checks)
        third_party_used = {d: _allow.get(d, 'sanpier inventory (owner exception 07-12, Track B)') for d in trackb_info['third_party_inputs']}

    output_dir = out / f'v{a.version}_kernel_output'
    try:
        output_checks, output_audit = audit_kernel_output(api, versioned_kernel, COMP, output_dir, a.molecules)
        output_checks['kernel_output_audit_complete'] = True
    except Exception as exc:
        output_checks = {'kernel_output_audit_complete': False}
        output_audit = {'error': f'{type(exc).__name__}: {str(exc)[:500]}'}
    checks.update(output_checks)
    # Owner1916: all V39a* releases require matching training/runtime recipes,
    # the full incumbent and real paired production-feature evidence.
    from v39a_recipe_guard import check_recipe_contract
    recipe_checks, recipe_details = check_recipe_contract(
        folder=metadata_path.parent, build_manifest=build_manifest, metadata=meta,
        kernel=a.kernel, version=a.version, label=a.label, notebook_sha256=nb_sha,
        output_audit=output_audit)
    checks.update(recipe_checks)

    def evaluate_contingencies(live_subs):
        bus_msgs = load_bus_messages()
        audit_candidates = [metadata_path.parent/'build_manifest.json'] + list((metadata_path.parent).glob('*audit*.json')) + list((ROOT/'reports').glob(f'*{slug}*/submission_audit.json'))
        builder, builder_src = detect_builder_agent(meta=meta, slug=slug, nb_sha=nb_sha, label=a.label, bus_messages=bus_msgs, audit_files=audit_candidates)
        ok_dup, dup_info = check_no_duplicate(kernel=a.kernel, version=a.version, nb_sha=nb_sha, label=a.label,
                                              receipts_root=ROOT/'reports/official_submission', live_submissions=live_subs)
        ok_claim, claim_info = check_bus_claim(agent=a.agent, slug=slug, nb_sha=nb_sha, label=a.label,
                                               bus_messages=bus_msgs, now_utc=now(), min_wait_minutes=a.claim_wait_minutes)
        ok_builder, builder_info = check_builder_ownership(agent=a.agent, builder=builder, builder_source=builder_src,
                                                           handoff_offset=a.handoff_offset, slug=slug, nb_sha=nb_sha,
                                                           label=a.label, bus_messages=bus_msgs)
        ok_rev, rev_info = check_reviewer_separation(agent=a.agent, builder=builder, slug=slug, nb_sha=nb_sha,
                                                     label=a.label, bus_messages=bus_msgs, reports_root=ROOT/'reports')
        c_checks = {
            'no_duplicate_submission': ok_dup,
            'builder_matches_submitter': ok_builder,
            'reviewer_not_submitter': ok_rev,
            'bus_claim_verified': ok_claim,
        }
        c_details = {'duplicate': dup_info, 'builder': builder_info, 'reviewer': rev_info, 'bus_claim': claim_info}
        return c_checks, c_details

    lo, hi = (float(x) for x in a.window.split(','))
    runtime_proj = estimate_rerun_from_commit(done)
    if a.dry_run:
        all_subs = api.competition_submissions(COMP)
        today = [s for s in all_subs if getattr(s, 'date', None) and s.date.date() == now().date()]
        checks['daily_quota_available'] = len(today) < 5
        c_checks, c_details = evaluate_contingencies(today)
        checks.update(c_checks)
        pre = {'utc': now().isoformat(), 'agent': a.agent, 'label': a.label, 'kernel': a.kernel, 'kernel_version': a.version,
               'notebook_sha256': nb_sha, 'checks': checks, 'contingency_details': c_details, 'runtime_projection': runtime_proj,
               'done_report': done, 'kernel_output_audit': output_audit,
               'inputs': meta['dataset_sources'] + meta['kernel_sources'], 'submissions_today_before': len(today),
               'predicted_public_lb_window': [lo, hi], 'third_party_inputs': third_party_used, 'authorized_by': a.authorization, 'award_claim': False,
               'source_policy_snapshot_comparison': snapshot_policy, 'feature_recipe_contract': recipe_details, 'profile': a.profile, 'trackb_profile': trackb_info}
        print(json.dumps(pre, indent=1, default=str))
        if not all(checks.values()):
            sys.exit('pre-checks failed (dry-run): nothing submitted')
        print('dry run: all pre-checks (incl. contingencies 1 & 2) pass, nothing submitted'); return

    # Live submit runs inside an exclusive file lock (Contingency 1a) to eliminate 8-second races.
    with acquire_submit_lock():
        all_subs = api.competition_submissions(COMP)
        today = [s for s in all_subs if getattr(s, 'date', None) and s.date.date() == now().date()]
        checks['daily_quota_available'] = len(today) < 5
        c_checks, c_details = evaluate_contingencies(today)
        checks.update(c_checks)
        pre = {'utc': now().isoformat(), 'agent': a.agent, 'label': a.label, 'kernel': a.kernel, 'kernel_version': a.version,
               'notebook_sha256': nb_sha, 'checks': checks, 'contingency_details': c_details, 'runtime_projection': runtime_proj,
               'done_report': done, 'kernel_output_audit': output_audit,
               'inputs': meta['dataset_sources'] + meta['kernel_sources'], 'submissions_today_before': len(today),
               'predicted_public_lb_window': [lo, hi], 'third_party_inputs': third_party_used, 'authorized_by': a.authorization, 'award_claim': False,
               'source_policy_snapshot_comparison': snapshot_policy, 'feature_recipe_contract': recipe_details, 'profile': a.profile, 'trackb_profile': trackb_info}
        print(json.dumps(pre, indent=1, default=str))
        if len(today) >= 5:
            sys.exit('daily limit reached: nothing submitted')
        if not all(checks.values()):
            sys.exit('pre-checks failed (including contingencies 1 & 2): nothing submitted')
        source_disclosure = 'approved external inputs (see receipt)' if third_party_used else 'zero-trust own inputs only'
        msg = f'{a.label}: {a.winner}{"+own-pop (own NCBI-FTP prior)" if a.expect_prior else " (no prior)"}, {source_disclosure}; diagnostic window {lo}-{hi}'
        if a.profile == 'trackb':
            msg = f'{a.label}: Track B (public sanpier stack, owner exception 07-12; public priors), see receipt; diagnostic window {lo}-{hi}'
        # Reservation receipt written BEFORE the API call, while the submit lock
        # is held: a concurrent run that checks receipts (check_no_duplicate)
        # now sees this attempt even before Kaggle lists the submission
        # (list-propagation delay behind the 2026-11-26 V23a duplicate).
        (out/f'v{a.version}_request_receipt.json').write_text(json.dumps({**pre, 'requested_utc': now().isoformat(), 'message': msg,
                                                                          'reservation': 'submitting'}, indent=1, default=str))
        r = api.competition_submit_code('submission.csv', msg, COMP, kernel=a.kernel, kernel_version=a.version)
        ref = getattr(r, 'ref', None) or getattr(r, 'id', None)
        (out/f'v{a.version}_request_receipt.json').write_text(json.dumps({**pre, 'requested_utc': now().isoformat(), 'message': msg,
                                                                         'submission_ref': ref, 'response': str(r)[:500]}, indent=1, default=str))
        print('submitted, ref', ref)


if __name__ == '__main__':
    main()
