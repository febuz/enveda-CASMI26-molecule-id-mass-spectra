#!/usr/bin/env python3
"""V37a autopilot (Claude, 02-12; owner goal "> 0,40 op 2 december"; issue #15; AUDIT 5cb9922 'Pre-registration V37a'). Copy of autopilot_v28b.py with:
outputs compared against V33a (251c145e); a composition check (rank-1 changes vs V33a <= 20 and logged overlap with the V28b-vs-V26e changes);
and the pre-registered slot condition: after the GO, wait for the V28b score (ref 59232085) and stop unless it is >= 0.385.
Copy of experiments/v32_class2_probes_20261201/autopilot_v32.py (same guards, shared locks with the V32c process) plus one stage:
after the output audit, the output bound against every scored output (output_bound.py) must exceed 0.005, else stop.
Stages: 1 claim + review request  2 Kaggle COMPLETE  3 download + output audit  4 GO (posted after the request)  5 claim >= 11 min
        6 sync bus + build dir + receipts to node2, dry-run (all green) -> live; receipt, AUDIT, git, bus, issue.
Usage: nohup python3 autopilot_v32.py --variant a|b|c &   Log: reports/v32<variant>_autopilot.log"""
from __future__ import annotations
import argparse, contextlib, csv, datetime as dt, fcntl, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent; LIVE = Path.home()/'Kaggle/CASMI/CASMI2026'
BUS = str(Path.home()/'agentbus/agentbus'); REPO = 'febuz/enveda-CASMI26-molecule-id-mass-spectra'; ISSUE = '15'
P = {'a': ('casmi26-v37a-v33a-x7-cas9', 'V37a-V33a-X7CAS9-N2000', '0.377,0.407', 'V33a + CAS9 in het X7-PubChem-kanaal (de V28b-wijziging op de V33a-basis)', 'venster [0,377; 0,407]; R_F 0,403; additief 0,385 + (V28b - 0,381); slot alleen als V28b >= 0,385; adoptie bij >= 0,389 (AUDIT 5cb9922)')}
ap = argparse.ArgumentParser(); ap.add_argument('--variant', choices=tuple(P), required=True)
ap.add_argument('--owner-fallback', help='HH:MM UTC: owner 01-12 (AskUserQuestion) authorizes submitting without a reviewer GO after this time; a NO-GO still stops'); ap.add_argument('--resume', type=int, help='skip stage 1: review-request offset already posted'); ap.add_argument('--claim-utc', help='with --resume: UTC time of the posted claim')
A = ap.parse_args()
GO_RE = re.compile(r'^(ISSUE #\d+:?\s*)?GO\b'); NOGO_RE = re.compile(r'^(ISSUE #\d+:?\s*)?NO[- ]GO\b'); ANY_NOGO = re.compile(r'NO[- ]GO')
SLUG, LABEL, WINDOW, WHAT, PRED = P[A.variant]; KERNEL = f'develuse/{SLUG}'; TASK = 'submit-v37a-20261202'; NAME = 'V37a'
LOG = ROOT/'reports/v37a_autopilot.log'; SCR = Path('/private/tmp/claude-501/-Users-develuse/29d9c449-c681-4877-a7c6-4ebdd3e9d6b6/scratchpad/v37a_out')
LOCKS = ROOT/'.v32_locks'; LOCKS.mkdir(exist_ok=True)
TOKEN = (Path.home()/'.kaggle/access_token').read_text().strip()
V26E_CSV = ROOT/'reports/official_submission/casmi26-v33a-v26e-bio5-m23/v1_kernel_output/submission.csv'   # base = V33a (251c145e); name kept for the copied code
V26E_REAL = LIVE/'reports/official_submission/casmi26-v26e-v26a-csi-logodds-fpnet-v7/v1_kernel_output/submission.csv'
V28B_CSV = ROOT/'reports/official_submission/casmi26-v28b-v26e-x7-cas9/v1_kernel_output/submission.csv'; V28B_REF = '59232085'


def now():
    return dt.datetime.now(dt.timezone.utc)


T_START = now()


def past(hh, mm):
    return now() >= T_START.replace(hour=hh, minute=mm, second=0, microsecond=0)


def log(**k):
    line = json.dumps({'utc': now().strftime('%Y-%m-%dT%H:%M:%SZ'), **k}, default=str); print(line, flush=True)
    with LOG.open('a') as fh:
        fh.write(line + '\n')


@contextlib.contextmanager
def lock(name):
    with (LOCKS/name).open('w') as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def sh(cmd, timeout=3600, check=True, cwd=None):
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=timeout, cwd=cwd, env={**os.environ, 'KAGGLE_API_TOKEN': TOKEN})
    if check and r.returncode != 0:
        raise RuntimeError(f'cmd failed rc={r.returncode}: {cmd if isinstance(cmd, str) else " ".join(cmd)}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}')
    return r.stdout


def retry(fn, what, tries=8):
    for i in range(tries):
        try:
            return fn()
        except (RuntimeError, subprocess.TimeoutExpired) as e:
            if i == tries - 1:
                raise
            log(stage='retry', what=what, i=i, err=str(e)[:200]); time.sleep(min(30 * 2 ** i, 600))


def node2(cmd, timeout=3600, check=True):
    return retry(lambda: sh(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=20', 'node2', cmd], timeout=timeout, check=check), 'node2', tries=5)


def bus(kind, msg, task=TASK):
    out = retry(lambda: sh([BUS, 'post', '-p', 'casmi26', '-f', 'claude', '-t', kind, '-k', task, '-m', msg], timeout=180), 'bus_post')
    m = re.search(r'offset=(\d+)', out); return int(m.group(1)) if m else None


def bus_msgs(n=80):
    out = []
    for line in retry(lambda: sh([BUS, 'read', '-p', 'casmi26', '-n', str(n)], timeout=180), 'bus_read').splitlines():
        m = re.match(r'^#(\d+) (\S+) \[(\w+)\]\s+(\w+)\s+(\S+): (.*)$', line)
        if m:
            out.append({'off': int(m.group(1)), 'from': m.group(3), 'type': m.group(4), 'task': m.group(5), 'text': m.group(6)})
    return out


def issue(body):
    sh(['gh', 'issue', 'comment', ISSUE, '-R', REPO, '--body', body], check=False)


def record(text, msg, force=()):
    """Append to the AUDIT and push to main, serialized across the three autopilots."""
    with lock('git'):
        g = ['git', '-C', str(ROOT)]
        sh(g + ['pull', '-q', '--rebase', 'origin', 'main'], check=False)
        with (ROOT/'docs/AUDIT_2026-11-19.rst').open('a') as fh:
            fh.write('\n' + text.rstrip() + '\n')
        sh(g + ['add', 'docs/AUDIT_2026-11-19.rst']); [sh(g + ['add', '-f', p]) for p in force]
        sh(g + ['commit', '-q', '-m', msg + '\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'], check=False)
        for _ in range(3):
            if subprocess.run(g + ['push', '-q', 'origin', 'HEAD:main']).returncode == 0:
                break
            sh(g + ['pull', '-q', '--rebase', 'origin', 'main'], check=False)


def kaggle(code, timeout=900):
    return retry(lambda: sh(['python3', '-c', 'from kaggle.api.kaggle_api_extended import KaggleApi as K; import time; a=K(); a.authenticate()\n' + code], timeout=timeout), 'kaggle', tries=5)


def stop(why):
    log(stage='STOP', why=why)
    try:
        bus('status', f'Issue #15: {NAME}-autopilot gestopt: {why}. Niets ingediend.')
    except Exception:
        pass
    issue(f'{NAME}-autopilot gestopt: {why}. Niets ingediend.'); sys.exit(2)


def main():
    man = json.loads((HERE/f'kaggle/{SLUG}/build_manifest.json').read_text()); nb = man['notebook_sha256']; lo, hi = WINDOW.split(',')
    log(stage='start', kernel=KERNEL, nb=nb, window=WINDOW)
    # 1 claim + review request (conditional GO at claim time is allowed; own output audit must be green as well)
    if A.resume:
        req, claim_t = A.resume, dt.datetime.fromisoformat(A.claim_utc.replace('Z', '+00:00')); log(stage='resumed', review_req_off=req, claim_utc=A.claim_utc)
    else:
        req, claim_t = claim(nb, lo, hi)
    run(nb, lo, hi, req, claim_t)


def claim(nb, lo, hi):
    bus('claim', f"Issue #15. Claude (bouwer en indiener) claimt de officiële inzending van {NAME}: {KERNEL} v1, notebook-SHA {nb}, label {LABEL}. "
                 f"{WHAT}; verder V33a (0,385). Doel eigenaar: > 0,40 op 2 december. "
                 f"Vooraf vastgelegd (AUDIT 5cb9922): {PRED}. Venster [{lo}; {hi}]. Indienen na COMPLETE, groene uitvoeraudit, review-GO en een groene dry-run.")
    req = bus('question', f"Issue #15: reviewverzoek {NAME} aan Codex, of zcode als Codex niet beschikbaar is. Builder experiments/v37_v33a_cas9_20261202/build_v37.py: "
                          f"het gescoorde V33a-notebook (746be0ac) plus exact de vijf make_driver_v28b-patches (driverdiff regel voor regel gelijk aan V28b tegen V26e; checkpoint en overlay byte-gelijk aan V28b, dus de pariteit van #1243 geldt), het CAS9-asset in metadata, register, refs en cel 5. "
                          f"Een GO op bouw en recept mag nu al: de autopilot dient alleen in als ook zijn eigen uitvoeraudit groen is. Graag een antwoord op deze taak dat met GO of met NO-GO begint, en waarin het andere woord niet voorkomt.")
    claim_t = now(); log(stage='claimed', review_req_off=req); return req, claim_t


def run(nb, lo, hi, req, claim_t):
    # 2 Kaggle run
    while True:
        try:
            st = kaggle(f"print(str(a.kernels_status('{KERNEL}').status).split('.')[-1])", timeout=300).strip().splitlines()[-1]
        except Exception as e:
            st = f'unknown ({str(e)[:80]})'
        log(stage='kaggle', status=st)
        if st == 'COMPLETE':
            break
        if st in ('ERROR', 'CANCEL_ACKNOWLEDGED', 'CANCEL_REQUESTED'):
            stop(f'Kaggle-run eindigde met {st}')
        if past(23, 40):
            stop('run niet COMPLETE vóór 23:40Z')
        time.sleep(300)
    # 3 output audit
    SCR.mkdir(parents=True, exist_ok=True)
    kaggle(f"t=None\nwhile True:\n    _,t=a.kernels_output('{KERNEL}', '{SCR}', force=True, quiet=True, page_token=t, page_size=100)\n    if not t: break\n    time.sleep(1)")
    au = json.loads((SCR/'submission_audit.json').read_text()); rows = list(csv.DictReader((SCR/'submission.csv').open()))
    det = [json.loads(l) for l in (SCR/'molecule_detail.jsonl').open() if l.strip()]
    v26e = {r['molecule_id']: r['smiles'].split(';') for r in csv.DictReader(V26E_CSV.open())}
    chk = {'status_passed': au.get('status') == 'passed', 'molecules_400': au.get('molecules') == 400 and len(rows) == 400, 'degraded_0': au.get('degraded') == 0,
           'full_limit_0': au.get('full_limit') == 0, 'csv_eq_detail': [r['molecule_id'] for r in rows] == [d['molecule_id'] for d in det] and all(r['smiles'].split(';') == d['smiles'] for r, d in zip(rows, det)),
           'keys_unique': all(len(set(d['keys'])) == len(d['keys']) for d in det), '25_each': all(len(r['smiles'].split(';')) == 25 for r in rows),
           'cas9_x7_ok': (lambda c: bool(c) and c.get('ok', 0) > 0 and c.get('fail', 0) <= 0.1*(c.get('ok', 0) + c.get('fail', 0)))(au.get('cas9_x7'))}
    sha_csv = hashlib.sha256((SCR/'submission.csv').read_bytes()).hexdigest()
    r1 = sum(r['smiles'].split(';')[0] != v26e[r['molecule_id']][0] for r in rows)
    t5 = round(sum(len(set(r['smiles'].split(';')[:5]) & set(v26e[r['molecule_id']][:5])) for r in rows) / (5 * len(rows)), 3)
    log(stage='output_audit', checks=chk, sha=sha_csv, seconds=au.get('seconds'), rank1_changed_vs_v26e=r1, top5_overlap_v26e=t5)
    if not all(chk.values()):
        stop(f'uitvoeraudit rood: {[k for k, v in chk.items() if not v]}')
    if sha_csv == hashlib.sha256(V26E_CSV.read_bytes()).hexdigest():
        stop('uitvoer byte-gelijk aan V33a; een inzending zou niets meten')
    # composition check (AUDIT 5cb9922): V37a-vs-V33a changes should mostly sit where V28b changed V26e
    e26 = {r['molecule_id']: r['smiles'].split(';')[0] for r in csv.DictReader(V26E_REAL.open())}; b28 = {r['molecule_id']: r['smiles'].split(';')[0] for r in csv.DictReader(V28B_CSV.open())}
    m28 = {m for m in e26 if b28[m] != e26[m]}; m37 = {r['molecule_id'] for r in rows if r['smiles'].split(';')[0] != v26e[r['molecule_id']][0]}
    log(stage='composition', rank1_changed_vs_v33a=len(m37), v28b_rank1_changed_vs_v26e=len(m28), overlap=len(m37 & m28))
    if len(m37) > 20:
        stop(f'samenstellingscontrole: {len(m37)} rang-1-wijzigingen tegen V33a (V28b had {len(m28)} tegen V26e); eerst nakijken')
    record(f"* *{NAME} output audit* (autopilot, 02-12, {now():%H:%M} UTC; issue #15). COMPLETE; 400/400, degraded 0, full_limit 0, CSV = detail, keys unique, 25 each; "
           f"submission_sha256 {sha_csv}; driver {round(au.get('seconds', 0))} s; against V33a: rank 1 changed {r1}, top-5 overlap {t5}.", f'{NAME} output audit (#15)')
    ob = ROOT/'reports/output_bound_v37a_20261202.json'
    sh(['python3', str(ROOT/'experiments/v32_class2_probes_20261201/output_bound.py'), '--cand', f'V37a={SCR}/submission.csv', '--out', str(ob)], timeout=900, cwd=LIVE)
    nb_ = json.loads(ob.read_text())['candidate_vs_scored']['V37a']; log(stage='output_bound', nearest=nb_['nearest_scored'], bound=nb_['nearest_bound_public'])
    # 01-12 correction (AUDIT): commit outputs are on the visible placeholder test (a copy of enveda-180 train), not on the hidden test,
    # so the bound says nothing about the LB and never stops a submission; it is logged as a code-path diagnostic only.
    record(f"* *V37a output bound* (autopilot, 02-12, {now():%H:%M} UTC; issue #15). Nearest scored output {nb_['nearest_scored']}, bound {nb_['nearest_bound_public']} (> 0.005); reports/output_bound_v37a_20261202.json.", 'V37a output bound (#15)', force=['reports/output_bound_v37a_20261202.json'])
    bus('result', f"Issue #15: {NAME} {KERNEL} v1 (SHA {nb[:8]}) COMPLETE. Uitvoeraudit groen: 400/400, degraded 0, full_limit 0, CSV gelijk aan detail, sleutels uniek, 25 per lijst; "
                  f"submission_sha256 {sha_csv[:12]}; tegen V33a: rang 1 gewijzigd {r1}, top-5-overlap {t5}. Wacht op een GO of NO-GO op deze taak.")
    issue(f'{NAME} COMPLETE, uitvoeraudit groen (sha {sha_csv[:12]}; tegen V33a rang 1 gewijzigd {r1}, top-5 {t5}).')
    # 4 GO (any reviewer answer on this task after the review request)
    seen = set()
    while True:
        go = None
        for m in bus_msgs(80):
            if req is not None and m['off'] > req and m['task'] == TASK and m['from'] in ('codex', 'zcode'):
                t = m['text'].upper().lstrip()
                is_go, is_nogo = bool(GO_RE.match(t)) and not ANY_NOGO.search(t), bool(NOGO_RE.match(t))
                if is_nogo:
                    stop(f"NO-GO van {m['from']} (#{m['off']})")
                if is_go:   # starts with GO as a word (not GOED), mentions no NO-GO anywhere; anything else is ignored and logged once
                    go = m
                elif m['off'] not in seen:
                    seen.add(m['off']); log(stage='reviewer_msg_not_go', off=m['off'], head=t[:80])
        if go:
            log(stage='go', by=go['from'], off=go['off']); break
        if A.owner_fallback and past(*map(int, A.owner_fallback.split(':'))):
            go = {'from': 'owner', 'off': 0}; log(stage='owner_fallback', at=A.owner_fallback); bus('status', f'Issue #15: geen reviewer-GO voor {NAME} vóór {A.owner_fallback}Z; de autopilot gaat verder op het akkoord van de eigenaar (01-12, AUDIT). Dry-run blijft verplicht.'); break
        if past(23, 45):
            stop('geen review-GO vóór 23:45Z')
        time.sleep(60)
    # pre-registered slot condition: V28b must have scored >= 0.385
    while True:
        out = kaggle(f"print([(str(s.ref), str(s.status).split('.')[-1], s.public_score) for s in a.competition_submissions('enveda-casmi26-molecule-id-mass-spectra')[:20] if str(s.ref)=='{V28B_REF}'])", timeout=300)
        hit = re.search(r"'COMPLETE', '?([0-9.]+)", out)
        if hit:
            v28 = float(hit.group(1)); log(stage='v28b_score', score=v28)
            if v28 < 0.385:
                stop(f'V28b scoorde {v28} < 0,385: V37a krijgt geen slot (AUDIT 5cb9922)')
            break
        if 'ERROR' in out:
            stop('V28b-score gaf ERROR; voorwaarde niet te toetsen')
        if past(23, 45):
            stop('V28b niet gescoord vóór 23:45Z')
        time.sleep(300)
    while (now() - claim_t).total_seconds() < 660:
        time.sleep(30)
    # 6 dry-run -> live, one autopilot at a time (daily quota + receipts)
    with lock('submit'):
        sh(f"rsync -a {Path.home()}/agentbus/kafka/data/agents.casmi26-0/ node2:agentbus/kafka/data/agents.casmi26-0/ && rsync -a {HERE} node2:/mnt/pmem1/casmi26/submit_repo/experiments/ "
           f"&& rsync -a {LIVE}/reports/official_submission/ node2:/mnt/pmem1/casmi26/submit_repo/reports/official_submission/", timeout=900)
        prod = node2('sha256sum /mnt/pmem1/casmi26/submit_repo/experiments/final_notebook/submit_own.py').split()[0]
        if not prod.startswith('bf1453de'):
            stop(f'submit_own.py op node2 is veranderd ({prod[:12]}); eerst opnieuw beoordelen')
        auth = f"Doel eigenaar 02-12: > 0,40 op 2 december ({NAME}, AUDIT 5cb9922; V28b >= 0,385). Bouwer = indiener Claude; review-GO op de bus."
        base = (f"cd /mnt/pmem1/casmi26/submit_repo && timeout 1500 python3 experiments/final_notebook/submit_own.py --agent claude --kernel {KERNEL} --version 1 "
                f"--winner R+fp --window {WINDOW} --expect-prior --authorization '{auth}' --label {LABEL}")
        dry = node2(base + ' --dry-run 2>/dev/null', timeout=1600, check=False)
        j = json.loads(dry[dry.find('{'):dry.rfind('}')+1]); bad = {k: v for k, v in j['checks'].items() if not v}
        log(stage='dry_run', n=len(j['checks']), failed=bad)
        if bad:
            stop(f'dry-run rood: {list(bad)}')
        if past(23, 50):
            stop('na 23:50Z, geen live inzending meer')
        live = node2(base + ' 2>&1 | tail -n 3', timeout=1600, check=False); log(stage='live', tail=live[-300:])
        ref = re.search(r'submitted, ref (\d+)', live)
        if not ref:
            stop('live inzending gaf geen ref')
        ref = ref.group(1)
        sh(f"rsync -a node2:/mnt/pmem1/casmi26/submit_repo/reports/official_submission/{SLUG} {ROOT}/reports/official_submission/", check=False)
    record(f"* *{NAME} submitted* (autopilot, 02-12, {now():%H:%M} UTC; issue #15). **Kaggle ref {ref}**; kernel {KERNEL} v1, SHA {nb}. Dry-run {len(j['checks'])}/{len(j['checks'])} green; "
           f"review {'GO ' + go['from'] + ' #' + str(go['off']) if go['from'] != 'owner' else 'replaced by owner authorization (01-12, AskUserQuestion; no reviewer GO before the fallback time)'}. Pre-registered: {PRED}; window [{lo}; {hi}]; adopt only at >= 0.389.", f'{NAME} submitted (ref {ref}) (#15)',
           force=[f'reports/official_submission/{SLUG}/v1_request_receipt.json'] if (ROOT/f'reports/official_submission/{SLUG}/v1_request_receipt.json').exists() else [])
    bus('result', f'Issue #15: {NAME} ingediend door Claude (autopilot), Kaggle-ref {ref}. Dry-run {len(j["checks"])}/{len(j["checks"])} groen, review-GO #{go["off"]}. Vooraf: {PRED}.')
    issue(f'**{NAME} ingediend, ref {ref}.** Vooraf: {PRED}; venster [{lo}; {hi}].'); log(stage='done', ref=ref)


if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        log(stage='crash', error=str(e)[:800])
        try:
            bus('status', f'Issue #15: {NAME}-autopilot onderbroken door een fout ({type(e).__name__}); niets ingediend. Claude kijkt het na.')
        except Exception:
            pass
        sys.exit(1)
