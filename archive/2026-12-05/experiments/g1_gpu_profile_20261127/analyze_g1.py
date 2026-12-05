"""G1 analysis (Claude, 27-11): parity against V0, CPU-vs-GPU agreement and stage shares from the cProfile dumps.
Inputs (downloaded kernel outputs): reports/g1_profile_cpu_20261127, reports/g1_profile_gpu_20261127 (optional),
reports/v0_rerunsim_20261126/molecule_detail.jsonl. Small-evidence handling only. Usage: python analyze_g1.py"""
from __future__ import annotations
import json, pstats
from pathlib import Path

R = Path(__file__).resolve().parents[2]/'reports'
V0 = {d['molecule_id']: d for d in map(json.loads, (R/'v0_rerunsim_20261126/molecule_detail.jsonl').open())}
STAGES = {   # name -> (file suffix or None, function name); cumulative seconds
    'main': ('casmi_final.py', 'main'), 'base': ('casmi_final.py', 'base'), 'full': ('casmi_final.py', 'full'),
    'pc_window': ('casmi_final.py', 'pc_window'), 't2_products': ('casmi_final.py', 't2_products'),
    'fp_probabilities': ('casmi_final.py', 'fp_probabilities'), 'engine.candidates': (None, 'candidates'),
    'raw_scores (CPU library)': ('query_features.py', 'raw_scores'), 'candidate_panel': ('query_features.py', 'candidate_panel'),
    'gpu library scores': ('gpu_kernels.py', 'scores'), 'lightgbm predict': ('basic.py', 'predict'),
    'read_parquet': (None, 'read_parquet'), 'future wait (fragment pool)': ('_base.py', 'result'),
}


def stage_table(dump: Path):
    st = pstats.Stats(str(dump)).stats; out = {}
    for name, (suffix, fn) in STAGES.items():
        hits = [(v[3], v[2], v[1]) for (f, _, n), v in st.items() if n == fn and (suffix is None or f.endswith(suffix))]
        if hits:   # recursion-safe: cumtime of the outermost entry per function, own time summed
            out[name] = {'cum_s': round(max(h[0] for h in hits), 1), 'own_s': round(sum(h[1] for h in hits), 1), 'calls': sum(h[2] for h in hits)}
    return out


def arm(tag):
    d = R/f'g1_profile_{tag}_20261127'
    if not (d/'g1_profile_summary.json').exists():
        return None
    s = json.loads((d/'g1_profile_summary.json').read_text()); si = json.loads((d/'g1_sysinfo.json').read_text())
    rows = {x['molecule_id']: x for x in map(json.loads, (d/'molecule_detail.jsonl').open())}
    n = len(rows); wall = s['wall_seconds']; tab = stage_table(d/'g1_profile.pstats')
    total = tab.get('main', {}).get('cum_s', wall)
    for v in tab.values():
        v['share'] = round(v['cum_s']/total, 3)
    return {'n': n, 'wall_s': round(wall, 1), 'per_molecule_s': round(wall/max(n, 1), 2), 'sysinfo': {k: si[k] for k in si if k != 'g1_ids'},
            'stages': tab, 'rows': rows}


def agree(a, b):
    ids = sorted(set(a) & set(b)); top1 = sum(a[i]['keys'][:1] == b[i]['keys'][:1] for i in ids)
    ov = [len(set(a[i]['keys'][:25]) & set(b[i]['keys'][:25]))/max(1, len(set(a[i]['keys'][:25]) | set(b[i]['keys'][:25]))) for i in ids]
    exact = sum(a[i]['keys'] == b[i]['keys'] for i in ids)
    return {'n': len(ids), 'exact_rows': exact, 'top1_identical': top1, 'mean_top25_jaccard': round(sum(ov)/max(1, len(ov)), 4)}


report = {}
for tag in ('cpu', 'gpu'):
    x = arm(tag)
    if x:
        report[tag] = {k: v for k, v in x.items() if k != 'rows'}
        report[tag]['vs_V0'] = agree(x['rows'], V0)
        report[tag]['overhead_vs_V0_29s'] = round(x['per_molecule_s']/(11824/400) - 1, 3)
        report[f'_{tag}_rows'] = x['rows']
if '_cpu_rows' in report and '_gpu_rows' in report:
    report['gpu_vs_cpu'] = agree(report['_gpu_rows'], report['_cpu_rows'])
if 'cpu' in report:
    report['parity_cpu_equals_V0'] = report['cpu']['vs_V0']['exact_rows'] == report['cpu']['vs_V0']['n'] == report['cpu']['n']
report = {k: v for k, v in report.items() if not k.startswith('_')}
(R/'g1_profile_report_20261127.json').write_text(json.dumps(report, indent=1)); print(json.dumps(report, indent=1))
