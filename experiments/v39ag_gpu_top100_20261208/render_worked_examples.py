"""Render worked_examples.json (worked_examples.py) as a Markdown report (Claude, 8 December 2026). No pandas.
Usage: python3 render_worked_examples.py worked_examples/worked_examples.json worked_examples/V39AG_WORKED_EXAMPLES.md
"""
import json, sys
from pathlib import Path

R = json.loads(Path(sys.argv[1]).read_text()); OUT = Path(sys.argv[2])
CLS = ('class1', 'class2', 'class3'); RUB = R['rubrics']
W_CLASS = {'class1': 0.25, 'class2': 0.20, 'class3': 0.55}


def f(v, nd=3):
    if v is None:
        return '–'
    v = float(v)
    if v == int(v) and abs(v) < 1e6:
        return str(int(v))
    return f'{v:.{nd}f}'.rstrip('0').rstrip('.') if abs(v) >= 1e-3 else f'{v:.2e}'


def sgn(v):
    return ('+' if v > 0 else '') + f(v)


L = []
add = L.append
add('# V39ag worked examples: 15 per class and per outcome rubric')
add('')
add('Owner request (08-12-2026): *"werk 15 voorbeelden met veel stappen uit per klasse en per rubricatie"*. '
    'Builder: Claude. Script: `worked_examples.py` (data), `render_worked_examples.py` (this file). Data: '
    '`worked_examples.json`.')
add('')
add('## What this shows')
add('* **Out-of-fold.** Every R3 group (R3TRAIN + R3DEV, 1,500 identities, 3,837 groups) is scored by the V39ag fold models '
    'that never saw its identity. The folds, the top-100 cut, the `fx.py` expansion, the 211 kept columns, the per-group z '
    'ensemble (XGBoost, CatBoost, LightGBM) and the fusion are those of the research run on the node2 A5000 (`spec.json`, '
    'notebook sha 4a5ccff7).')
add('* **Reproduction check.** Rebuilt from the saved model files through the submission notebook\'s loading path, the OOF '
    'reads match `report.json` exactly (absolute difference 0.0000 for the incumbent, each ranker, the ensemble and the '
    'fused order). The examples therefore show what the submitted models do.')
add('* **Inference only.** Nothing was trained for this report.')
add('* **Panels, not production.** In the panels the incumbent is `baseline` (`_e5` + M1-only BIO5). In the submission the '
    'lock and the RRF use `prod`, while the cut uses `baseline`. The visible test cannot show the hidden-test behaviour.')
add('')
add('**Rubrics** (fixed before any example was read; "truth" = the labelled candidate):')
add('')
add('| | Rubric | Definition |')
add('|---|---|---|')
for k, d in (('A', 'truth inside the top-100 cut; fused rank < incumbent rank'),
             ('B', 'truth inside the cut; fused rank = incumbent rank (incumbent rank 1 is locked, so it always lands here)'),
             ('C', 'truth inside the cut; fused rank > incumbent rank'),
             ('D', 'truth in the pool, incumbent rank > 100: the reranker never sees it'),
             ('E', 'no truth row in the pool: a recall miss upstream of all ranking')):
    add(f'| {k} | {RUB[k]} | {d} |')
add('')
add(f'**Selection.** Within each class × rubric: the first 15 groups in `{R["selection"].split(" in ")[-1].removesuffix(" order")}` order (all of '
    'them when fewer exist). Identities and candidates are pseudonymised (`Q…`, `C…`). ★ marks the truth.')
add('')
add('**The nine steps of each example**')
add('1. Query and pool: pool rows, `n_cand`, spectra, candidates per channel (catalogue / expansion / PubChem), and the '
    'channel the truth uses at test time.')
add('2. Incumbent order (`baseline`): the truth\'s rank and score, the gap to rank 1, and the top 3.')
add('3. Top-100 cut: rows kept, whether the truth is inside, and the score at the cut.')
add('4. Raw evidence, truth | incumbent rank 1. In brackets: the truth\'s rank inside the cut, which is 1 + the number of '
    'rows with a strictly larger value (ties share the best rank).')
add('5. Expanded features (the 10 strongest kept `fx` columns by shadow gain), truth | rank 1. For a column that is '
    'constant or tied within the group, the `rank__` block falls back to the incumbent order (stable sort). So '
    '`rank__log_candidate_count` is the incumbent position.')
add('6. Rankers: the per-group z of the truth | rank 1, and the truth\'s rank under each ranker and under the ensemble.')
add('7. XGBoost drivers: SHAP contributions of the fold\'s `xgb_fx` model, truth minus rank 1. These are the 6 largest '
    'differences in the model margin, with the feature values truth | rank 1.')
add('8. Fusion: rank 1 of the incumbent is locked. Below it comes the ensemble order (w = None, chosen on OOF). The final '
    'top 3 is listed with each candidate\'s incumbent rank.')
add('9. Outcome: the incumbent rank → the fused rank, and the reciprocal rank @25 before → after.')
add('')
add('## Overview (all R3 groups, out-of-fold)')
add('')
add('| Class | Groups | Rubric | Groups | Share | Mean RR@25 before → after | Σ ΔRR | Δ class MRR |')
add('|---|---|---|---|---|---|---|---|')
for c in CLS:
    o = R['overview'][c]; n = o['groups']
    for i, k in enumerate(RUB):
        x = o['rubrics'][k]
        add(f"| {c if i == 0 else ''} | {n if i == 0 else ''} | {k} {RUB[k]} | {x['groups']} | {100 * x['share']:.1f}% | "
            f"{f(x['mean_rr_before'])} → {f(x['mean_rr_after'])} | {sgn(x['sum_rr_delta'])} | {sgn(round(x['sum_rr_delta'] / n, 4))} |")
add('')
chk = R['oof_reproduction']['check']
add('Weighted OOF MRR@25 (class weights 0.25 / 0.20 / 0.55): incumbent ' + f(chk['incumbent']['wcomp'], 4) + ' → fused '
    + f(chk['fused']['wcomp'], 4) + ' (ensemble without lock ' + f(chk['ens']['wcomp'], 4) + '). Per class, incumbent → fused: '
    + ', '.join(f"{c} {f(chk['incumbent'][c], 4)} → {f(chk['fused'][c], 4)}" for c in CLS) + '.')
add('')
add('**What the overview says**')
ov = R['overview']
net = {c: ov[c]['rubrics']['A']['sum_rr_delta'] + ov[c]['rubrics']['C']['sum_rr_delta'] for c in CLS}
add(f"* **Class 3 carries the gain.** {ov['class3']['rubrics']['A']['groups']} of 1,500 groups improve "
    f"({100 * ov['class3']['rubrics']['A']['share']:.1f}%) against {ov['class3']['rubrics']['C']['groups']} that worsen. "
    f"Net Σ ΔRR is {sgn(round(net['class3'], 1))}, i.e. {net['class3'] / 1500:+.4f} class MRR.")
add(f"* **Class 2 gains a little.** {ov['class2']['rubrics']['A']['groups']} improve and {ov['class2']['rubrics']['C']['groups']} "
    f"worsen, net {net['class2'] / 1500:+.4f}.")
add(f"* **Class 1 is flat** ({ov['class1']['rubrics']['A']['groups']} up, {ov['class1']['rubrics']['C']['groups']} down, net "
    f"{net['class1'] / 837:+.4f}). Its incumbent rank 1 is already right in most groups, and the lock keeps it.")
add(f"* **The ceiling is recall, not ranking.** The truth is missing from the pool (E) in {100 * ov['class1']['rubrics']['E']['share']:.1f}% "
    f"/ {100 * ov['class2']['rubrics']['E']['share']:.1f}% / {100 * ov['class3']['rubrics']['E']['share']:.1f}% of class 1 / 2 / 3 "
    f"groups, and lies beyond the cut (D) in {100 * ov['class1']['rubrics']['D']['share']:.1f}% / "
    f"{100 * ov['class2']['rubrics']['D']['share']:.1f}% / {100 * ov['class3']['rubrics']['D']['share']:.1f}%. "
    "No reranker can reach these groups. For classes 1 and 2 the truth is a catalogue compound, so an E there points "
    "at the pool or key path (compare defects D1–D6), not at the model.")
e3 = [e for e in R['examples'] if e['cls'] == 'class3' and e['rubric'] == 'E']
if e3:
    nn = sum(e['step1_query_pool']['truth_test_channel'] == 'none' for e in e3)
    n0 = sum(e['step1_query_pool']['channels']['PubChem'] == 0 for e in e3)
    add(f"* **The class-3 recall misses in the examples have no channel at all.** In {nn} of the {len(e3)} class-3 E examples, "
        f"truth_pc_rank is 0 (the truth is outside the PubChem window) and there is no expansion parent. In {n0} of them "
        "the pool has no PubChem rows at all.")
add('')

for c in CLS:
    add(f'## {c}')
    add('')
    for k in RUB:
        exs = [e for e in R['examples'] if e['cls'] == c and e['rubric'] == k]
        x = R['overview'][c]['rubrics'][k]
        add(f'### {c} · {k} {RUB[k]} ({len(exs)} of {x["groups"]} groups)')
        add('')
        if not exs:
            add('No group of this class falls in this rubric.'); add(''); continue
        for e in exs:
            s1 = e['step1_query_pool']; s2 = e['step2_incumbent']; s3 = e['step3_cut']; s9 = e['step9_outcome']
            add(f"#### {e['qid']} · {c} · {k} {RUB[k]} · {e['cohort']} · fold {e['fold']}")
            ch = s1['channels']
            chan = lambda a: (f"{s1['truth_test_channel']} at test time" if (a['truth'] and c == 'class3') else a['channel'])
            nsp = f"{s1['n_spectra']} spectrum" if s1['n_spectra'] == 1 else f"{s1['n_spectra']} spectra"
            t = (f"1. **Query and pool**: {s1['pool']} pool rows (`n_cand` {s1['n_cand']}), {nsp}; "
                 f"catalogue {ch['catalogue']} · expansion {ch['expansion']} · PubChem {ch['PubChem']}. "
                 + (f"The truth enters through **{s1['truth_test_channel']}** at test time" if s1['truth_test_channel'] != 'none'
                    else "The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent)"))
            if c == 'class3' and 'truth_rank' in s2:
                t += f" (truth_pc_rank {s1.get('truth_pc_rank')}); in the panel its row is the catalogue record, used test-like"
            elif c == 'class3':
                t += f" (truth_pc_rank {s1.get('truth_pc_rank')})"
            add(t + '.')
            tops = ' · '.join(f"{'★' if a['truth'] else ''}{a['cid']} ({chan(a)}, {f(a['baseline'])})" for a in s2['top3'])
            if 'truth_rank' in s2:
                add(f"2. **Incumbent order**: truth at rank **{s2['truth_rank']}** (score {f(s2['truth_baseline'])}, gap to rank 1 "
                    f"{sgn(s2['gap_to_top1'])}). Top 3: {tops}.")
            else:
                add(f"2. **Incumbent order**: no truth row in the pool. Top 3: {tops}.")
            add(f"3. **Top-100 cut**: {s3['kept']} of {s3['of']} rows kept; truth inside: **{'yes' if s3['truth_inside'] else 'no'}**; "
                f"score at the cut {f(s3['baseline_at_cut'])}.")
            if 'step4_raw_evidence' in e:
                add('4. **Raw evidence**, truth | rank 1 (truth\'s rank in the cut): '
                    + ' · '.join(f"`{r['feature']}` {f(r['truth'])} | {f(r['top1'])} ({r['truth_rank_in_cut']})" for r in e['step4_raw_evidence']) + '.')
            if 'step5_expanded' in e:
                add('5. **Expanded features**, truth | rank 1: '
                    + ' · '.join(f"`{r['feature']}` {f(r['truth'])} | {f(r['top1'])}" for r in e['step5_expanded']) + '.')
                add('6. **Rankers** (z truth | z rank 1, truth\'s rank): '
                    + ' · '.join(f"{n} {sgn(v['z_truth'])} | {sgn(v['z_top1'])} ({v['rank_truth']})" for n, v in e['step6_rankers'].items()) + '.')
                d7 = e['step7_xgb_drivers']
                add(f"7. **XGBoost drivers** (fold-{d7['fold_model']} model; margin truth − rank 1 {sgn(d7['margin_truth_minus_top1'])}): "
                    + ' · '.join(f"{sgn(r['delta'])} `{r['feature']}` ({f(r['truth'])} | {f(r['top1'])})" for r in d7['top']) + '.')
                s8 = e['step8_fusion']
                add(f"8. **Fusion**: {s8['lock']}; {s8['rule']}. Final top 3: "
                    + ' · '.join(f"{'★' if a['truth'] else ''}{a['cid']} ({chan(a)}, incumbent rank {a['incumbent_rank']})" for a in s8['final_top3']) + '.')
            if s9.get('rank_after') is not None and 'step5_expanded' in e:
                add(f"9. **Outcome**: rank {s9['rank_before']} → **{s9['rank_after']}**; RR@25 {f(s9['rr_before'])} → **{f(s9['rr_after'])}**.")
            else:
                add(f"9. **Outcome**: RR@25 {f(s9['rr_before'])} → {f(s9['rr_after'])}. {s9.get('note', '')}")
            add('')
OUT.write_text('\n'.join(L) + '\n')
print(json.dumps({'status': 'RENDERED', 'lines': len(L), 'examples': len(R['examples']), 'out': str(OUT)}))
