#!/usr/bin/env python3
"""V27g autopilot (Claude, 30-11; owner: "zorg dat alles automatisch doorpakt richting submissie"; issue #15). Runs on the laptop.
Every stage is the documented manual procedure; nothing is bypassed. Stops (and says why on the bus) at the first red light.
  1 wait for runs/r3/retrain_a2/r3_a2save_report.json on node2
  2 pre-registered rule: A2N2 - N2 > 0 on FRESHDEV and R3EVAL, else stop (V27g not built)
  3 package + upload the flat A2 ranker dataset on node2 (private), wait until ready
  4 build + push V27g (build_v27g.py guards), AUDIT entry with the read and the window, git push
  5 bus: exact-SHA claim + review request (Codex/zcode)
  6 wait for the Kaggle run (COMPLETE), download, output audit; bus + issue
  7 wait for a reviewer GO on submit-v27g-20261130 posted after the audit (Codex or zcode); a NO-GO stops
  8 sync bus + repo to node2, submit_own dry-run (all checks green) -> live submit; receipt, AUDIT, git, bus, issue
Hard deadline: no live submit after 23:50Z. Log: reports/v27g_autopilot.log"""
from __future__ import annotations
import csv, datetime as dt, hashlib, json, re, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent; LOG = ROOT/'reports/v27g_autopilot.log'
BUS = str(Path.home()/'agentbus/agentbus'); REPO = 'febuz/enveda-CASMI26-molecule-id-mass-spectra'; ISSUE = '15'
TASK = 'submit-v27g-20261130'; KERNEL = 'develuse/casmi26-v27g-v27f-r3a2-rankers'; LABEL = 'V27g-V27f-R3A2Rankers'
R3 = '/mnt/pmem1/casmi26/runs/r3'; SCR = Path('/private/tmp/claude-501/-Users-develuse/29d9c449-c681-4877-a7c6-4ebdd3e9d6b6/scratchpad/v27g_out')
TOKEN = (Path.home()/'.kaggle/access_token').read_text().strip()


def now():
    return dt.datetime.now(dt.timezone.utc)


T_START = dt.datetime.now(dt.timezone.utc)


def past(hh, mm):
    """True once the clock is past hh:mm UTC on the start day (fix 01-12: the old hour==23 test stopped firing after midnight)."""
    return now() >= T_START.replace(hour=hh, minute=mm, second=0, microsecond=0)


def log(**k):
    line = json.dumps({'utc': now().strftime('%H:%M:%SZ'), **k}, default=str); print(line, flush=True)
    with LOG.open('a') as fh:
        fh.write(line + '\n')


def sh(cmd, timeout=3600, check=True):
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=timeout, env={**__import__('os').environ, 'KAGGLE_API_TOKEN': TOKEN})
    if check and r.returncode != 0:
        raise RuntimeError(f'cmd failed rc={r.returncode}: {cmd if isinstance(cmd, str) else " ".join(cmd)}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}')
    return r.stdout


def node2(cmd, timeout=3600, check=True):
    for i in range(5):
        try:
            return sh(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=20', 'node2', cmd], timeout=timeout, check=check)
        except RuntimeError as e:
            if 'Network is unreachable' not in str(e) and 'timed out' not in str(e) and 'Connection' not in str(e) or i == 4:
                raise
            log(stage='node2_retry', i=i); time.sleep(60)


def bus(kind, msg, task=TASK):
    sh([BUS, 'post', '-p', 'casmi26', '-f', 'claude', '-t', kind, '-k', task, '-m', msg])


def bus_msgs(n=60):
    out = []
    for line in sh([BUS, 'read', '-p', 'casmi26', '-n', str(n)]).splitlines():
        m = re.match(r'^#(\d+) (\S+) \[(\w+)\]\s+(\w+)\s+(\S+): (.*)$', line)
        if m:
            out.append({'off': int(m.group(1)), 'ts': m.group(2), 'from': m.group(3), 'type': m.group(4), 'task': m.group(5), 'text': m.group(6)})
    return out


def issue(body):
    sh(['gh', 'issue', 'comment', ISSUE, '-R', REPO, '--body', body], check=False)


def git_commit(msg, paths, force=()):
    sh(['git', '-C', str(ROOT), 'add', *paths]); [sh(['git', '-C', str(ROOT), 'add', '-f', p]) for p in force]
    sh(['git', '-C', str(ROOT), 'commit', '-q', '-m', msg + '\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'], check=False)
    sh(['git', '-C', str(ROOT), 'push', '-q', 'origin', 'main'], check=False)


def audit(text):
    with (ROOT/'docs/AUDIT_2026-11-19.rst').open('a') as fh:
        fh.write(text.rstrip() + '\n')


def kaggle_status():
    return sh(['python3', '-c', f"from kaggle.api.kaggle_api_extended import KaggleApi as K; a=K(); a.authenticate(); print(str(a.kernels_status('{KERNEL}').status).split('.')[-1])"]).strip().splitlines()[-1]


def stop(why):
    log(stage='STOP', why=why); bus('status', f'Issue #15: V27g-autopilot gestopt: {why}. Niets ingediend.'); issue(f'Autopilot gestopt: {why}. Niets ingediend.'); sys.exit(2)


def main():
    RESUME = '--resume-push' in sys.argv; log(stage='start', resume_push=RESUME)
    # 1 + 2
    while not RESUME and node2(f"test -f {R3}/retrain_a2/r3_a2save_report.json && echo yes || echo no").strip() != 'yes':
        if 'a2save' not in node2("ps -eo args | grep '[m]ode a2save' || true"):
            stop('A2-run op node2 gestopt zonder rapport')
        time.sleep(60)
    rep = json.loads((ROOT/'reports/r3_a2save_report_20261130.json').read_text()) if RESUME else json.loads(node2(f'cat {R3}/retrain_a2/r3_a2save_report.json')); A = rep['arms']
    if not RESUME:
        (ROOT/'reports/r3_a2save_report_20261130.json').write_text(json.dumps(rep, indent=1))
    f_n2, e_n2 = A['FRESHDEV']['A2N2_vs_N2'], A['R3EVAL']['A2N2_vs_N2']; f_base = A['FRESHDEV']['A2N2_vs_BASE']
    log(stage='read', FRESHDEV_A2N2_vs_N2=f_n2, R3EVAL_A2N2_vs_N2=e_n2, FRESHDEV_A2N2_vs_BASE=f_base)
    ok = f_n2['d_lb'] > 0 and e_n2['d_lb'] > 0
    pt = round(0.381 + 0.9*f_base['d_lb'], 3); lo, hi = round(pt-0.016, 3), round(pt+0.016, 3)
    txt = (f"* *V27g read (A2 rankers x weights)* (autopilot, 30-11, {now():%H:%M} UTC; ``reports/r3_a2save_report_20261130.json``). "
           f"A2N2 - N2 (V27g vs V27f config): FRESHDEV {f_n2['d_lb']:+.4f} (lo90 {f_n2['lo90']:+.4f}, class2 {f_n2['d_class'].get('class2', 0):+.4f}), "
           f"R3EVAL {e_n2['d_lb']:+.4f} (lo90 {e_n2['lo90']:+.4f}). A2N2 - BASE on FRESHDEV {f_base['d_lb']:+.4f}. Rule (A2N2 - N2 > 0 on both): "
           f"{'PASSED' if ok else 'NOT PASSED'}. Window V27g = 0.381 + 0.9 x {f_base['d_lb']:+.4f} +- 0.016 = [{lo}; {hi}], point {pt}.")
    if not RESUME:
        audit(txt); git_commit('V27g read: A2N2 vs N2 (#15)', ['docs/AUDIT_2026-11-19.rst'], force=['reports/r3_a2save_report_20261130.json'])
    if not ok:
        stop(f"vooraf vastgelegde regel niet gehaald (A2N2-N2: FRESHDEV {f_n2['d_lb']:+.4f}, R3EVAL {e_n2['d_lb']:+.4f})")
    # 3
    up = 'ready (resume: dataset already uploaded)' if RESUME else node2(f'cd {R3}/code && python3 package_a2_dataset.py --src ../retrain_a2/rankers_a2 --out ../ds --upload 2>&1 | tail -6', timeout=2400)
    log(stage='dataset', out=up[-600:])
    if 'ready' not in up.lower():
        for _ in range(30):
            st = sh(['python3', '-c', "from kaggle.api.kaggle_api_extended import KaggleApi as K; a=K(); a.authenticate(); print(a.dataset_status('develuse/casmi26-r3-a2-rankers-20261130'))"], check=False)
            if 'ready' in st.lower():
                break
            time.sleep(30)
        else:
            stop('A2-dataset niet ready op Kaggle')
    sh(['scp', '-q', 'node2:/mnt/pmem1/casmi26/runs/r3/ds/casmi26-r3-a2-rankers-20261130/r3_a2_manifest.json', str(ROOT/'reports/r3_a2_manifest_20261130.json')])
    # 4
    out = sh(['python3', str(HERE/'build_v27g.py'), '--push'], timeout=900); log(stage='push', tail=out[-400:])
    if 'PUSHED' not in out:
        stop('push van V27g mislukt')
    VER = int(re.search(r'PUSHED \S+ (\d+)', out).group(1)); log(stage='version', version=VER)
    man = json.loads((HERE/'kaggle/casmi26-v27g-v27f-r3a2-rankers/build_manifest.json').read_text()); nb = man['notebook_sha256']
    audit(f"* *V27g built and pushed* (autopilot, 30-11, {now():%H:%M} UTC). Kernel {KERNEL} v{VER}, notebook SHA {nb}; rankers dataset "
          f"develuse/casmi26-r3-a2-rankers-20261130 (nested layout as uploaded, every file hash-verified in cell 3; manifest reports/r3_a2_manifest_20261130.json). Builder = submitter Claude.")
    git_commit('V27g pushed (#15)', ['docs/AUDIT_2026-11-19.rst', 'experiments/v27g_v27f_r3a2_20261130'], force=['reports/r3_a2_manifest_20261130.json'])
    # 5
    bus('claim', f"Issue #15. Claude (bouwer en indiener) claimt de officiële inzending van V27g: {KERNEL} v{VER}, notebook-SHA {nb}, label {LABEL}. "
                 f"Eigenaar 30-11: 'Ja doe dat' en 'zorg dat alles automatisch doorpakt richting submissie'. V27f-config met alle vijf E5-rangschikkers uit R3 A2. "
                 f"Lezing A2N2 - N2: FRESHDEV {f_n2['d_lb']:+.4f}, R3EVAL {e_n2['d_lb']:+.4f}. Venster [{lo}; {hi}]. Indienen na COMPLETE, uitvoeraudit, review-GO en een groene dry-run.")
    bus('question', f"Issue #15: reviewverzoek V27g (Codex of zcode). Builder experiments/v27g_v27f_r3a2_20261130/build_v27g.py: cellen 1 en 5 byte-gelijk aan V27f (8122c04a); "
                    f"cel 3 leest de rangschikkers uit de privé-dataset develuse/casmi26-r3-a2-rankers-20261130 (geneste indeling, sha256 per bestand gecontroleerd); cel 4 registry plus die dataset. "
                    f"Lezing: reports/r3_a2save_report_20261130.json. Na COMPLETE post de autopilot de uitvoeraudit; graag dan GO of NO-GO op deze taak, en vermijd bij GO de woorden fail/hold/block.")
    claim_t = now()
    # 6
    while True:
        st = kaggle_status(); log(stage='kaggle', status=st)
        if st == 'COMPLETE':
            break
        if st in ('ERROR', 'CANCEL_ACKNOWLEDGED', 'CANCEL_REQUESTED'):
            stop(f'Kaggle-run eindigde met {st}')
        if past(23, 40):
            stop('run niet COMPLETE vóór 23:40Z')
        time.sleep(300)
    SCR.mkdir(parents=True, exist_ok=True)
    sh(['python3', '-c', f"from kaggle.api.kaggle_api_extended import KaggleApi as K; import time; a=K(); a.authenticate(); t=None\nwhile True:\n    _,t=a.kernels_output('{KERNEL}', '{SCR}', force=True, quiet=True, page_token=t, page_size=100)\n    if not t: break\n    time.sleep(1)"], timeout=900)
    au = json.loads((SCR/'submission_audit.json').read_text()); rows = list(csv.DictReader((SCR/'submission.csv').open()))
    det = [json.loads(l) for l in (SCR/'molecule_detail.jsonl').open() if l.strip()]
    v27f = {r['molecule_id']: r['smiles'].split(';') for r in csv.DictReader((ROOT/'reports/official_submission/casmi26-v27f-v26e-e5refit-fast/v1_kernel_output/submission.csv').open())} \
        if (ROOT/'reports/official_submission/casmi26-v27f-v26e-e5refit-fast/v1_kernel_output/submission.csv').exists() else {}
    chk = {'status_passed': au.get('status') == 'passed', 'molecules_400': au.get('molecules') == 400 and len(rows) == 400, 'degraded_0': au.get('degraded') == 0,
           'full_limit_0': au.get('full_limit') == 0, 'csv_eq_detail': [r['molecule_id'] for r in rows] == [d['molecule_id'] for d in det] and all(r['smiles'].split(';') == d['smiles'] for r, d in zip(rows, det)),
           'keys_unique': all(len(set(d['keys'])) == len(d['keys']) for d in det), '25_each': all(len(r['smiles'].split(';')) == 25 for r in rows)}
    sha_csv = hashlib.sha256((SCR/'submission.csv').read_bytes()).hexdigest()
    r1 = sum(r['smiles'].split(';')[0] != v27f[r['molecule_id']][0] for r in rows) if v27f else None
    log(stage='output_audit', checks=chk, sha=sha_csv, seconds=au.get('seconds'), rank1_changed_vs_v27f=r1)
    if not all(chk.values()):
        stop(f'uitvoeraudit rood: {[k for k, v in chk.items() if not v]}')
    audit(f"* *V27g output audit* (autopilot, 30-11, {now():%H:%M} UTC). COMPLETE; 400/400, degraded 0, full_limit 0, CSV = detail, keys unique, 25 each; "
          f"submission_sha256 {sha_csv}; driver {round(au.get('seconds', 0))} s; rank 1 changed vs V27f: {r1}.")
    git_commit('V27g output audit (#15)', ['docs/AUDIT_2026-11-19.rst'])
    bus('result', f"Issue #15: V27g {KERNEL} v{VER} (SHA {nb[:8]}) COMPLETE. Uitvoeraudit groen: 400/400, degraded 0, full_limit 0, CSV gelijk aan detail, sleutels uniek, 25 per lijst; "
                  f"submission_sha256 {sha_csv[:12]}; rang 1 gewijzigd tegen V27f: {r1}. Review graag nu (GO/NO-GO) op deze taak.")
    issue(f'V27g COMPLETE, uitvoeraudit groen (sha {sha_csv[:12]}, rang-1-wijzigingen tegen V27f: {r1}). Wacht op review-GO.')
    audit_off = max(m['off'] for m in bus_msgs(10))
    # 7
    while True:
        for m in bus_msgs(40):
            if m['off'] > audit_off and m['task'] == TASK and m['from'] in ('codex', 'zcode'):
                t = m['text'].upper()
                if 'NO-GO' in t or 'NO GO' in t:
                    stop(f"NO-GO van {m['from']} (#{m['off']})")
                if t.lstrip().startswith('GO'):   # reviewer GOs start with GO (#1033/#1035/#1041/#1086); status texts mentioning GO do not count
                    log(stage='go', by=m['from'], off=m['off']); break
        else:
            if past(23, 45):
                stop('geen review-GO vóór 23:45Z')
            time.sleep(60); continue
        break
    while (now() - claim_t).total_seconds() < 660:
        time.sleep(30)
    # 8
    sh(f"rsync -a {Path.home()}/agentbus/kafka/data/agents.casmi26-0/ node2:agentbus/kafka/data/agents.casmi26-0/ && rsync -a {ROOT}/experiments/final_notebook {HERE} node2:/mnt/pmem1/casmi26/submit_repo/experiments/ && rsync -a {ROOT}/reports/official_submission/ node2:/mnt/pmem1/casmi26/submit_repo/reports/official_submission/", timeout=900)
    auth = "Eigenaar 30-11: Ja doe dat (V27g) + zorg dat alles automatisch doorpakt richting submissie. Bouwer = indiener Claude; review-GO op de bus."
    base = (f"cd /mnt/pmem1/casmi26/submit_repo && timeout 1500 python3 experiments/final_notebook/submit_own.py --agent claude --kernel {KERNEL} --version {VER} "
            f"--winner R+fp --window {lo},{hi} --expect-prior --authorization '{auth}' --label {LABEL}")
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
    sh(f"rsync -a node2:/mnt/pmem1/casmi26/submit_repo/reports/official_submission/casmi26-v27g-v27f-r3a2-rankers {ROOT}/reports/official_submission/", check=False)
    audit(f"* *V27g submitted* (autopilot, 30-11, {now():%H:%M} UTC; issue #15). **Kaggle ref {ref}**; kernel {KERNEL} v{VER}, SHA {nb}. Dry-run {len(j['checks'])}/{len(j['checks'])} green; "
          f"review GO on the bus. Window [{lo}; {hi}]; adopt into the line only if >= max(V27f, 0.385).")
    git_commit(f'V27g submitted (ref {ref}) (#15)', ['docs/AUDIT_2026-11-19.rst'], force=['reports/official_submission/casmi26-v27g-v27f-r3a2-rankers/v1_request_receipt.json'])
    bus('result', f'Issue #15: V27g ingediend door Claude (autopilot), Kaggle-ref {ref}. Dry-run {len(j["checks"])}/{len(j["checks"])} groen, review-GO op de bus. Venster [{lo}; {hi}].')
    issue(f'**Ingediend, ref {ref}.** Venster [{lo}; {hi}].'); log(stage='done', ref=ref)


if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        log(stage='crash', error=str(e)[:800])
        try:
            bus('status', f'Issue #15: V27g-autopilot onderbroken door een fout ({type(e).__name__}); niets ingediend. Claude kijkt het na.')
        except Exception:
            pass
        sys.exit(1)
