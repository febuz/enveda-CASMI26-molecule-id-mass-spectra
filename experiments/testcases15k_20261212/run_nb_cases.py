#!/usr/bin/env python3
"""Run the V39cp notebook (Kaggle v2) on node2 CPU over one shard of the testcases15k set (12-12-2026, Claude 0440f7).

The code cells run in order in one namespace, as in the Kaggle kernel. Only these things change:
  * the three Kaggle paths (/kaggle/input, /kaggle/working, /tmp/casmi_final) point to the shard's own directories;
  * cell 3 does not pip-install the cp313 RDKit wheel: node2's python 3.12 already has RDKit 2026.03.3, and cell 3 still
    asserts that version;
  * os.cpu_count() returns --workers, so one shard does not take all 96 cores (Kaggle's VM has 4);
  * CUDA_VISIBLE_DEVICES=-1: no GPU is visible to any process of the run. The A5000/A6000 stay with their jobs.
Extra outputs only, nothing in the notebook's computation changes:
  * after Stage 10: CTX.candidates -> ctx_candidates_stage10.parquet (all channels, for the case analysis);
  * in Stage 11: the production lists before the zoo composition, and V39cq's lists. V39cq is this same notebook with
    zoo_lock_rank1=False (the only code difference; see the receipt), so its lists are zoo_compose(lock=False) on the same
    pre-compose lists. They are exported under the same contract as submission_v39cq.csv.
Usage: CUDA_VISIBLE_DEVICES=-1 python3 -u run_nb_cases.py --nb NB --input DIR --work DIR --project DIR --workers 6
"""
import argparse
import hashlib
import json
import os
import sys
import time
import traceback

PIP_LINE = ("subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],"
            "'--target',str(PINNED),'rdkit==2026.3.3'],check=True)")
PIP_NOOP = ("print(json.dumps({'node2_patch': 'RDKit wheel install skipped: node2 python 3.12 has RDKit 2026.03.3 (cp313 wheel does not apply); "
            "the version assert below still runs'}))")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--nb', required=True)
    ap.add_argument('--input', required=True)
    ap.add_argument('--work', required=True)
    ap.add_argument('--project', required=True)
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--resume', action='store_true', help='skip casmi_final.main() when this work dir already holds a finished Stage 5')
    ap.add_argument('--v39cq-nb', default=None, help='V39cq notebook, only to verify that its code differs in zoo_lock_rank1 only')
    a = ap.parse_args()
    os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
    for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
        os.environ[v] = '2'
    os.environ['POLARS_MAX_THREADS'] = str(a.workers)
    os.makedirs(a.work, exist_ok=True)
    os.makedirs(a.project, exist_ok=True)
    nb_bytes = open(a.nb, 'rb').read()
    nb = json.loads(nb_bytes)
    cells = [(i, ''.join(c['source'])) for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code']
    rec = {'nb': a.nb, 'nb_sha256': hashlib.sha256(nb_bytes).hexdigest(), 'workers': a.workers, 'input': a.input, 'work': a.work,
           'project': a.project, 'replacements': {}, 'cells': [], 'python': sys.version.split()[0]}
    if a.v39cq_nb:
        q = json.loads(open(a.v39cq_nb, 'rb').read())
        qc = [''.join(c['source']) for c in q['cells'] if c['cell_type'] == 'code']
        diff = [(i, x, y) for i, ((_, x), y) in enumerate(zip(cells, qc)) if x != y]
        lines = []
        for _, x, y in diff:
            xs, ys = x.splitlines(), y.splitlines()
            lines += [(p, r) for p, r in zip(xs, ys) if p != r]
        assert len(diff) == 1 and len(lines) == 2 and 'candidate' in lines[0][0] and 'zoo_lock_rank1' in lines[1][0], lines
        assert "'zoo_lock_rank1': True" in lines[1][0] and "'zoo_lock_rank1': False" in lines[1][1], lines
        rec['v39cq_nb_sha256'] = hashlib.sha256(open(a.v39cq_nb, 'rb').read()).hexdigest()
        rec['v39cq_code_diff'] = lines
    subs = {'/kaggle/input': a.input, '/kaggle/working': a.work, '/tmp/casmi_final': a.project}
    patched = []
    for i, src in cells:
        for k, v in subs.items():
            n = src.count(k)
            if n:
                rec['replacements'][k] = rec['replacements'].get(k, 0) + n
                src = src.replace(k, v)
        if PIP_LINE in src:
            src = src.replace(PIP_LINE, PIP_NOOP)
            rec['pip_patch_cell'] = i
        patched.append((i, src))
    assert 'pip_patch_cell' in rec, 'RDKit pip line not found: notebook differs from the expected V39cp v2'
    done5 = os.path.join(a.work, '.stage5_done')
    if a.resume and os.path.exists(done5) and os.path.exists(os.path.join(a.work, 'e5_dump.parquet')):
        patched = [(i, src.replace('    casmi_final.main()', '    pass  # resume: e5_dump.parquet of the first pass (same inputs)', 1)
                    if i == 13 else src) for i, src in patched]
        rec['resumed_stage5_from'] = open(done5).read().strip()
    os.cpu_count = lambda: a.workers
    g = globals()
    t0 = time.time()
    status = 'ok'
    try:
        for i, src in patched:
            tc = time.time()
            exec(compile(src, f'<cell {i}>', 'exec'), g)
            rec['cells'].append({'cell': i, 'seconds': round(time.time() - tc, 1)})
            if i == 13 and not rec.get('resumed_stage5_from'):
                with open(done5, 'w') as fh:
                    fh.write(hashlib.sha256(open(os.path.join(a.work, 'e5_dump.parquet'), 'rb').read()).hexdigest())
            if i == 25:     # Stage 10 done: every candidate with every channel
                g['CTX'].candidates.write_parquet(os.path.join(a.work, 'ctx_candidates_stage10.parquet'))
            if i == 27 and g.get('ZOO_OK'):
                _wrap_compose(g, a.work, rec)
    except BaseException as e:
        status = f'error in cell {i}: {type(e).__name__}: {str(e)[:600]}'
        rec['traceback'] = traceback.format_exc()[-4000:]
    rec['status'] = status
    rec['seconds'] = round(time.time() - t0, 1)
    if status == 'ok' and 'v39cq_lists' in rec:
        _export_v39cq(g, a.work, rec)
    with open(os.path.join(a.work, 'runner_receipt.json'), 'w') as fh:
        json.dump(rec, fh, indent=1, default=str)
    print(json.dumps({'runner': 'done', 'status': status, 'seconds': rec['seconds']}), flush=True)
    sys.exit(0 if status == 'ok' else 1)


def _wrap_compose(g, work, rec):
    orig = g['zoo_compose']
    CFG = g['CFG']

    def wrapped(by_mid):
        pre = {m: list(v) for m, v in by_mid.items()}
        with open(os.path.join(work, 'pre_compose_lists.jsonl'), 'w') as fh:
            for m, v in pre.items():
                fh.write(json.dumps({'molecule_id': m, 'smiles': [s for s, _ in v], 'keys': [k for _, k in v]}) + '\n')
        lock = CFG.get('zoo_lock_rank1', True)
        CFG['zoo_lock_rank1'] = False
        try:
            out_q, st_q = orig({m: list(v) for m, v in pre.items()})
        finally:
            CFG['zoo_lock_rank1'] = lock
        rec['v39cq_lists'] = {m: v for m, v in out_q.items()}
        rec['v39cq_compose'] = st_q
        return orig(by_mid)
    g['zoo_compose'] = wrapped


def _export_v39cq(g, work, rec):
    import csv
    lists = rec.pop('v39cq_lists')
    order = [r['molecule_id'] for r in csv.DictReader(open(sorted(g['INPUT'].rglob('sample_submission.csv'))[0], encoding='utf-8'))]
    assert set(order) == set(lists), 'V39cq coverage mismatch'
    rows, det = [], []
    for m in order:
        lst = lists[m]
        smis, keys = [s for s, _ in lst], [k for _, k in lst]
        assert smis and all(isinstance(s, str) and s.strip() for s in smis) and len(keys) == len(set(keys)) <= 25, m
        rows.append((m, ';'.join(smis)))
        det.append(json.dumps({'molecule_id': m, 'smiles': smis, 'keys': keys}))
    p = os.path.join(work, 'submission_v39cq.csv')
    with open(p, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['molecule_id', 'smiles'])
        w.writerows(rows)
    with open(os.path.join(work, 'molecule_detail_v39cq.jsonl'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(det) + '\n')
    rec['v39cq_submission_sha256'] = hashlib.sha256(open(p, 'rb').read()).hexdigest()


if __name__ == '__main__':
    main()
