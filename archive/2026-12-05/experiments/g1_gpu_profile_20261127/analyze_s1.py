"""S1 analysis (Claude, 27-11): output parity and speed of the S1 arms against the G1 CPU arm (same 40 molecules, same profiler).
Inputs: reports/g1_profile_cpu_20261127 and reports/s1{a,b}_*_20261127 (downloaded kernel outputs). Small-evidence handling only.
Gate per arm (pre-registered, AUDIT aac7a93): submission.csv sha256 equal to G1 CPU and 40/40 exact molecule_detail rows.
Usage: python analyze_s1.py"""
from __future__ import annotations
import hashlib, json, pstats
from pathlib import Path

R = Path(__file__).resolve().parents[2]/'reports'
ARMS = {'g1_cpu': 'g1_profile_cpu_20261127', 's1a': 's1a_pushdown_cpu_20261127', 's1b': 's1b_pushdown_poolkey_cpu_20261127'}
FUNCS = {'pc_window': ('casmi_final.py', 'pc_window'), 'official_key': ('polars_catalogue_inference.py', 'official_key'),
         'SafeEngine.candidates': ('competition_safe_inference.py', 'candidates'), 'base': ('casmi_final.py', 'base'),
         'main-thread wait on pool.map (result_iterator)': ('_base.py', 'result_iterator'),
         'executor manager thread poll (not main-thread wall)': ('~', "<method 'poll' of 'select.poll' objects>")}


def stages(dump):
    st = pstats.Stats(str(dump)).stats; out = {}
    for name, (suffix, fn) in FUNCS.items():
        hits = [v for (f, _, n), v in st.items() if n == fn and (f == suffix or f.endswith(suffix))]
        if hits:
            out[name] = {'cum_s': round(max(h[3] for h in hits), 1), 'own_s': round(sum(h[2] for h in hits), 1), 'calls': sum(h[1] for h in hits)}
    return out


def load(tag):
    d = R/ARMS[tag]
    if not (d/'submission.csv').exists():
        return None
    s = json.loads((d/'g1_profile_summary.json').read_text())
    rows = {x['molecule_id']: x for x in map(json.loads, (d/'molecule_detail.jsonl').open())}
    rg = json.loads((d/'s1_parquet_rowgroups.json').read_text()) if (d/'s1_parquet_rowgroups.json').exists() else None
    return {'sha': hashlib.sha256((d/'submission.csv').read_bytes()).hexdigest(), 'wall': s['wall_seconds'], 'rows': rows,
            'stages': stages(d/'g1_profile.pstats'), 'rowgroups': rg}


base = load('g1_cpu'); assert base, 'G1 CPU arm missing'
rep = {'g1_cpu': {'sha256': base['sha'], 'wall_s': round(base['wall'], 1), 'stages': base['stages']}}
for tag in ('s1a', 's1b'):
    x = load(tag)
    if not x:
        rep[tag] = 'missing'; continue
    ids = sorted(set(x['rows']) & set(base['rows']))
    exact = sum(x['rows'][i]['keys'] == base['rows'][i]['keys'] and x['rows'][i]['smiles'] == base['rows'][i]['smiles'] for i in ids)
    rg = x['rowgroups'] or {}
    rep[tag] = {'sha256': x['sha'], 'sha_equal_g1': x['sha'] == base['sha'], 'rows_n': len(x['rows']), 'exact_rows': exact,
                'gate_pass': x['sha'] == base['sha'] and exact == len(ids) == len(base['rows']) == 40,
                'wall_s': round(x['wall'], 1), 'wall_vs_g1': round(x['wall']/base['wall'] - 1, 3), 'stages': x['stages'],
                'rowgroups_median': sorted(v['row_groups'] for v in rg.values())[len(rg)//2] if rg else None,
                'mono_mass_stats_all': all(v['mono_mass_stats'] for v in rg.values()) if rg else None}
if isinstance(rep.get('s1a'), dict) and isinstance(rep.get('s1b'), dict):
    rep['s1b_vs_s1a_wall'] = round(rep['s1b']['wall_s']/rep['s1a']['wall_s'] - 1, 3)
(R/'s1_speed_report_20261127.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))
