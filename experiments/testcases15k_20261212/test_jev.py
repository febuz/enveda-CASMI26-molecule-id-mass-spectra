#!/usr/bin/env python3
"""Tests for the JEV package that need no notebook run (12-12-2026, Claude 0440f7). Run: python3 test_jev.py"""
import json
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import polars as pl                                             # noqa: E402

from jev import casepdf, ranker                                 # noqa: E402
from jev.notebook_stage import jev_stage                        # noqa: E402

CAF = 'Cn1c(=O)c2c(ncn2C)n(C)c1=O'                              # caffeine C8H10N4O2, [M+H]+ 195.0877
ISO = 'Cn1c(=O)c2[nH]cnc2n(CC)c1=O'                             # an isomer with the same formula
HEAVY = 'CCCCCCCCCCCCCCCC(=O)O'                                 # palmitic acid, wrong mass


def spectra_frame():
    return pl.DataFrame({'molecule_id': ['M1', 'M1'], 'spectrum_id': ['s1', 's2'], 'precursor_mz': [195.0877, 195.0877],
                         'adduct': ['[M+H]+', '[M+H]+'], 'ionization_mode': ['positive', 'positive'],
                         'ms2_mzs': [[110.0713, 138.0662, 195.0877], [138.0662]], 'ms2_normalized_intensities': [[0.4, 1.0, 0.3], [1.0]]})


def test_bins():
    assert casepdf.file_name(1 / 9, 'H5K_0007', 'V39cp') == 'MRR011_H5K_0007_V39cp.pdf'
    assert casepdf.file_name(0.0, 'a', 'v') == 'MRR000_a_v.pdf' and casepdf.file_name(1.0, 'a', 'v') == 'MRR100_a_v.pdf'
    got = {r: casepdf.bin_of(0.0 if r is None else 1.0 / r) for r in (None, 1, 2, 3, 4, 5, 6, 9, 25)}
    assert got[None] == 'MRR0-02' and got[9] == 'MRR0-02' and got[6] == 'MRR0-02' and got[25] == 'MRR0-02', got
    assert got[5] == 'MRR02-04' and got[4] == 'MRR02-04' and got[3] == 'MRR02-04', got       # 0.20, 0.25, 0.33
    assert got[2] == 'MRR04-06' and got[1] == 'MRR08-10', got                                # 0.50, 1.00


def synth(n, seed, helpful):
    """n cases of 25; with helpful=True the truth has a lower mass penalty than the candidates above it."""
    rng = np.random.default_rng(seed)
    cases = []
    for i in range(n):
        t = int(rng.integers(0, 12))
        rows = []
        for j in range(25):
            f = {k: 0.0 for k in ranker.FEATURES}
            f['f_mass_pen'] = float(rng.random()) if not helpful else (0.0 if j == t else float(0.5 + rng.random()))
            rows.append({'rank': j + 1, 'demote': False, 'is_truth': j == t, **f})
        cases.append({'case_id': f'c{i}', 'metric_key': f'k{i}', 'bucket': 'DEV' if i % 5 == 0 else 'TRAIN', 'rows': rows})
    return cases


def test_ranker():
    cases = synth(400, 0, helpful=False)
    cm = ranker.CaseMatrix(cases)
    zero = np.zeros(len(ranker.FEATURES))
    base = cm.truth_ranks(zero)
    assert all(int(b) == c['rows'].index(next(r for r in c['rows'] if r['is_truth'])) + 1 for b, c in zip(base, cases))
    assert ranker.apply_order(cm, 0, zero)[0] == list(range(25))                              # zero weights keep the notebook's order
    r1, _, _ = ranker.fit_oof(cases)
    lo, hi = r1['delta_ci95']
    assert lo < 0.03 and r1['delta_mrr25'] < 0.03, r1['delta_mrr25']                          # noise feature: no real gain out of fold
    r2, _, w = ranker.fit_oof(synth(400, 1, helpful=True))
    assert r2['delta_mrr25'] > 0.3 and r2['delta_ci95'][0] > 0.2, r2['delta_mrr25']           # informative feature: clear gain
    assert all(x[ranker.FEATURES.index('f_mass_pen')] > 0 for x in w.values())
    # shuffled truth: the same informative data with the label moved to a random row must not gain
    rng = np.random.default_rng(5)
    sh = synth(400, 1, helpful=True)
    for c in sh:
        k = int(rng.integers(0, 12))
        for j, r in enumerate(c['rows']):
            r['is_truth'] = j == k
    r3, _, _ = ranker.fit_oof(sh)
    assert r3['delta_mrr25'] < 0.03, r3['delta_mrr25']
    # a demoted candidate goes below every non-demoted one, and nothing disappears
    one = synth(1, 2, helpful=False)
    one[0]['rows'][0]['demote'] = True
    order, _ = ranker.apply_order(ranker.CaseMatrix(one), 0, zero)
    assert order[-1] == 0 and sorted(order) == list(range(25))
    # short lists and empty lists
    short = [{'case_id': 's', 'metric_key': 's', 'bucket': 'DEV', 'rows': one[0]['rows'][1:4]}, {'case_id': 'e', 'metric_key': 'e', 'bucket': 'DEV', 'rows': []}]
    for k, r in enumerate(short[0]['rows']):
        r['rank'] = k + 1
    cm = ranker.CaseMatrix(short)
    assert ranker.apply_order(cm, 0, zero)[0] == [0, 1, 2] and ranker.apply_order(cm, 1, zero)[0] == []


def test_stage_switch():
    by = {'M1': [(HEAVY, 'K1'), (ISO, 'K2'), (CAF, 'K3')]}
    t = spectra_frame()
    with tempfile.TemporaryDirectory() as d:
        out, st = jev_stage(by, t, {'jev_work': d})                                           # default: off
        assert out is by and st == {'on': False} and not os.listdir(d)
        out, st = jev_stage(by, t, {'jev_on': True, 'jev_work': d})                           # on, live: no log file
        assert st['log'] == 'off' and not os.listdir(d), os.listdir(d)
        assert sorted(out['M1']) == sorted(by['M1']), 'een kandidaat verdwenen of toegevoegd'
        out2, st2 = jev_stage(by, t, {'jev_on': True, 'jev_log': 'records', 'jev_work': d})    # logging on: same lists
        assert out2 == out and os.listdir(d) == ['jev_stage_log.jsonl']
        rec = json.loads(Path(d, 'jev_stage_log.jsonl').read_text())
        assert rec['molecule_id'] == 'M1' and len(rec['order']) == 3
        w = {'f_mass_pen': 4.0}
        out3, st3 = jev_stage(by, t, {'jev_on': True, 'jev_weights': w, 'jev_work': d})
        assert out3['M1'][-1][1] == 'K1' and st3['top1_changed'] == 1, out3                    # the wrong mass drops to the end


def ctx_rows(smiles, precursor, adduct, peaks):
    from jev.ruleset import evaluate
    mode = 'positive' if adduct.endswith('+') else 'negative'
    sp = [{'spectrum_id': 's', 'precursor_mz': precursor, 'adduct': adduct, 'ionization_mode': mode, 'mzs': [p[0] for p in peaks], 'ints': [p[1] for p in peaks]}]
    return evaluate(smiles, sp, {})[1]


def test_chemistry():
    from jev.ruleset import FEATURES, SIGN, weight_vector
    assert len(FEATURES) == len(SIGN) == 9, FEATURES
    assert weight_vector({'f_mass_pen': 2.0}).count(0.0) == 8
    try:
        weight_vector({'f_bestaat_niet': 1.0})
        raise SystemExit('onbekend kenmerk geaccepteerd')
    except AssertionError:
        pass
    # paracetamol and its isomer methyl anthranilate, with paracetamol's main fragments (152.0706 -> 110.0600 ketene loss, 93.0335, 65.0386)
    pk = [(110.0600, 1.0), (93.0335, 0.15), (65.0386, 0.3)]
    a, b = (ctx_rows(s, 152.0706, '[M+H]+', pk) for s in ('CC(=O)Nc1ccc(O)cc1', 'COC(=O)c1ccccc1N'))
    assert a['R6_fragment_coverage'].feature == b['R6_fragment_coverage'].feature          # same formula: R6 cannot separate them
    assert a['R7_bond_energy'].feature > b['R7_bond_energy'].feature + 0.1, (a['R7_bond_energy'], b['R7_bond_energy'])
    assert a['R12_neutral_loss'].feature == 1.0 and b['R12_neutral_loss'].feature == -1.0, (a['R12_neutral_loss'], b['R12_neutral_loss'])
    # water-loss precursor: an alcohol fits, its ether isomer does not
    al, et = (ctx_rows(s, 57.0699, '[M-H2O+H]+', [(41.0386, 1.0)])['R8_adduct_chemistry'].feature for s in ('CCCCO', 'CCOCC'))
    assert al == 0.0 and et == 0.5
    # deprotonated molecule: acid fits, ester does not
    ac, es = (ctx_rows(s, 121.0295, '[M-H]-', [(77.0397, 1.0)])['R8_adduct_chemistry'].feature for s in ('OC(=O)c1ccccc1', 'O=COc1ccccc1'))
    assert ac == 0.0 and es == 1.0, (ac, es)
    # phosphocholine ion 184.0733
    pc = 'CCCCCCCC(=O)OCC(COP(=O)([O-])OCC[N+](C)(C)C)OC(=O)CCCCCCC'
    r = ctx_rows(pc, 510.3190, '[M+H]+', [(184.0733, 1.0), (104.1070, 0.1)])
    assert r['R14_diagnostic_ion'].feature == 1.0, r['R14_diagnostic_ion']
    # a sugar ester of MW ~ 800: fragmenter speed
    import time
    big = 'CC1C(C(C(C(O1)OCC2C(C(C(C(O2)OC3=C(OC4=CC(=CC(=C4C3=O)O)O)C5=CC(=C(C=C5)O)O)O)O)O)O)O)OC(=O)C=CC6=CC=C(C=C6)O'
    t0 = time.time()
    x = ctx_rows(big, 757.1974, '[M+H]+', [(303.0499, 1.0), (465.1028, 0.2), (147.0441, 0.5), (129.0546, 0.1), (85.0284, 0.2)])
    dt = time.time() - t0
    print(f'   grote glycoside: {dt * 1000:.0f} ms, energie {x["R7_bond_energy"].feature:.3f}, verlies: {x["R12_neutral_loss"].explanation}, ionen: {x["R14_diagnostic_ion"].explanation}')
    assert x['R7_bond_energy'].feature > 0.1 and dt < 3


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            print('ok', name)
