"""V5 round 2: PubChem-only truth retention per selection-score variant (Claude, 9 December 2026). node2, CPU, no pandas.

Input: full_r2/v5_per_mid.parquet (v5_retention_r3.py, ranks per variant) + view_truths_v2.parquet.
Population: the PubChem-only scenario, as in the PREREG correction of 18:38Z: every view of the cohort counts (denominator),
kept only if its truth is in the +-10 ppm window AND selected by the rule (the catalogue/expansion channel is ignored, because
the view_truths truth_channel heuristic misattributes channels). Cohorts class3_hr, class3_hr_pop0 (truth pop <= 0: novel
structures the pop-0 quota protects), hr. Split R3TRAIN / R3DEV by the view_truths 'cohort' column.
Rule per variant: the Safe selection (top K - q by the variant score plus pop-0 quota q = min(75, n_c3) by the same score).
Choose the variant on R3TRAIN per K, report it on R3DEV next to Safe (z010).

Usage: python3 v5_variants.py --per full_r2/v5_per_mid.parquet --view-truths view_truths_v2.parquet --out v5_variants.json
"""
import argparse, json
from pathlib import Path

import polars as pl

VARIANTS = ['w10', 'z030', 'z050', 'z100', 'l010', 'l020', 'l030', 'l050', 'l100', 'l200', 'pop', 'rk']   # w10 = Safe (z010)
KS = [300, 600, 1000, 1500, 3000]


def selected(r, rc3, nc3, K, Q=75):
    if r is None:
        return False
    q = min(Q, nc3 or 0)
    return bool(r <= max(K - q, 0) or (rc3 and rc3 <= q))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--per', type=Path, required=True); ap.add_argument('--view-truths', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--pop0', action='store_true', help='round 3: novel-truth simulation (truth pop set to 0), columns r_p0_*')
    a = ap.parse_args(); P = 'p0_' if a.pop0 else ''
    per = pl.read_parquet(a.per); vt = pl.read_parquet(a.view_truths).filter(pl.col('file').str.starts_with('r3_'))
    files = sorted(vt['file'].unique().to_list())
    v = vt.join(per, on='mid', how='inner').with_columns(
        (pl.col('ppm_abs_max') <= 10).alias('hr'),
        pl.col('truth_channel').is_in(['catalogue', 'expansion']).fill_null(False).alias('other'),
        pl.col('cohort').replace_strict({'R3TRAIN': 'train', 'R3DEV': 'dev'}).alias('split'))
    recs = v.to_dicts()
    for r in recs:
        if not r.get('truth_in_w10'):
            for vn in VARIANTS:
                r[f'r_{P}{vn}'] = None
    out = {'pop0_simulation': a.pop0, 'files': files, 'population': 'PubChem-only scenario: all cohort views; kept = truth in w10 and selected', 'cohorts': {}}
    for cohort, flt in (('class3_hr', lambda r: r['cls'] == 'class3' and r['hr']),
                        ('class3_hr_pop0', lambda r: r['cls'] == 'class3' and r['hr'] and r.get('truth_in_w10') and (r.get('truth_pop') or 0) <= 0),
                        ('hr', lambda r: r['hr'])):
        res = {}
        for split in ('train', 'dev'):
            R = [r for r in recs if flt(r) and r['split'] == split]
            tab = {'views': len(R)}
            for vn in VARIANTS:
                tab[vn] = {f'K{K}': sum(selected(r.get(f'r_{P}{vn}'), r.get(f'rc3_{P}{vn}'), r.get('nc3_p0' if a.pop0 else 'nc3_w10'), K) for r in R) for K in KS}
            res[split] = tab
        choice = {}
        for K in KS:
            best = max(VARIANTS, key=lambda vn: (res['train'][vn][f'K{K}'], vn == 'w10'))
            choice[f'K{K}'] = {'chosen_on_train': best, 'train_safe': res['train']['w10'][f'K{K}'], 'train_best': res['train'][best][f'K{K}'],
                               'dev_safe': res['dev']['w10'][f'K{K}'], 'dev_chosen': res['dev'][best][f'K{K}'], 'dev_views': res['dev']['views']}
        out['cohorts'][cohort] = {'table': res, 'choice': choice}
    a.out.write_text(json.dumps(out, indent=1)); print(json.dumps({c: out['cohorts'][c]['choice'] for c in out['cohorts']}, indent=1))


if __name__ == '__main__':
    main()
