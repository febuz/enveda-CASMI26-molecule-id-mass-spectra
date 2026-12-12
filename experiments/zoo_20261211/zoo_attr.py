"""Gain attribution of the zoo boosters (Z1/Z2/Z3), per feature block, for the transfer question (advisor, 11-12-2026).

If the gain rests on columns whose production distribution shifts, expect no transfer to the LB. Those are the pool-relative
b0 columns (log_candidate_count, st_*, _s*/_z*, _e5, baseline, prod) and the columns with KS >= 0.3 in the H3 comparison.
Usage: python3 zoo_attr.py RUN_DIR [H3_COMPARE_JSON]. Claude 0440f7.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import xgboost as xgb

run = Path(sys.argv[1])
feats = json.loads((run / 'features.json').read_text())
block = {f: b for b in ('b0', 'b1', 'b2') for f in feats[b]}
pool_rel = {f for f in feats['b0'] if f == 'log_candidate_count' or f.startswith(('st_', '_s', '_z')) or f in ('_e5', 'baseline', 'prod')}
high_ks = set()
if len(sys.argv) > 2:
    cmp_ = json.loads(Path(sys.argv[2]).read_text())['columns']
    high_ks = {c for c, v in cmp_.items() if v.get('z3', {}).get('ks_vs_prod', 0) >= 0.3}
out = {}
for arm_dir in sorted(p for p in (run / 'models').iterdir() if p.is_dir()):
    gain = defaultdict(float)
    files = sorted(arm_dir.glob('*.json'))
    for f in files:
        b = xgb.Booster(model_file=str(f))
        names = b.feature_names or feats['arms'][arm_dir.name]   # DMatrix built without names: f<i> = i-th column of the arm
        for k, v in b.get_score(importance_type='total_gain').items():
            name = names[int(k[1:])] if (k.startswith('f') and k[1:].isdigit() and k not in block) else k
            gain[name] += v
    tot = sum(gain.values()) or 1.0
    share = {k: v / tot for k, v in gain.items()}
    by_block = defaultdict(float)
    for k, v in share.items():
        by_block[block.get(k, '?')] += v
    out[arm_dir.name] = {
        'models': len(files),
        'share_by_block': {k: round(v, 4) for k, v in sorted(by_block.items())},
        'share_pool_relative_b0': round(sum(v for k, v in share.items() if k in pool_rel), 4),
        'share_high_ks_h3': round(sum(v for k, v in share.items() if k in high_ks), 4) if high_ks else None,
        'top15': [(k, round(v, 4), block.get(k, '?')) for k, v in sorted(share.items(), key=lambda kv: -kv[1])[:15]],
    }
print(json.dumps(out, indent=1))
(run / 'gain_attribution.json').write_text(json.dumps(out, indent=1))
