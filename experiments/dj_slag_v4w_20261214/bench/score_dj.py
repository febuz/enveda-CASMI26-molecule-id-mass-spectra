#!/usr/bin/env python3
"""Score the dj_slag benchmark: exported lists against the E5-only order of the same run (PREREG_BENCH_DJ_SLAG.md)."""
import ast, json, re, sys, types
from pathlib import Path
import numpy as np, polars as pl

H = Path(__file__).resolve().parent
T = Path('/media/knight2/claude-data/knight1/testcases15k_20261212')


def e5_only_lists(c):
    """The notebook's own final step on the candidate table as it was before Stage 10d (same settings as Stage 11)."""
    import shared_matrix_runtime as smr
    nb = json.loads((H / 'out/notebook.ipynb').read_bytes())
    cfg = ''.join(nb['cells'][1]['source'])
    weights = ast.literal_eval(re.search(r"'evidence_weights': (\{.*?\})", cfg, re.S).group(1))
    gate = float(re.search(r"'rank1_swap_margin_gate': ([0-9.]+)", cfg).group(1))
    tail = re.search(r"'tail_diversity_slots_15_25': (True|False)", cfg).group(1) == 'True'
    mids = c['molecule_id'].to_numpy()
    st = np.r_[0, np.flatnonzero(mids[1:] != mids[:-1]) + 1, len(mids)]
    assert len(set(mids[st[:-1]])) == len(st) - 1, 'candidates are not contiguous per molecule'
    m = types.SimpleNamespace(candidates=c, gsizes=np.diff(st), mol_ids_u=mids[st[:-1]].tolist(),
                              diagnostics={}, funnel_counts={}, stage_timings={})
    by_mid, _ = smr.SharedCandidateMatrix.finalize_cascade_and_late_dedup(
        m, leader_col='e5_unbiased', evidence_weights=weights, rank1_swap_margin_gate=gate, tail_diversity_slots_15_25=tail)
    return {k: [key for _s, key in v] for k, v in by_mid.items()}


def main():
    sys.path.insert(0, str(H / 'smr'))
    lab = pl.read_parquet(T / 'V/V_labels.parquet', columns=['molecule_id', 'metric_key'])
    truth = dict(zip(lab['molecule_id'].to_list(), lab['metric_key'].to_list()))
    rr_new, rr_e5, gk, status, checks = [], [], [], {}, dict(molecules=0, shield_identical=0, shielded=0, first_place_changed=0, untouched=0, untouched_identical=0)
    for d in sorted((H / 'results').glob('shard_*')):
        c = pl.read_parquet(d / 'ctx_candidates_stage10.parquet')
        audit = json.loads((d / 'submission_audit.json').read_text())
        def find(x):
            if isinstance(x, dict):
                if 'dj_slag' in x: return x['dj_slag']
                for v in x.values():
                    r = find(v)
                    if r: return r
        status[d.name] = find(audit)
        pred = pl.read_parquet(d / 'dj_slag_predictions.parquet', columns=['molecule_id', 'shielded', 'reordered'])
        shielded = dict(pred.select('molecule_id', 'shielded').unique('molecule_id').iter_rows())
        untouched = set(pred.filter(~pl.col('reordered'))['molecule_id'].to_list())
        lists = {}
        for line in (d / 'molecule_detail.jsonl').read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                lists[r['molecule_id']] = r['keys']
        e5_lists = e5_only_lists(c)
        for mid, e5 in e5_lists.items():
            new = lists[mid][:25]
            if mid in untouched:
                checks['untouched'] += 1
                checks['untouched_identical'] += int(new == e5)
            t = truth[mid]
            rr_new.append(1.0 / (new.index(t) + 1) if t in new else 0.0)
            rr_e5.append(1.0 / (e5.index(t) + 1) if t in e5 else 0.0)
            gk.append(mid)
            checks['molecules'] += 1
            checks['first_place_changed'] += int(bool(new) and bool(e5) and new[0] != e5[0])
            if shielded.get(mid):
                checks['shielded'] += 1
                checks['shield_identical'] += int(new == e5)
    a, b = np.array(rr_new), np.array(rr_e5)
    rng = np.random.default_rng(20261213)
    idx = rng.integers(0, len(a), (10000, len(a)))
    lo, hi = np.quantile((a - b)[idx].mean(1), [0.025, 0.975])
    rep = dict(n=len(a), mrr_e5_only=round(float(b.mean()), 5), mrr_dj_slag=round(float(a.mean()), 5),
               delta=round(float((a - b).mean()), 5), ci95=[round(float(lo), 5), round(float(hi), 5)],
               wins=int((a > b).sum()), losses=int((a < b).sum()), checks=checks,
               stage_status={k: (v or {}).get('status') for k, v in status.items()},
               stage_first_place_changed=sum((v or {}).get('first_place_changed', 1) for v in status.values()),
               expected=json.loads((H / 'bench_expectation.json').read_text()))
    old = json.loads((H.parent / 'lgbm_all_20261213/build/bench_report.json').read_text())
    rep['v39dj_same_set'] = old.get('mrr_v39dj')
    rep['seconds_stage_10d'] = {k: (v or {}).get('seconds') for k, v in status.items()}
    rep['ultrams'] = {k: (v or {}).get('ultrams') for k, v in status.items()}; rep['external_spectra'] = {k: (v or {}).get('external_spectra') for k, v in status.items()}; rep['external_moved'] = sum((v or {}).get('external_hits_moved_to_place_2', 0) for v in status.values())
    run = {d.name: json.loads((d / 'runner_receipt.json').read_text()).get('status') for d in sorted((H / 'results').glob('shard_*'))}; rep['notebook_status'] = run; rep['isdb'] = {k: (v or {}).get('isdb') for k, v in status.items()}
    # v4-wissel: place 1 may change (swap model); exactness against the parity run is checked in vs_v3.py
    rep['passed'] = bool(all(str(x).lower().startswith(('ok', 'complete', 'passed', 'success')) for x in run.values()) and set(rep['ultrams'].values()) == {'OK'} and set(rep['external_spectra'].values()) == {'OK'} and set(rep['stage_status'].values()) == {'OK'} and rep['delta'] > 0 and abs(rep['mrr_dj_slag'] - rep['expected']['mrr_dj_slag']) < 0.00005)
    rep['swap_model'] = {k: (v or {}).get('swap_model') for k, v in status.items()}; rep['swaps_applied'] = sum((v or {}).get('first_place_changed', 0) for v in status.values()); rep['swaps_blocked_by_shield'] = sum((v or {}).get('swaps_blocked_by_shield', 0) for v in status.values())
    (H / 'bench_report.json').write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
