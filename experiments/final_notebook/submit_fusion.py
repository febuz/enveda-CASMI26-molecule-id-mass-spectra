"""Official submission of one fusion-notebook version, with pre-checks, receipt and score monitoring (control plane only).

Owner decision 21-11: "Ja, testen én indienen" -> one fusion submission from Claude's share of the next day's slots.
Pre-checks (all must pass, else nothing is submitted):
  1. the version's commit log shows the pre-registered pass criteria: our stage ok, fusion return code 0, all molecules,
     both lists present (log from the API for the latest version, or a stored log via --evidence for an older version);
  2. fewer than 5 submissions today (UTC) and the slot is Claude's (--slot-note is recorded verbatim);
  3. the pre-registered window is recorded in the receipt before the score exists.
Usage:  python submit_fusion.py --version 2 --authorization "<owner words>" --slot-note "<allocation>" [--dry-run] [--monitor]
"""
from pathlib import Path
import argparse, datetime, json, re, sys, time
COMP = 'enveda-CASMI26-molecule-id-mass-spectra'; KERNEL = 'develuse/casmi26-fusion-helios496'
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT/'reports/official_submission/fusion_helios496'


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def kernel_log(api, slug):
    import kagglesdk.kernels.types.kernels_api_service as t
    owner, name, version = api.parse_kernel_string(slug)
    with api.build_kaggle_client() as k:
        rq = t.ApiListKernelSessionOutputRequest(); rq.user_name = owner; rq.kernel_slug = name; rq.page_size = 1
        if version is not None:
            rq.version_label = api._kernel_version_label(version)
        log = k.kernels.kernels_api_client.list_kernel_session_output(rq).log or ''
    try:
        items = json.loads(log)
    except Exception:
        items = [json.loads(x.strip().rstrip(',')) for x in log.strip().strip('[]').split('\n') if x.strip().startswith('{')]
    return ''.join(i.get('data', '') for i in items)


def pass_criteria(text):
    fus = {}
    for line in text.splitlines():   # the fusion report is one JSON line with a nested 'weights' object
        if line.strip().startswith('{"both":'):
            try:
                fus = json.loads(line.strip())
            except json.JSONDecodeError:
                pass
    checks = {'our_stage_ok': bool(re.search(r'our stage ok: True', text)), 'nb_t0_rebased': 'NB_T0 re-based' in text,
              'fusion_return_code_0': 'fusion return code 0' in text, 'all_molecules': fus.get('molecules', 0) > 0 and fus.get('neither', 1) == 0,
              'both_lists': fus.get('both', 0) > 0, 'no_traceback': 'Traceback' not in text}
    return checks, fus


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--version', type=int, required=True); p.add_argument('--evidence', type=Path, default=None)
    p.add_argument('--authorization', required=True); p.add_argument('--slot-note', required=True)
    p.add_argument('--window', default='0.476,0.530'); p.add_argument('--dry-run', action='store_true'); p.add_argument('--monitor', action='store_true')
    a = p.parse_args()
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate(); OUT.mkdir(parents=True, exist_ok=True)
    status = str(api.kernels_status(KERNEL).status).split('.')[-1]
    if a.evidence:
        text = a.evidence.read_text(); source = str(a.evidence)
    else:
        assert status == 'COMPLETE', f'latest version not complete ({status}); for an older version pass --evidence'
        text = kernel_log(api, KERNEL); source = 'API log of the latest version'
        (OUT/f'v{a.version}_commit_log.txt').write_text(text)
    checks, fus = pass_criteria(text)
    today = [s for s in api.competition_submissions(COMP) if getattr(s, 'date', None) and s.date.date() == now().date()]
    lo, hi = (float(x) for x in a.window.split(','))
    pre = {'utc': now().isoformat(), 'kernel': KERNEL, 'kernel_version': a.version, 'latest_status': status, 'evidence': source,
           'checks': checks, 'fusion_report': fus, 'submissions_today_before': len(today), 'predicted_public_lb_window': [lo, hi],
           'authorized_by': a.authorization, 'slot_note': a.slot_note, 'award_claim': False}
    print(json.dumps(pre, indent=1, default=str))
    if not all(checks.values()):
        sys.exit('pre-checks failed: nothing submitted')
    if len(today) >= 5:
        sys.exit('daily limit reached: nothing submitted')
    if a.dry_run:
        print('dry run: all pre-checks pass, nothing submitted'); return
    msg = f'fusion helios496 v{a.version}: public 0.496 pipeline + class-validated driver, pre-registered RRF 0.6/0.4 + class-1 lock; window {lo}-{hi}'
    r = api.competition_submit_code('submission.csv', msg, COMP, kernel=KERNEL, kernel_version=a.version)
    ref = getattr(r, 'ref', None) or getattr(r, 'id', None)
    receipt = {**pre, 'requested_utc': now().isoformat(), 'message': msg, 'submission_ref': ref, 'response': str(r)[:500]}
    (OUT/f'v{a.version}_request_receipt.json').write_text(json.dumps(receipt, indent=1, default=str)); print('submitted, ref', ref)
    while a.monitor:
        rows = api.competition_submissions(COMP); s = next((x for x in rows if str(getattr(x, 'ref', '')) == str(ref)), None)
        if s is not None:
            err = getattr(s, 'error_description', None) or getattr(s, 'errorDescription', None); score = getattr(s, 'public_score', None) or getattr(s, 'publicScore', None)
            st = str(getattr(s, 'status', ''))
            if err or 'error' in st.lower():
                (OUT/f'v{a.version}_scoring_failure.json').write_text(json.dumps({'status': st, 'error': err}, default=str)); sys.exit(f'scoring failed: {err}')
            if score not in (None, '', 'None'):
                res = {'completed_utc': now().isoformat(), 'submission_ref': ref, 'public_score': float(score), 'window': [lo, hi],
                       'inside_window': lo <= float(score) <= hi, 'score_source': 'Official Kaggle submissions API', 'award_claim': False}
                (OUT/f'v{a.version}_official_result.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res)); return
        time.sleep(120)


if __name__ == '__main__':
    main()
