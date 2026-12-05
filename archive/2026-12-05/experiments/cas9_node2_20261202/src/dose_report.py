"""CAS9 extra-data dose report (Claude 2-12). PRE-REGISTERED before any dose arm trained (see docs/CAS9_DOSE_PREREG_20261202.md):
dose arm D<p> beats C0 iff mean CAS9-solo MRR@25 delta over FRESHDEV, NP-DEV, BLIND >= +0.005 AND worst set delta >= -0.01.
dev_sel is reported only (same dev identities as C0, but breadth is not expected to help in-distribution). Dose-response = OOS mean vs dose."""
import json, sys
from pathlib import Path
R = Path('/home/knight2/casmi26/runs'); L = Path('/mnt/pmem1/casmi26/logs'); P = Path('/mnt/pmem1/casmi26/runs/L350F')
SETS = ('FRESHDEV', 'NP-DEV', 'BLIND')
def hist(arm):
    f = R / f'cas9_30M_abl_{arm}/out/cont_history.json'
    if not f.exists(): return None
    h = json.loads(f.read_text())['hist']; last = h[-2:]
    return {'epochs': len(h), 'dev_last2': sum(x['dev_sel_mrr25'] for x in last) / len(last), 'gap_last': h[-1]['gap_pct']}
def oos(arm):
    f = P / f'cas9_pool_abl_{arm}.json'
    return {s: json.loads(f.read_text())['results'][s]['mrr25']['CAS9'] for s in SETS} if f.exists() else None
c0 = {'train': hist('C0'), 'oos': oos('C0')}; rows = {'C0': c0}; wins = []
for a in sys.argv[1:] or ('D25', 'D50', 'D100'):
    r = {'train': hist(a), 'oos': oos(a)}; rows[a] = r
    if not (r['train'] and r['oos']): r['verdict'] = 'incomplete'; continue
    d = {s: round(r['oos'][s] - c0['oos'][s], 5) for s in SETS}
    r['oos_delta_vs_C0'] = d; r['mean_oos_delta'] = round(sum(d.values()) / 3, 5); r['worst_oos_delta'] = min(d.values())
    r['dev_delta_vs_C0'] = round(r['train']['dev_last2'] - c0['train']['dev_last2'], 5)
    r['verdict'] = 'WIN' if r['mean_oos_delta'] >= 0.005 and r['worst_oos_delta'] >= -0.01 else 'no'
    if r['verdict'] == 'WIN': wins.append(a)
out = {'rows': rows, 'winners': wins, 'rule': 'mean OOS CAS9 delta vs C0 >= +0.005 and worst >= -0.01 (pre-registered 2-12)'}
(L / 'cas9_dose_report.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
sys.exit(0 if wins else 4)
