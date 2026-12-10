#!/usr/bin/env python3
"""cat27zacht: soft G27 category weights for the final ranking step (owner 10-12: "vanaf nu noemen we het zacht wegen cat27zacht").

Constants fixed before any score (no tuning):
  p_truth(c) = (n_np(c) + A * pi(c)) / (N_np + A)   test-like truths: the 211 enveda-np-examples identities (hash TRAIN/DEV),
                                                    shrunk towards pi(c) = category share among public-library identities
  q(c)       = share of category c among R3 window candidates (top-100 by rank_e5, R3DEV + R3TRAIN rows pooled, G01 excluded
               because the mixture filter removes multi-component rows; renormalised)
  w(c)       = clip(ln(p_truth(c) / q(c)), -WMAX, +WMAX);  G01 (inorganic_or_multicomponent) = -WMAX
Notebook use (Stage 11 tail_compose, ranks 2+ only, rank 1 and library shield untouched):
  order ranks 2.. by  -ln(rank) + LAMBDA * w(category)
Input: ../cat27_v2_20261210/results/exclusion_g27.json (commit 43594a5f). Output: cat27zacht_weights.json
"""
import hashlib, json, math
from pathlib import Path

A, WMAX, LAMBDA, EPS = 20.0, 1.0, 0.5, 1e-4
HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'cat27_v2_20261210' / 'results' / 'exclusion_g27.json'
d = json.loads(SRC.read_text())
n_np = d['population']['np_examples']
tab = {r['g27']: r for r in d['g27_table']}
pp = d['pool_pressure_top100']
rows = {t: pp[t]['rows_top100'] for t in ('r3dev', 'r3train')}
G01 = 'inorganic_or_multicomponent'
q_raw = {c: sum(pp[t]['share'].get(c, 0.0) * rows[t] for t in rows) / sum(rows.values()) for c in tab}
z = sum(v for c, v in q_raw.items() if c != G01)
q = {c: (v / z if c != G01 else 0.0) for c, v in q_raw.items()}
w, detail = {}, {}
for c, r in tab.items():
    pi = max(r['public_share'], EPS)
    pt = (r['np_k'] + A * pi) / (n_np + A)
    if c == G01:
        w[c] = -WMAX
    else:
        w[c] = max(-WMAX, min(WMAX, math.log(pt / max(q[c], EPS))))
    detail[c] = {'np_k': r['np_k'], 'public_share': r['public_share'], 'p_truth': round(pt, 5), 'q_pool': round(q[c], 5), 'w': round(w[c], 4)}
w = {c: round(v, 4) for c, v in sorted(w.items())}
payload = {'name': 'cat27zacht', 'version': 1, 'rules_sha256': 'f766385fd12645341876a2b3c609b24f9baa920b93ee789be1eae01bc036f3fc',
           'lambda': LAMBDA, 'wmax': WMAX, 'pseudocount_A': A, 'n_np_examples': n_np, 'weights': w}
blob = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()
payload['weights_sha256'] = hashlib.sha256(json.dumps(w, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
payload['source'] = {'file': str(SRC.relative_to(HERE.parent.parent.parent)), 'sha256': hashlib.sha256(SRC.read_bytes()).hexdigest()}
payload['detail'] = detail
(HERE / 'cat27zacht_weights.json').write_text(json.dumps(payload, indent=1))
for c in sorted(detail, key=lambda c: -detail[c]['w']):
    x = detail[c]; print(f"{c:30s} np_k={x['np_k']:3d} p_truth={x['p_truth']:.4f} q_pool={x['q_pool']:.4f} w={x['w']:+.3f}")
print('weights_sha256', payload['weights_sha256'])
