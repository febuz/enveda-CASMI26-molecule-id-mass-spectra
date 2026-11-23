"""Official submission of one zero-trust final-notebook version (own inputs only), with log pre-checks and a receipt.

Pre-checks (all must pass, else nothing is submitted):
  1. kernel version COMPLETE; its commit log shows: commit mode (rerun false), the expected winner, the driver's 'done'
     report with status passed / all molecules / pop_keys 0 (no documentation prior) / no pandas, no Traceback,
     no zero-trust violation;
  2. the kernel metadata attaches no third-party dataset;
  3. fewer than 5 submissions today (UTC); the window is recorded in the receipt before the score exists.
Usage: python submit_own.py --kernel develuse/casmi26-v7-own-rfp --version 1 --winner R+fp --window 0.27,0.32
       --authorization "<owner words>" --label V7 [--dry-run]
"""
from pathlib import Path
import argparse, datetime, json, re, sys
COMP = 'enveda-CASMI26-molecule-id-mass-spectra'; ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
from submit_fusion import kernel_log   # noqa: E402  (single-call log fetch, avoids the 429-prone output listing)


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def pass_criteria(text, winner, molecules, expect_prior=False):
    head = next((json.loads(m) for m in re.findall(r'^\{"rerun".*\}$', text, re.M)), {})
    done = {}
    for line in text.splitlines():
        if '"stage": "done"' in line:
            try:
                done = json.loads(line[line.index('{'):])
            except (ValueError, json.JSONDecodeError):
                pass
    return {'commit_mode': head.get('rerun') is False, 'winner_logged': f'"winner": "{winner}"' in text,
            'done_passed': done.get('status') == 'passed', 'all_molecules': done.get('molecules') == molecules,
            **({'own_prior_loaded': (done.get('pop_keys') or 0) > 0 and abs(float(done.get('w_pop') or 0)-.15) < 1e-9} if expect_prior else {'no_prior': done.get('pop_keys') == 0}), 'no_pandas': done.get('pandas_imported') is False,
            'no_traceback': 'Traceback' not in text, 'zero_trust_guard': 'zero-trust violation' not in text}, done


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for n in ('kernel', 'winner', 'window', 'authorization', 'label'):
        p.add_argument('--'+n, required=True)
    p.add_argument('--version', type=int, required=True); p.add_argument('--molecules', type=int, default=400); p.add_argument('--expect-prior', action='store_true'); p.add_argument('--dry-run', action='store_true')
    a = p.parse_args()
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate(); slug = a.kernel.split('/')[1]
    out = ROOT/'reports/official_submission'/slug; out.mkdir(parents=True, exist_ok=True)
    status = str(api.kernels_status(a.kernel).status).split('.')[-1]
    assert status == 'COMPLETE', f'kernel not complete ({status})'
    text = kernel_log(api, a.kernel); (out/f'v{a.version}_commit_log.txt').write_text(text)
    checks, done = pass_criteria(text, a.winner, a.molecules, a.expect_prior)
    policy_lines = [line for line in text.splitlines() if line.startswith('{') and '"source_policy"' in line]
    policies = [json.loads(line) for line in policy_lines]
    checks['source_policy_passed'] = bool(policies) and policies[-1].get('source_policy') == 'passed'
    metadata_path=next((ROOT/'experiments').rglob(f'kaggle/{slug}/kernel-metadata.json'))
    meta = json.loads(metadata_path.read_text())
    checks['no_third_party_dataset'] = all(d.startswith('develuse/') for d in meta['dataset_sources'] + meta['kernel_sources'])
    from source_policy import validate_sources
    registry = json.loads((Path(__file__).parent/'source_registry.json').read_text())
    references = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:'+c for c in meta['competition_sources']]
    expected_policy = validate_sources(references, registry)
    snapshot_policy=None
    if policies and policies[-1] != expected_policy:
        from submission_policy_snapshot import validate_snapshot_policy
        snapshot_policy=validate_snapshot_policy(metadata_path.parent/meta['code_file'],references,registry,policies[-1])
        checks['source_policy_matches_inputs']=snapshot_policy['matches_logged_snapshot']
        checks['source_policy_approvals_unchanged']=snapshot_policy['reachable_approvals_unchanged']
    else:
        checks['source_policy_matches_inputs'] = bool(policies) and policies[-1] == expected_policy
    today = [s for s in api.competition_submissions(COMP) if getattr(s, 'date', None) and s.date.date() == now().date()]
    lo, hi = (float(x) for x in a.window.split(','))
    pre = {'utc': now().isoformat(), 'label': a.label, 'kernel': a.kernel, 'kernel_version': a.version, 'checks': checks, 'done_report': done,
           'inputs': meta['dataset_sources'] + meta['kernel_sources'], 'submissions_today_before': len(today),
           'predicted_public_lb_window': [lo, hi], 'authorized_by': a.authorization, 'award_claim': False,
           'source_policy_snapshot_comparison':snapshot_policy}
    print(json.dumps(pre, indent=1, default=str))
    if not all(checks.values()):
        sys.exit('pre-checks failed: nothing submitted')
    if len(today) >= 5:
        sys.exit('daily limit reached: nothing submitted')
    if a.dry_run:
        print('dry run: all pre-checks pass, nothing submitted'); return
    msg = f'{a.label}: {a.winner}{"+own-pop (own NCBI-FTP prior)" if a.expect_prior else " (no prior)"}, zero-trust own inputs only; pre-registered window {lo}-{hi}'
    r = api.competition_submit_code('submission.csv', msg, COMP, kernel=a.kernel, kernel_version=a.version)
    ref = getattr(r, 'ref', None) or getattr(r, 'id', None)
    (out/f'v{a.version}_request_receipt.json').write_text(json.dumps({**pre, 'requested_utc': now().isoformat(), 'message': msg,
                                                                     'submission_ref': ref, 'response': str(r)[:500]}, indent=1, default=str))
    print('submitted, ref', ref)


if __name__ == '__main__':
    main()
