"""Cells that turn a TB-ladder notebook into its score-estimate copy (build_eval.py). Evaluation only: CELL E0 and CELL EZ read,
they never change data, rankings or submission.csv. Without panel labels both print one line and the run is a normal run.

E0 (after CELL C02.2, where COMP, TEST_SIGNATURE, IS_RERUN and SAMPLE_IDS exist): before hours of compute, checks that the
   mounted competition folder is the panel the labels belong to, that the labels sit outside the input tree (the stages glob
   /kaggle/input/**), that the run takes the full pipeline, and that no other test.parquet/train.parquet is visible.
EZ (before CELL Z): scores /kaggle/working/submission.csv with the competition metric (MRR@25 per molecule on the metric key, the
   same function as experiments/engine_fusion_20261205/fusion_cell.py), with R@1, R@25, per cohort and a 90% bootstrap band;
   with R1's per-molecule file it adds the paired delta against R1 and the anchored LB estimate. Writes score_estimate.json
   and panel_scores.json, which CELL Z keeps.
"""

E0_MD = ('**E0 · Eval preflight (panel mode)** · *guard / audit (reads only)*\n\n'
         'Score-estimate copy. Without panel labels this cell prints one line and the run is a normal run. With panel labels '
         '(mounted outside `/kaggle/input`) it stops the run early if the competition folder is not the labelled panel, if the '
         'run would take the fast path, or if another `test.parquet`/`train.parquet` is visible to the stages that search '
         '`/kaggle/input`.')

E0_CODE = '''# CELL E0 | Eval preflight (panel mode) | guard / audit (reads only)
# Score-estimate copy (Claude lane2, 10-12-2026; build_eval.py). CELL E0 and CELL EZ are the only additions to the ladder
# notebook, plus two file names on CELL Z's keep list. Nothing here changes data, rankings or submission.csv.
import glob as _e0_glob, json as _e0_json, os as _e0_os
from pathlib import Path as _E0P
EVAL_LABELS = _E0P(_e0_os.environ.get('CASMI26_PANEL_LABELS', '/kaggle/eval/casmi26_panel_labels.json'))
EVAL_MODE = EVAL_LABELS.is_file()
if not EVAL_MODE:
    print('EVAL PREFLIGHT: no panel labels at', EVAL_LABELS, '- normal run, no score estimate', flush=True)
else:
    _e0_in = _e0_os.environ.get('CASMI26_INPUT_ROOT', '/kaggle/input')
    _e0_root = str(_E0P(_e0_in).resolve()).rstrip('/') + '/'
    assert not str(EVAL_LABELS.resolve()).startswith(_e0_root), 'the panel labels must stay outside the input tree (the stages glob it)'
    _e0_lab = _e0_json.loads(EVAL_LABELS.read_text(encoding='utf-8'))
    assert _e0_lab['panel_signature'] == TEST_SIGNATURE, ('the labels belong to another test.parquet', _e0_lab['panel_signature'], TEST_SIGNATURE)
    assert len(SAMPLE_IDS) == _e0_lab['n_molecules'], ('sample_submission.csv does not match the panel', len(SAMPLE_IDS))
    assert IS_RERUN and RUN_PIPELINE, 'the panel run must take the full (scoring-rerun) pipeline'
    _e0_seen = sorted(str(_E0P(p).resolve()) for p in _e0_glob.glob(_e0_in.rstrip('/') + '/**/*.parquet', recursive=True)
                      if _E0P(p).name in ('test.parquet', 'train.parquet'))
    _e0_comp = sorted(str((_E0P(COMP) / n).resolve()) for n in ('test.parquet', 'train.parquet'))
    assert _e0_seen == _e0_comp, ('other test/train files are visible to the stages that search the input tree', _e0_seen)
    print(f"EVAL PREFLIGHT: panel {_e0_lab['panel_id']} ({_e0_lab['n_molecules']} molecules, {_e0_lab['n_spectra']} spectra); "
          'labels outside the input tree, signature matches, full pipeline, no other test/train file visible', flush=True)
'''

EZ_MD = ('**EZ · Score estimate on the labelled panel** · *evaluation (reads only)*\n\n'
         'Scores `submission.csv` against the panel labels with the competition metric (MRR@25 per molecule on the metric key), '
         'with R@1, R@25, the split by cohort and a 90% bootstrap band. With R1\'s `panel_scores.json` next to the labels it adds '
         'the paired difference against R1 and the anchored LB estimate. Every panel identity is in train and every pretrained '
         'checkpoint has seen it, so the level is an upper bound: the number catches breakage and large regressions, it does not '
         'rank R1–R4. Without panel labels it does nothing.')

EZ_CODE = '''# CELL EZ | Score estimate on the labelled panel | evaluation (reads only)
# Score-estimate copy (Claude lane2, 10-12-2026; build_eval.py). Reads /kaggle/working/submission.csv and the panel labels;
# writes score_estimate.json and panel_scores.json (kept by CELL Z). submission.csv is not touched.
EVAL_ARM, EVAL_PREREG = '__ARM__', '__PREREG__'


def _ez_main():
    import csv, json, os, random
    from pathlib import Path
    work = Path(os.environ.get('CASMI26_EVAL_WORK', '/kaggle/working'))
    if not globals().get('EVAL_MODE'):
        print(f'SCORE ESTIMATE {EVAL_ARM}: no panel labels, so no estimate (normal on Kaggle and on the real test)', flush=True)
        return None
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    taut, cache = rdMolStandardize.TautomerEnumerator(), {}

    def key(smiles):   # the metric key, as experiments/engine_fusion_20261205/fusion_cell.py metric_key
        if smiles not in cache:
            mol = Chem.MolFromSmiles(smiles) if smiles else None
            k = None
            if mol is not None:
                Chem.RemoveStereochemistry(mol)
                k = (Chem.MolToInchiKey(taut.Canonicalize(mol)) or '')[:14] or None
            cache[smiles] = k
        return cache[smiles]

    labels_path = Path(EVAL_LABELS)
    lab = json.loads(labels_path.read_text(encoding='utf-8'))
    truth = {m['molecule_id']: m for m in lab['molecules']}
    with (work / 'submission.csv').open(newline='', encoding='utf-8') as fh:
        rd = csv.DictReader(fh)
        assert rd.fieldnames == ['molecule_id', 'smiles'], rd.fieldnames
        sub = {r['molecule_id']: [s.strip() for s in (r['smiles'] or '').split(';')] for r in rd}
    assert set(sub) == set(truth), ('submission ids differ from the panel ids', len(set(sub) ^ set(truth)))
    per = []
    for mid in sorted(truth):
        smis = sub[mid][:25]
        rank = next((i + 1 for i, s in enumerate(smis) if key(s) == truth[mid]['truth_key']), None)
        per.append({'molecule_id': mid, 'cohort': truth[mid]['cohort'], 'rank': rank, 'rr': 1.0 / rank if rank else 0.0,
                    'n_smiles': len(sub[mid]), 'n_invalid': sum(key(s) is None for s in smis)})
    rng = random.Random(20261210)

    def band(values, b=2000):
        n = len(values)
        means = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(b))
        return [round(means[int(0.05 * b)], 4), round(means[int(0.95 * b) - 1], 4)]

    def summary(rows):
        rr = [r['rr'] for r in rows]
        n = len(rr)
        return {'n': n, 'mrr25': round(sum(rr) / n, 4), 'mrr25_band90': band(rr),
                'r1': round(sum(r['rank'] == 1 for r in rows) / n, 4), 'r25': round(sum(r['rank'] is not None for r in rows) / n, 4)}

    res = {'arm': EVAL_ARM, 'prereg': EVAL_PREREG, 'panel_id': lab['panel_id'], 'panel_signature': lab['panel_signature'],
           'all': summary(per), 'by_cohort': {c: summary([r for r in per if r['cohort'] == c]) for c in sorted({r['cohort'] for r in per})},
           'invalid_smiles': sum(r['n_invalid'] for r in per), 'rows_not_25': sum(r['n_smiles'] != 25 for r in per)}
    anchor_lb = float(os.environ.get('CASMI26_ANCHOR_LB', '0.531'))
    anchor = os.environ.get('CASMI26_ANCHOR_SRC', 'R1 taken at the TB-531 base LB 0.531 (R1 not scored yet; prereg 0.520-0.540)')
    r1_path = Path(os.environ.get('CASMI26_R1_PANEL_SCORES', str(labels_path.parent / 'r1_panel_scores.json')))
    est = None
    if EVAL_ARM == 'R1':
        est = {'lb_estimate': anchor_lb, 'anchor': anchor, 'note': 'R1 is the anchor; its delta is 0 by construction'}
    elif r1_path.is_file():
        r1 = json.loads(r1_path.read_text(encoding='utf-8'))
        if r1.get('arm') == 'R1' and r1.get('panel_signature') == lab['panel_signature']:
            r1_rr = {r['molecule_id']: r['rr'] for r in r1['per_molecule']}
            d = [r['rr'] - r1_rr[r['molecule_id']] for r in per if r['molecule_id'] in r1_rr]
            dm, db = sum(d) / len(d), band(d)
            est = {'lb_estimate': round(anchor_lb + dm, 4), 'lb_band90': [round(anchor_lb + db[0], 4), round(anchor_lb + db[1], 4)],
                   'delta_vs_r1': round(dm, 4), 'delta_band90': db, 'n_paired': len(d), 'anchor': anchor}
        else:
            est = {'note': f'{r1_path} is not R1 on this panel; no anchored estimate'}
    res['lb'] = est
    res['cells_not_ok'] = [r.get('cell') for r in (globals().get('_TT') or {}).get('rows', []) if not r.get('ok', True)]
    try:
        rec = json.loads((work / 'stage_receipts.json').read_text(encoding='utf-8'))
        res['stages_without_files'] = [s.get('stage') for s in rec.get('stages', []) if not s.get('left_files')]
    except Exception as e:
        res['stages_without_files'] = f'stage_receipts.json not readable: {e!r}'[:200]
    res['caveat'] = ('Every panel identity is in train and every pretrained checkpoint saw it (19,592 exposed train rows); removing '
                     'the identities from train.parquet only cleans what the notebook builds at runtime. The level is an upper '
                     'bound and the delta favours arms with more train-trained scorers. Use it to catch breakage and large '
                     'regressions, not to rank R1-R4.')
    (work / 'score_estimate.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    (work / 'panel_scores.json').write_text(json.dumps({'arm': EVAL_ARM, 'panel_signature': lab['panel_signature'],
                                                        'per_molecule': per}, indent=1), encoding='utf-8')
    a = res['all']
    print(f"SCORE ESTIMATE {EVAL_ARM} on panel {lab['panel_id']}: {a['n']} molecules", flush=True)
    print(f"  MRR@25 {a['mrr25']:.3f} (90% band {a['mrr25_band90'][0]:.3f}-{a['mrr25_band90'][1]:.3f}) | R@1 {a['r1']:.3f} | R@25 {a['r25']:.3f}")
    for c, s in res['by_cohort'].items():
        print(f"  {c:<10} n={s['n']:>3}  MRR@25 {s['mrr25']:.3f} ({s['mrr25_band90'][0]:.3f}-{s['mrr25_band90'][1]:.3f}) | R@1 {s['r1']:.3f} | R@25 {s['r25']:.3f}")
    if est and 'delta_vs_r1' in est:
        print(f"  vs R1, paired over {est['n_paired']} molecules: {est['delta_vs_r1']:+.3f} (90% band {est['delta_band90'][0]:+.3f} to {est['delta_band90'][1]:+.3f})")
        print(f"  LB estimate {est['lb_estimate']:.3f} (90% band {est['lb_band90'][0]:.3f}-{est['lb_band90'][1]:.3f}); anchor: {anchor}; prereg {EVAL_PREREG}")
    elif EVAL_ARM == 'R1':
        print(f'  R1 is the anchor ({anchor}). Before R2-R4: copy this panel_scores.json next to the labels as r1_panel_scores.json.')
    else:
        print(f"  no LB estimate: {(est or {}).get('note', 'r1_panel_scores.json missing next to the labels')}; prereg {EVAL_PREREG}")
    print(f"  invalid SMILES {res['invalid_smiles']}, rows without 25 answers {res['rows_not_25']}, cells that raised: "
          f"{res['cells_not_ok'] or 'none'}, late stages without output files: {res['stages_without_files'] or 'none'}")
    print('  ' + res['caveat'], flush=True)
    return res


try:
    EVAL_RESULT = _ez_main()
except Exception as _ez_e:
    EVAL_RESULT = None
    print('SCORE ESTIMATE not computed (submission.csv untouched):', repr(_ez_e)[:400], flush=True)
'''

Z_KEEP_OLD = "'cell_timing.json'}"
Z_KEEP_NEW = "'cell_timing.json', 'score_estimate.json', 'panel_scores.json'}"
