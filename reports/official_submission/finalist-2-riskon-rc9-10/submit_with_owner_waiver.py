"""Submit one finalist outside the canonical guard, on the owner's explicit approval (Claude, 9 December 2026).

Why this exists. The canonical guard (experiments/final_notebook/submit_own.py, unchanged) refuses
develuse/finalist-2-riskon-rc9-10 v1 for one reason: its builder is gemini and gemini gave no handoff on the bus
(#2229 hands over the Safe run only; gemini has been silent since 8 December 22:48 UTC). The owner was told this and
wrote on 9 December: "dien alsnog de risky submissie in" and then, after the report that the guard refuses without
the handoff: "Ik zeg akkoord oe het buiten guard om". This is a one-off for this run; it is no rule for later ones.

The approval is used as narrowly as it can be. Only the builder-handoff check is set aside; every other check of the
guard still has to pass.
1. Runs the unchanged guard with --dry-run and reads every check from its report.
2. Continues only if exactly one check is false, builder_matches_submitter, for the reason
   builder_mismatch_no_valid_handoff with builder gemini, and no check of the normal set is missing.
   Any other false check: stop, nothing submitted.
3. With --live: takes the guard's own file lock; repeats the guard's duplicate check and bus-claim check with the
   guard's own functions; requires fewer than 5 submissions today; writes the reservation receipt in the guard's
   layout; submits with the guard's message format; writes the receipt with an owner_waiver block.
Without --live it only reports. Nothing in the guard is edited; its lock and two check functions are imported.
Usage (from the repository root):
  /usr/local/bin/python3 reports/official_submission/finalist-2-riskon-rc9-10/submit_with_owner_waiver.py [--live]
"""
import argparse, datetime, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
COMP = 'enveda-CASMI26-molecule-id-mass-spectra'
KERNEL, VERSION, LABEL = 'develuse/finalist-2-riskon-rc9-10', 1, 'Finalist-2-RiskOn-RC9-10'
NOTEBOOK_SHA = '81655c4883ef5df3cc4959adab5149d9f1bd79fc954ecf28b20a33721baf98a4'
WINNER, WINDOW = 'R+fp', '0.35,0.50'
OWNER_WORDS = ['dien alsnog de risky submissie in', 'Ik zeg akkoord oe het buiten guard om']
AUTHORIZATION = (f'Eigenaar 09-12: "{OWNER_WORDS[0]}" en, na de melding dat de guard zonder handoff van bouwer gemini weigert, '
                 f'"{OWNER_WORDS[1]}"')
WAIVED = 'builder_matches_submitter'
# The checks the guard reported for the Safe finalist (30), without the one that exists only on the snapshot-policy path.
REQUIRED = {'commit_mode', 'winner_logged', 'done_passed', 'all_molecules', 'no_degraded_fallback', 'no_full_limit', 'own_prior_loaded', 'no_pandas',
            'no_traceback', 'zero_trust_guard', 'source_policy_passed', 'no_third_party_dataset', 'source_policy_matches_inputs',
            'output_ids_match_official_sample', 'output_detail_matches_csv', 'output_smiles_valid_rdkit_2026_03_3', 'output_metric_keys_unique',
            'output_candidate_counts_1_to_25', 'output_hash_matches_kernel_audit', 'output_audit_passed', 'output_no_degraded_fallback',
            'output_no_full_limit', 'output_source_policy_passed', 'kernel_output_audit_complete', 'daily_quota_available', 'no_duplicate_submission',
            'builder_matches_submitter', 'reviewer_not_submitter', 'bus_claim_verified'}


def guard_dry_run():
    """Run the unchanged guard in dry-run and return its check report (the last JSON object with a 'checks' key)."""
    cmd = [sys.executable, 'experiments/final_notebook/submit_own.py', '--agent', 'claude', '--kernel', KERNEL, '--version', str(VERSION), '--winner', WINNER,
           '--window', WINDOW, '--authorization', AUTHORIZATION, '--label', LABEL, '--expect-prior', '--dry-run']
    run = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    lines, decoder, pre = run.stdout.split('\n'), json.JSONDecoder(), None
    for i, line in enumerate(lines):
        if line == '{':
            try:
                obj, _ = decoder.raw_decode('\n'.join(lines[i:]))
            except ValueError:
                continue
            if isinstance(obj, dict) and 'checks' in obj:
                pre = obj
    last = ((run.stderr or '').strip().split('\n') or [''])[-1][:300]
    if pre is None:
        sys.exit('the guard stopped before its check report: nothing submitted\n' + run.stdout[-800:] + '\n' + (run.stderr or '')[-1500:])
    return pre, run.returncode, last


def decide(pre):
    """True only when the guard's sole objection is the missing builder handoff for this exact run."""
    checks = pre['checks']; failing = sorted(k for k, v in checks.items() if v is not True)
    builder = (pre.get('contingency_details') or {}).get('builder') or {}
    same_run = (pre.get('kernel') == KERNEL and pre.get('kernel_version') == VERSION and pre.get('notebook_sha256') == NOTEBOOK_SHA
                and pre.get('label') == LABEL and pre.get('agent') == 'claude')
    missing = sorted(REQUIRED - set(checks))
    ok = (same_run and not missing and failing == [WAIVED] and builder.get('reason') == 'builder_mismatch_no_valid_handoff'
          and builder.get('builder') == 'gemini' and builder.get('submitter') == 'claude')
    return ok, failing, missing, builder


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--live', action='store_true'); a = ap.parse_args()
    pre, code, last = guard_dry_run(); ok, failing, missing, builder = decide(pre)
    done = pre.get('done_report') or {}; projection = pre.get('runtime_projection') or {}
    print(json.dumps({'guard_exit_code': code, 'guard_last_line': last, 'checks_total': len(pre['checks']), 'checks_false': failing, 'checks_missing': missing,
                      'builder': builder, 'bus_claim': (pre.get('contingency_details') or {}).get('bus_claim'),
                      'duplicate': (pre.get('contingency_details') or {}).get('duplicate'), 'submissions_today_before': pre.get('submissions_today_before'),
                      'third_party_inputs': pre.get('third_party_inputs'), 'kernel_output_audit': pre.get('kernel_output_audit'),
                      'done': {k: done.get(k) for k in ('status', 'molecules', 'degraded', 'full_limit', 'winner', 'pubchem_median_per_molecule',
                                                        'expansion_median_per_molecule', 'pandas_imported', 'seconds')},
                      'projection_400_molecules': (projection.get('projections') or {}).get('400'), 'waiver_applies': ok}, indent=1, default=str))
    if not failing:
        sys.exit('the guard passes every check: submit with the guard itself, not with this script')
    if not ok:
        sys.exit('the guard has an objection that the owner did not approve: nothing submitted')
    if not a.live:
        print('report only (no --live): nothing submitted'); return
    sys.path.insert(0, str(ROOT / 'experiments/final_notebook'))
    from kaggle.api.kaggle_api_extended import KaggleApi
    from submission_guards import acquire_submit_lock, check_bus_claim, check_no_duplicate, load_bus_messages
    api = KaggleApi(); api.authenticate(); now = lambda: datetime.datetime.now(datetime.timezone.utc)
    out = ROOT / 'reports/official_submission' / KERNEL.split('/')[1]; lo, hi = (float(x) for x in WINDOW.split(','))
    with acquire_submit_lock():
        subs = api.competition_submissions(COMP)
        today = [s for s in subs if getattr(s, 'date', None) and s.date.date() == now().date()]
        ok_dup, dup = check_no_duplicate(kernel=KERNEL, version=VERSION, nb_sha=NOTEBOOK_SHA, label=LABEL,
                                         receipts_root=ROOT / 'reports/official_submission', live_submissions=subs)   # all days, stricter than today only
        ok_claim, claim = check_bus_claim(agent='claude', slug=KERNEL.split('/')[1], nb_sha=NOTEBOOK_SHA, label=LABEL, bus_messages=load_bus_messages(),
                                          now_utc=now(), min_wait_minutes=10.0)
        recheck = {'utc': now().isoformat(), 'submissions_today_before': len(today), 'daily_quota_available': len(today) < 5,
                   'no_duplicate_submission': ok_dup, 'duplicate': dup, 'bus_claim_verified': ok_claim, 'bus_claim': claim}
        print(json.dumps({'live_recheck': recheck}, indent=1, default=str))
        if not (len(today) < 5 and ok_dup and ok_claim):
            sys.exit('a check repeated under the submit lock did not pass: nothing submitted')
        disclosure = 'approved external inputs (see receipt)' if pre.get('third_party_inputs') else 'zero-trust own inputs only'
        msg = (f'{LABEL}: {WINNER}+own-pop (own NCBI-FTP prior), {disclosure}; diagnostic window {lo}-{hi}; '
               'outside the guard on owner approval: builder handoff missing (see receipt)')
        receipt = {**pre, 'submissions_today_before': len(today), 'live_recheck': recheck, 'requested_utc': now().isoformat(), 'message': msg,
                   'owner_waiver': {'waived_check': WAIVED, 'guard_reason': builder.get('reason'), 'builder': builder.get('builder'), 'owner_words': OWNER_WORDS,
                                    'context': 'The owner was told on 9 December that gemini gave no handoff for this run and that the guard refuses '
                                               'without it. The owner ordered the submission and then approved doing it outside the guard. Every other '
                                               'guard check passed in the dry-run recorded here; the duplicate and bus-claim checks were repeated under '
                                               'the submit lock. One-off for this run.',
                                    'submitted_by_script': 'reports/official_submission/finalist-2-riskon-rc9-10/submit_with_owner_waiver.py',
                                    'local_metadata_note': 'kernel-metadata.json id set to the slug Kaggle assigned from the title at the push; notebook, '
                                                           'registry and build manifest are byte-identical to the build of gemini'}}
        path = out / f'v{VERSION}_request_receipt.json'
        path.write_text(json.dumps({**receipt, 'reservation': 'submitting'}, indent=1, default=str))
        r = api.competition_submit_code('submission.csv', msg, COMP, kernel=KERNEL, kernel_version=VERSION)
        ref = getattr(r, 'ref', None) or getattr(r, 'id', None)
        path.write_text(json.dumps({**receipt, 'submission_ref': ref, 'response': str(r)[:500]}, indent=1, default=str))
        print('submitted, ref', ref)


if __name__ == '__main__':
    main()
