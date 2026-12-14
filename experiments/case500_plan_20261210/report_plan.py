#!/usr/bin/env python3
"""Markdown report for case_levers.py output: ranked improvement plan + per-case lists of 20 points (Claude, 10-12).

Usage: report_plan.py --run DIR   (reads DIR/summary.json and DIR/per_case_top20.jsonl; writes DIR/PLAN.md, DIR/PER_CASE_20.md)
"""
import argparse, json
from collections import Counter, defaultdict
from pathlib import Path

ACTIONS = {   # concrete implementation step + how it is measured (fold-safe, before an LB slot)
    'D1': ('Add same-formula constitutional isomers as hard negatives to E5/ranker training (panel rows sharing the truth formula, different metric_key); retrain fold-safe on R3TRAIN.', 'R3DEV MRR@25 and top-1 within same-formula groups; train/val gap.'),
    'R7': ('Port the C1-01 neutral-mass anchor (Codex 4cffcdac, already ported in port_mass_anchor.py) plus per-instrument windows; log signed residuals.', 'Pool recall on R3 views with rmse > 3 ppm or QQ; visible timsTOF unaffected.'),
    'L2': ('In-silico spectra (ICEBERG/GLACIER atlas, own A6000) for catalogue/PubChem candidates without a reference spectrum; use as a feature, not a library hit.', 'R3DEV class 2/3 MRR; ablation with the atlas feature masked.'),
    'R4': ('Extend the candidate register with allowlisted catalogues (full COCONUT, LOTUS, NPAtlas, ChEBI) through structure_index (metric_key).', 'Pool recall of the 76 reference-missing cases; distractor count per window.'),
    'K1': ('E5 feature isomer_pressure = number of same-formula metric keys in the window (DATAMODEL §2); retrain.', 'R3DEV MRR; feature importance; same-formula groups.'),
    'R1': ('PopW: PubChem selection z(fp)+1.0·z(pop) (built: Finalist-1-Safe-PopW / Safe-Max, running on Kaggle).', 'V5: class-3 HR retention 84% → 95% (R3DEV); LB pair vs Safe v3.'),
    'N5': ('Atom-pair 2048 / topological-torsion bits for candidates (F3) as E5 features.', 'Same-formula group MRR on R3DEV.'),
    'N1': ('FPNet with position-aware bits / isomer-contrastive loss (hard negatives = same formula).', 'Same-formula top-1 on held-out identities.'),
    'D2': ('Instrument-domain augmentation toward timsTOF (visible-test style spectra, CE jitter, intensity noise).', 'timsTOF holdout (156 identities) MRR.'),
    'D5': ('More class-3 novel simulations (novel-hide truth) in the training panels.', 'R3DEV class-3 MRR.'),
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', type=Path, required=True); a = ap.parse_args()
    S = json.loads((a.run / 'summary.json').read_text()); summ, plan = S['summary'], S['plan']
    cases = [json.loads(l) for l in open(a.run / 'per_case_top20.jsonl')]
    ex = defaultdict(list)
    for c in sorted(cases, key=lambda c: -c['potential_gain']):
        for p in c['points'][:3]:
            if p['case_specific'] and len(ex[p['lever']]) < 3:
                ex[p['lever']].append(f"{c['case']} ({c['cls']}, E0 rank {c['e0_rank']}): {p['detail']}")
    L = [f"# Improvement plan from {summ['cases']} cases, 20 points per case (Claude, 10-12-2026)", '',
         f"**Data:** {', '.join(f'{k}: {v}' for k, v in summ['sources'].items())}.",
         f"* Classes: {summ['classes']}. Rank bands (E0): {summ['rank_bands']}.",
         f"* E0 MRR@25 on these cases: {summ['mrr_e0_cases']} (per class {summ['mrr_e0_by_class']}). The set deliberately oversamples hard class 2/3 cases.",
         '', '**Method** (`case_levers.py`, deterministic, reproducible):',
         '* Labels only say where the reference stood; they are never model input.',
         '* Per case, signals are taken from the evidence:',
         '  * pool presence (raw → prepared → E0) and the PubChem rank;',
         '  * the top-1 competitor: same formula or not, and the feature deltas between truth and competitor (dmax, emax, analog, fp_mlp, v2, mass error);',
         '  * instrument, adduct, class, taxon, stereo/alias, QQ precursors, and the C104 drivers.',
         f"* {summ['levers']} levers in 10 categories get a case-specific score. The 20 highest form the case's list (`PER_CASE_20.md`, `per_case_top20.jsonl`).",
         '* **Attribution:** the potential gain of a case (1 − RR, with 1 if the reference is not in the pool) is split over its points in proportion to their scores.',
         '* **Ranking:** by the class-equal mean, because the hidden-test class mix is unknown.',
         '* **This is an upper bound for prioritisation, not a forecast.** Levers overlap and do not add up; every lever needs its own fold-safe measurement.',
         '', '## Ranked plan', '',
         '| # | lever | category | 50-list | cases (case-specific) | in top 3 | potential ΔMRR (class-equal) | class 1 | class 2 | class 3 | improvement |',
         '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in plan:
        L.append(f"| {r['plan_rank']} | {r['lever']} | {r['category']} | {r['list50']} | {r['cases_case_specific']} | {r['top3']} | {float(r['potential_dMRR_class_equal']):.4f} | "
                 f"{float(r['gain_class1']):.4f} | {float(r['gain_class2']):.4f} | {float(r['gain_class3']):.4f} | {r['title']} |")
    L += ['', '## Top 10: what we build, and how we measure it', '']
    for r in plan[:10]:
        act = ACTIONS.get(r['lever'])
        L.append(f"### {r['plan_rank']}. {r['lever']}: {r['title']}")
        L.append(f"* **Scope:** {r['cases_case_specific']} cases, in the top 3 for {r['top3']}. Potential ΔMRR (class-equal): {float(r['potential_dMRR_class_equal']):.4f}. 50-list: {r['list50']}.")
        if act:
            L.append(f"* **Build:** {act[0]}"); L.append(f"* **Measure:** {act[1]}")
        L.append('* **Example cases:**')
        for e in ex.get(r['lever'], []):
            L.append(f'  * {e}')
        L.append('')
    by_cat = defaultdict(list)
    for r in plan:
        by_cat[r['category']].append(r)
    L += ['## Per category (best lever first)', '']
    for cat, rs in sorted(by_cat.items(), key=lambda kv: -max(float(x['potential_dMRR_class_equal']) for x in kv[1])):
        L.append(f"* **{cat}:** " + '; '.join(f"{x['lever']} {x['title'][:60]} ({float(x['potential_dMRR_class_equal']):.4f})" for x in rs[:4]))
    L += ['', '## Caveats', '',
          '* **No timsTOF in R3.** The R3 views contain no timsTOF spectra, so D2 and P1 are underestimated here for the hidden test (all timsTOF).',
          '* **Overlapping levers.** D1, K1, N1, N4 and N5 attack the same problem: isomers with the same formula. Build them as one package and measure them together.',
          '* **Class 2 by construction.** In class 2 the reference spectrum is masked by design. L2 and S1 therefore describe the hidden-test situation, not a data error.',
          '* **Already built:** R1 (PopW) and P1 (signed ppm) are in Finalist-1-Safe-PopW and Safe-Max (Kaggle, 10-12).']
    (a.run / 'PLAN.md').write_text('\n'.join(L) + '\n')
    P = [f"# {summ['cases']} cases × 20 improvement points (Claude, 10-12-2026)", '',
         'Per case: class, E0 rank, potential gain (1 − RR), and 20 points. Each point gives its lever, its category and the case-specific reason. Points marked (g) are generic and have no case-specific signal.', '']
    for c in sorted(cases, key=lambda c: (c['cls'], c['case'])):
        P.append(f"## {c['case']} · {c['cls']} · {c['cohort']} · E0 rank {c['e0_rank']} · potential {c['potential_gain']}")
        sg = c['signals']
        P.append(f"Competitor {sg.get('comp_key')} (same formula: {sg.get('same_formula')}); formula {sg.get('formula')}; instrument {', '.join(sg.get('instruments') or [])}; adducts {', '.join(sg.get('adducts') or [])}")
        for p in c['points']:
            P.append(f"{p['n']}. [{p['lever']} {p['category']}] {p['title']}: {p['detail']}" + ('' if p['case_specific'] else ' (g)'))
        P.append('')
    (a.run / 'PER_CASE_20.md').write_text('\n'.join(P) + '\n')
    print(json.dumps({'plan_md': str(a.run / 'PLAN.md'), 'per_case_md': str(a.run / 'PER_CASE_20.md'), 'cases': len(cases)}))


if __name__ == '__main__':
    main()
