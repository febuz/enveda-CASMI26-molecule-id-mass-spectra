"""JEV stage for a submission notebook (12-12-2026, Claude 0440f7): runs between the final list composition and the export.

    from jev.notebook_stage import jev_stage
    _by_mid, _fin['jev'] = jev_stage(_by_mid, test_df, CFG)

CFG keys:
    'jev_on'       False -> the lists pass through unchanged (default).
    'jev_weights'  {feature: weight} (from jev_ranker_<version>.json 'all_by_name'); None -> zeros (only DEMOTE acts).
    'jev_log'      'off' (default, live notebook): nothing is written, no per-case text is built.
                   'records': writes jev_stage_log.jsonl (features, scores, new order) to CFG['jev_work'] for analysis.
The stage only reorders each list; it never removes or adds a candidate, so the export contract (25 unique keys) holds.
"""
from __future__ import annotations

import json
import os
import time

from .ranker import CaseMatrix, apply_order
from .ruleset import FEATURES, ranker_features, weight_vector


def _spectra(test_df):
    out = {}
    for r in test_df.iter_rows(named=True):
        out.setdefault(str(r['molecule_id']), []).append({
            'spectrum_id': str(r['spectrum_id']), 'precursor_mz': float(r['precursor_mz']), 'adduct': r['adduct'],
            'ionization_mode': r['ionization_mode'] or '', 'mzs': list(r['ms2_mzs'] or []), 'ints': list(r['ms2_normalized_intensities'] or [])})
    return out


def jev_stage(by_mid, test_df, cfg):
    if not cfg.get('jev_on', False):
        return by_mid, {'on': False}
    t0 = time.monotonic()
    log = cfg.get('jev_log', 'off')
    assert log in ('off', 'records'), log
    w = weight_vector(cfg.get('jev_weights'))
    spectra = _spectra(test_df)
    fh = open(os.path.join(cfg['jev_work'], 'jev_stage_log.jsonl'), 'w', encoding='utf-8') if log == 'records' else None
    out, st = {}, {'on': True, 'log': log, 'weights': dict(zip(FEATURES, w)), 'molecules': 0, 'lists_changed': 0, 'top1_changed': 0, 'demoted': 0}
    for mid, lst in by_mid.items():
        sp, cache = spectra.get(str(mid), []), {}
        rows = []
        for i, (smi, _) in enumerate(lst):
            f, dem = ranker_features(smi, sp, cache)
            rows.append({'rank': i + 1, 'demote': dem, 'is_truth': False, **f})
        st['molecules'] += 1
        if not rows:
            out[mid] = lst
            continue
        cm = CaseMatrix([{'case_id': str(mid), 'metric_key': str(mid), 'bucket': '', 'rows': rows}])
        order, scores = apply_order(cm, 0, w)
        out[mid] = [lst[j] for j in order]
        st['lists_changed'] += int(order != list(range(len(lst))))
        st['top1_changed'] += int(order[0] != 0)
        st['demoted'] += sum(r['demote'] for r in rows)
        if fh:
            fh.write(json.dumps({'molecule_id': str(mid), 'order': order, 'scores': [round(x, 5) for x in scores], 'features': rows}) + '\n')
    if fh:
        fh.close()
    st['seconds'] = round(time.monotonic() - t0, 1)
    return out, st
