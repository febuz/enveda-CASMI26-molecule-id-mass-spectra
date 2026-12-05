"""Bounded node2 release preparation; reads/audits only, never submits code."""
import datetime as dt
import hashlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'evidence'
OUT.mkdir(exist_ok=True)
CANONICAL = Path('/mnt/pmem1/casmi26/submit_repo')
CANDIDATE = 'develuse/casmi26-v40a-v33a-adaptidf-fb50-fastv2/1'
CONTROL = 'develuse/casmi26-v33a-v26e-bio5-m23-fastv2/1'
COMP = 'enveda-CASMI26-molecule-id-mass-spectra'
DEADLINE = dt.datetime.fromisoformat('2026-12-02T20:58:00+00:00')
ORIGINAL = CANONICAL / 'reports/official_submission/casmi26-v33a-v26e-bio5-m23/v1_kernel_output/submission.csv'
assert ORIGINAL.is_file()
if (Path.home() / '.kaggle/access_token').exists():
    os.environ['KAGGLE_API_TOKEN'] = (Path.home() / '.kaggle/access_token').read_text().strip()
from kaggle.api.kaggle_api_extended import KaggleApi
sys.path.insert(0, str(CANONICAL / 'experiments/final_notebook'))
from submit_own import audit_kernel_output
api = KaggleApi()
api.authenticate()
state = {'purpose': 'second candidate preparation, never automatic submission',
         'candidate': CANDIDATE, 'notebook_sha256': 'c1986746610754969be93dc0f2b3a4b1651c97ca726d365bcb8a4cb5224a69fe',
         'control': CONTROL, 'earliest_submit_utc': DEADLINE.isoformat(),
         'original_v33a_output_sha256': hashlib.file_digest(ORIGINAL.open('rb'), 'sha256').hexdigest(),
         'candidate_output_audited': False, 'control_parity_passed': False,
         'release_review': 'pending builder provenance plus exact-version final review and canonical dry-run',
         'official_submission_by_this_worker': False}
while dt.datetime.now(dt.timezone.utc) < DEADLINE:
    try:
        state['utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        for name, kernel in [('candidate', CANDIDATE), ('control', CONTROL)]:
            status = str(api.kernels_status(kernel).status).split('.')[-1]
            state[name + '_status'] = status
            if status in ('ERROR', 'CANCEL_ACKNOWLEDGED', 'CANCEL_REQUESTED'):
                state['terminal_failure'] = name + ':' + status
                raise RuntimeError(state['terminal_failure'])
            checked = state['candidate_output_audited'] if name == 'candidate' else state['control_parity_passed']
            if status == 'COMPLETE' and not checked:
                folder = OUT / name
                checks, report = audit_kernel_output(api, kernel, COMP, folder, 400)
                state[name + '_checks'] = checks
                state[name + '_audit'] = report.get('submission_audit', {})
                assert all(checks.values()), name + ' output audit failed'
                au = state[name + '_audit']
                assert au.get('degraded') == 0 and au.get('full_limit') == 0
                if name == 'candidate':
                    assert au.get('adapt_idf_dmax') is True
                    assert au.get('formula_bayes_w') == 0.5
                    assert au.get('fast_v2_exact') is True
                    state['candidate_output_audited'] = True
                else:
                    assert (folder / 'submission.csv').read_bytes() == ORIGINAL.read_bytes(), 'FastV2 baseline is not byte-exact'
                    state['control_parity_passed'] = True
        own = api.competition_submissions(COMP, page_size=100)
        state['submissions_today_observed'] = sum(str(r.date).startswith('2026-12-02') for r in own)
        for r in own:
            if int(r.ref) == 59265423:
                state['first_submission'] = {'ref': int(r.ref), 'status': str(getattr(r, 'status', None)),
                                              'public_score': getattr(r, 'public_score', None)}
        if state['candidate_output_audited'] and state['control_parity_passed']:
            state['preparation_status'] = 'OUTPUTS_AND_CONTROL_VERIFIED_FINAL_RELEASE_REVIEW_PENDING'
        else:
            state['preparation_status'] = 'WAITING_FOR_KAGGLE'
    except Exception as exc:
        state['last_error'] = type(exc).__name__ + ': ' + str(exc)[:600]
        state['preparation_status'] = 'NEEDS_ATTENTION'
    tmp = OUT / 'preparation_state.tmp'
    tmp.write_text(json.dumps(state, default=str, indent=2))
    tmp.replace(OUT / 'preparation_state.json')
    print(json.dumps({k: state.get(k) for k in ['utc', 'preparation_status', 'candidate_status', 'control_status', 'last_error']}, default=str), flush=True)
    if state.get('terminal_failure'):
        break
    time.sleep(45)
state['worker_stopped_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
(OUT / 'preparation_state.json').write_text(json.dumps(state, default=str, indent=2))
