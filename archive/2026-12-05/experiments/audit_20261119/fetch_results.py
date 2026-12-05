"""Download harness outputs (small files only) and print a readable table."""
from pathlib import Path
import json, sys
ROOT = Path(__file__).parents[2]; OUT = ROOT/'reports/audit_20261119'; OUT.mkdir(parents=True, exist_ok=True)
if '--no-download' not in sys.argv:
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate()
    api.kernels_output('develuse/casmi26-audit-class-harness', path=str(OUT), force=True)
summary = next(OUT.rglob('harness_summary.json'))
s = json.loads(summary.read_text())
NAMES = {('cap', 'prod'): 'V0 production', ('cap', 'override'): 'V1 cap+override', ('full', 'prod'): 'V2 full lib',
         ('full', 'override'): 'V3 full+override', ('multi', 'prod'): 'V4a multi lib', ('multi', 'override'): 'V4 multi+override',
         ('cap', 'analog_only'): 'diag analogue-only', ('cap', 'ranker_only'): 'diag ranker-only'}
for cond in ('clean', 'perturbed'):
    for subset, cls in [('S1', 'class1'), ('S1', 'class2'), ('S2', 'class2'), ('S1', 'class3'), ('S2', 'class3')]:
        print(f'\n== {cond} {subset} {cls}')
        for (lib, sc), label in NAMES.items():
            k = f'{cond}|{subset}|{cls}|{lib}|{sc}'; v = s['variants'].get(k)
            if not v:
                continue
            d = s['deltas_vs_V0'].get(k)
            ds = f"  dMRR {d['delta_mrr']:+.4f} [{d['ci95'][0]:+.4f},{d['ci95'][1]:+.4f}] top1 {d['top1_delta']:+.3f} W/L {d['wins']}/{d['losses']}" if d else ''
            print(f"{label:20s} n={v['n']:3d} MRR {v['rr']:.4f} cov-adj {v['rr_cov']:.4f} top1 {v['top1']:.3f} top5 {v['top5']:.3f} "
                  f"top25 {v['top25']:.3f} inLib {v['in_lib']:.2f}{ds}")
        if cls == 'class1':
            for t in ('0.5', '0.6', '0.8', '0.9'):
                v = s['variants'].get(f'{cond}|{subset}|{cls}|full|override_{t}')
                if v:
                    print(f"   sens full override tau={t}: MRR {v['rr']:.4f} top1 {v['top1']:.3f}")
print('\nLB proxy (0.28/0.20/0.52, uncalibrated):')
for k, v in s['lb_proxy'].items():
    print(f"  {k:28s} {v['mixture_28_20_52']:.4f}  {json.dumps({c: round(x, 4) for c, x in v['per_class_cov_adjusted'].items()})}")
print('\nmeta:', json.dumps({k: s[k] for k in ['seconds', 'groups', 'S1_identities', 'S2_identities', 'library_sizes']}))
