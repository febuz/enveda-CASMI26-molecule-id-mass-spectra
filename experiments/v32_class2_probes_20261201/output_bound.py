"""Output-level bound on public-LB differences (Claude, 01-12; issue #15; AUDIT 'Output bound and withdrawal of V32a/V32b').

The public leaderboard is computed on approximately 31% of the 400 test molecules (Kaggle leaderboard page, read 01-12), i.e. about 124.
For two submissions A and B and molecule i, the largest possible change of the reciprocal rank of the (unknown) true candidate is
    m_i = max_c |1/rank_A(c) - 1/rank_B(c)|   (1/rank = 0 outside the top 25).
Whatever the true candidates and whichever 124 molecules are public, |LB(A) - LB(B)| <= sum of the 124 largest m_i / 124 (+0.001 display rounding).
A candidate whose bound against an already-scored output is small cannot tell rules apart: its LB is known before submission.
Inputs are hash-checked against the receipts where a receipt records the submission sha256.
Usage (repo root): python3 experiments/v32_class2_probes_20261201/output_bound.py --cand V32a=<csv> --cand V32b=<csv> --cand V32c=<csv> --out reports/output_bound_20261201.json"""
from __future__ import annotations
import argparse, csv, hashlib, itertools, json
from pathlib import Path

R = Path('reports/official_submission')
N_PUB = 124   # ~31% of 400 (Kaggle: 'This leaderboard is calculated with approximately 31% of the test data.')
SCORED = {  # version: (kernel dir, output version, public LB, Kaggle ref) -- scores from the Kaggle API, see docs/LB_CALIBRATION_2026-12-01.md
    'V23a': ('casmi26-v23a-h2espec-pcp300-m1-w28', 'v1', 0.354, '58933046'), 'V25d': ('casmi26-v25d-v23b-v6tf-n128-codex-full', 'v1', 0.365, '59008649'),
    'V26a': ('casmi26-v26a-v25c-csi-logodds-blend', 'v1', 0.377, '59019327'), 'V26c': ('casmi26-v26c-s2a1-triblend-fpnet-v7', 'v1', 0.377, '59030969'),
    'V26d': ('casmi26-v26d-s2a1-triblend-fpnet-v8', 'v1', 0.370, '59125038'), 'V26e': ('casmi26-v26e-v26a-csi-logodds-fpnet-v7', 'v1', 0.381, '59042373'),
    'V26f': ('casmi26-v26f-v26e-pad57-trimodal', 'v1', 0.367, '59107329'), 'V26g': ('casmi26-v26g-v26e-x7-pad57-fusion', 'v1', 0.372, '59069202'),
    'V26i': ('casmi26-v26i-v26e-lever-bundle', 'v1', 0.381, '59120789'), 'V27c': ('casmi26-v27c-v26a-test-network', 'v1', 0.376, '59065873'),
    'V27e': ('casmi26-v27e-v26e-test-network', 'v1', 0.378, '59071511'), 'V27f': ('casmi26-v27f-v26e-e5refit-fast', 'v1', 0.371, '59168991'),
    'V29': ('casmi26-v29-v26e-fpnet-lw-order', 'v1', 0.372, '59161279'), 'V31D': ('casmi26-v31-a2-recalibrated', 'v1', 0.325, '59179053')}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    with open(p) as f:
        return {r['molecule_id']: r['smiles'].split(';')[:25] for r in csv.DictReader(f)}


def receipt_sha(d):
    for name in ('v1_request_receipt.json', 'v1_official_result.json'):
        q = R/d/name
        if q.exists():
            j = json.loads(q.read_text()); s = j.get('submission_sha256') or (j.get('output') or {}).get('submission_sha256')
            if s:
                return s
    return None


def compare(A, B):
    ids = sorted(A.keys() & B.keys()); ms = []; r1 = same = 0; t5 = 0
    for i in ids:
        a = {c: 1/(k+1) for k, c in enumerate(A[i])}; b = {c: 1/(k+1) for k, c in enumerate(B[i])}
        same += A[i] == B[i]; r1 += A[i][0] != B[i][0]; t5 += len(set(A[i][:5]) & set(B[i][:5]))
        ms.append(max(abs(a.get(c, 0)-b.get(c, 0)) for c in set(a) | set(b)))
    ms.sort(reverse=True)
    return {'n': len(ids), 'identical_lists': same, 'rank1_differs': r1, 'top5_overlap': round(t5/(5*len(ids)), 3),
            'bound_full': round(sum(ms)/len(ids), 4), 'bound_public': round(sum(ms[:N_PUB])/N_PUB + 0.001, 4)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cand', action='append', default=[]); ap.add_argument('--out', type=Path, required=True); a = ap.parse_args()
    L, meta = {}, {}
    for v, (d, ver, lb, ref) in SCORED.items():
        p = R/d/f'{ver}_kernel_output/submission.csv'; h = sha(p); rs = receipt_sha(d)
        L[v] = load(p); meta[v] = {'path': str(p), 'sha256': h, 'receipt_sha256_match': None if rs is None else rs == h, 'lb': lb, 'ref': ref}
    cands = {}
    for c in a.cand:
        v, p = c.split('=', 1); L[v] = load(p); cands[v] = {'path': p, 'sha256': sha(p)}
    out = {'what': __doc__.splitlines()[0], 'n_public': N_PUB, 'public_fraction_source': 'Kaggle leaderboard page: approximately 31% of the test data (read 01-12)',
           'scored': meta, 'candidates': cands, 'candidate_vs_scored': {}, 'scored_pairs': []}
    for v in cands:
        rows = {s: compare(L[v], L[s]) for s in SCORED}
        near = min(rows, key=lambda s: rows[s]['bound_public'])
        out['candidate_vs_scored'][v] = {'pairs': rows, 'nearest_scored': near, 'nearest_bound_public': rows[near]['bound_public'],
                                         'lb_interval_from_nearest': [round(SCORED[near][2]-rows[near]['bound_public'], 4), round(SCORED[near][2]+rows[near]['bound_public'], 4)]}
        print(v, 'nearest', near, rows[near])
    viol = 0
    for s, t in itertools.combinations(SCORED, 2):   # sanity: observed |dLB| must never exceed the bound
        c = compare(L[s], L[t]); d = round(abs(SCORED[s][2]-SCORED[t][2]), 3); c.update(a=s, b=t, abs_dlb=d, within_bound=d <= c['bound_public']); viol += not c['within_bound']
        out['scored_pairs'].append(c)
    out['bound_violations'] = viol
    a.out.write_text(json.dumps(out, indent=1) + '\n'); print('pairs', len(out['scored_pairs']), 'violations', viol)


if __name__ == '__main__':
    main()
