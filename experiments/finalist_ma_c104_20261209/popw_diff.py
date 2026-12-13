#!/usr/bin/env python3
"""Label-free execution diff Safe v3 vs Safe-PopW on the visible test (PREREG_SAFE_POPW.md, "after COMPLETE").

The visible test is a train copy and FPNet v7 has seen these identities: this checks that the edit took effect and that
nothing else moved; it is not a score estimate. No pandas.

Checks: pubchem_median_per_molecule (about 300), stage-5 seconds, candidate rows per molecule that differ (only the
PubChem selection changed, so the set difference is the PubChem channel), molecules whose top 25 / top 1 changed.

Usage: popw_diff.py --base SAFE_V3_OUTPUT_DIR --new POPW_OUTPUT_DIR [--out popw_diff.json]
"""
import argparse, json, re
from pathlib import Path

import pyarrow.parquet as pq


def done_report(d):
    log = next(iter(sorted(Path(d).glob('*.log'))), None)
    out = {}
    if log is None:
        return out
    t = log.read_text(encoding='utf-8', errors='replace')
    for k in ('pubchem_median_per_molecule', 'degraded', 'molecules'):
        m = re.search(rf'\\?"{k}\\?": *([0-9.]+)', t)
        out[k] = float(m.group(1)) if m else None
    m = re.search(r'\\?"stage\\?": \\?"5_candidates_bound\\?", \\?"rows\\?": (\d+), \\?"molecules\\?": (\d+), \\?"seconds\\?": ([0-9.]+)', t)
    if m:
        out['stage5_rows'], out['stage5_seconds'] = int(m.group(1)), float(m.group(3))
    return out


def keys(d):
    t = pq.read_table(Path(d)/'e5_dump.parquet', columns=['molecule_id', 'cand_key'])
    per = {}
    for mid, k in zip(t.column('molecule_id').to_pylist(), t.column('cand_key').to_pylist()):
        per.setdefault(mid, set()).add(k)
    return per


def top25(d):
    out = {}
    for ln in (Path(d)/'submission.csv').read_text(encoding='utf-8').splitlines()[1:]:
        mid, smi = ln.split(',', 1)
        out[mid] = smi.split(';')
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--base', type=Path, required=True); ap.add_argument('--new', type=Path, required=True)
    ap.add_argument('--out', type=Path, default=None); a = ap.parse_args()
    rb, rn = done_report(a.base), done_report(a.new)
    kb, kn = keys(a.base), keys(a.new)
    mids = sorted(set(kb) | set(kn))
    added = [len(kn.get(m, set()) - kb.get(m, set())) for m in mids]; removed = [len(kb.get(m, set()) - kn.get(m, set())) for m in mids]
    sb, sn = top25(a.base), top25(a.new)
    common = sorted(set(sb) & set(sn))
    srt = sorted(added)
    res = {
        'done_report': {'base': rb, 'new': rn},
        'molecules': len(mids), 'submission_rows': {'base': len(sb), 'new': len(sn), 'same_ids': set(sb) == set(sn)},
        'candidate_rows_changed': {'molecules_with_change': sum(1 for x, y in zip(added, removed) if x or y),
                                   'added_total': sum(added), 'removed_total': sum(removed),
                                   'added_median': srt[len(srt)//2] if srt else 0, 'added_max': max(added) if added else 0},
        'top25_changed_molecules': sum(1 for m in common if sb[m] != sn[m]),
        'top25_set_changed_molecules': sum(1 for m in common if set(sb[m]) != set(sn[m])),
        'top1_changed_molecules': sum(1 for m in common if sb[m][:1] != sn[m][:1]),
        'list_length_new_min_max': [min(len(v) for v in sn.values()), max(len(v) for v in sn.values())] if sn else None,
    }
    res['edit_took_effect'] = res['candidate_rows_changed']['added_total'] > 0
    s = json.dumps(res, indent=1); print(s)
    if a.out:
        a.out.write_text(s + '\n')


if __name__ == '__main__':
    main()
