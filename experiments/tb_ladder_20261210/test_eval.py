"""Tests for the score-estimate copies (build_eval.py, eval_cells.py).

  python3 -I test_eval.py               structure (no RDKit needed) + scoring logic (skipped without RDKit)
  python3 -I test_eval.py --panel DIR   also: the real panel labels of eval_panel.py (OUT_DIR) score 1.0 when every answer is
                                        the truth and 0.0 for the placeholder answer (needs RDKit)
"""
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_eval  # noqa: E402
import eval_cells as ec  # noqa: E402


def _src(c):
    return c['source'] if isinstance(c['source'], str) else ''.join(c['source'])


def test_structure():
    import pytest
    if not (HERE / 'kaggle').exists():
        pytest.skip('Bundled rung notebooks omitted in modular tooling branch')
    with tempfile.TemporaryDirectory() as tmp:
        before = {slug: build_eval.sha(HERE / 'kaggle' / slug / 'notebook.ipynb') for _, _, slug, _ in build_eval.RUNGS}
        with contextlib.redirect_stdout(io.StringIO()):
            sys.argv = ['build_eval.py', tmp]
            build_eval.main()
        for tag, rung, slug, prereg in build_eval.RUNGS:
            src = HERE / 'kaggle' / slug / 'notebook.ipynb'
            assert build_eval.sha(src) == before[slug], f'{slug}: PREREG notebook changed'
            orig = json.loads(src.read_text(encoding='utf-8'))['cells']
            ev = json.loads((Path(tmp) / f'eval_{tag}_{slug}.ipynb').read_text(encoding='utf-8'))['cells']
            added = [i for i, c in enumerate(ev) if (c.get('id') or '').startswith('eval-')]
            assert [ev[i]['id'] for i in added] == ['eval-e0-md', 'eval-e0', 'eval-ez-md', 'eval-ez'], added
            rest = [c for c in ev if not (c.get('id') or '').startswith('eval-')]
            assert len(rest) == len(orig)
            changed = [i for i, (a, b) in enumerate(zip(orig, rest)) if a != b]
            assert len(changed) == 1 and build_eval.first_line(orig[changed[0]]).startswith('# CELL Z '), changed
            assert _src(rest[changed[0]]) == _src(orig[changed[0]]).replace(ec.Z_KEEP_OLD, ec.Z_KEEP_NEW)
            assert build_eval.first_line(ev[added[0] - 1]).startswith('# CELL C02.2 '), 'E0 is not right after C02.2'
            assert build_eval.first_line(ev[added[3] + 2]).startswith('# CELL Z '), 'EZ is not right before Z'
            assert f'EVAL_ARM, EVAL_PREREG = {rung!r}, {prereg!r}' in _src(ev[added[3]])
    print('structure ok: 4 copies; originals byte-identical; only E0, EZ and the Z keep list differ')


def _run_cells(env, glb):
    """Run CELL E0 then CELL EZ (as build_eval.py fills it in) in one namespace, like the notebook kernel does."""
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    out = io.StringIO()
    ez = ec.EZ_CODE.replace("'__ARM__'", repr(glb['_ARM'])).replace("'__PREREG__'", "'test'")
    try:
        with contextlib.redirect_stdout(out):
            exec(compile(ec.E0_CODE, 'E0', 'exec'), glb)
            exec(compile(ez, 'EZ', 'exec'), glb)
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return out.getvalue()


def _key():
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    taut = rdMolStandardize.TautomerEnumerator()

    def key(s):
        m = Chem.MolFromSmiles(s)
        Chem.RemoveStereochemistry(m)
        return Chem.MolToInchiKey(taut.Canonicalize(m))[:14]
    return key


def _fixture(tmp, molecules, answers, arm):
    import hashlib
    root = Path(tmp)
    comp = root / 'input' / 'competitions' / 'enveda-CASMI26-molecule-id-mass-spectra'
    comp.mkdir(parents=True, exist_ok=True)
    for n in ('test.parquet', 'train.parquet'):
        (comp / n).touch()
    (root / 'eval').mkdir(exist_ok=True)
    (root / 'work').mkdir(exist_ok=True)
    ids = sorted(m['molecule_id'] for m in molecules)
    sig = hashlib.md5(','.join(ids).encode()).hexdigest()
    lab = {'panel_id': 'test-' + sig[:8], 'panel_signature': sig, 'n_molecules': len(ids), 'n_spectra': len(ids), 'molecules': molecules}
    (root / 'eval' / 'casmi26_panel_labels.json').write_text(json.dumps(lab), encoding='utf-8')
    with (root / 'work' / 'submission.csv').open('w', encoding='utf-8') as fh:
        fh.write('molecule_id,smiles\n' + ''.join(f'{m},{";".join(answers[m])}\n' for m in ids))
    env = {'CASMI26_PANEL_LABELS': str(root / 'eval' / 'casmi26_panel_labels.json'), 'CASMI26_INPUT_ROOT': str(root / 'input'),
           'CASMI26_EVAL_WORK': str(root / 'work')}
    glb = {'TEST_SIGNATURE': sig, 'SAMPLE_IDS': ids, 'IS_RERUN': True, 'RUN_PIPELINE': True, 'COMP': comp, '_ARM': arm,
           '_TT': {'rows': [{'cell': 'C01', 'ok': True}]}}
    return root, env, glb


def test_scoring():
    try:
        key = _key()
    except ImportError:
        print('scoring skipped: RDKit not installed here')
        return
    assert key('Oc1ccccn1') == key('O=c1cccc[nH]1'), 'RDKit tautomer canonicalisation differs from the assumption of this test'
    truth = {'m_a': ('C[C@@H](C(=O)O)N', 'np'), 'm_b': ('Cn1c(=O)c2c(ncn2C)n(C)c1=O', 'synthetic'),
             'm_c': ('CC(=O)Oc1ccccc1C(=O)O', 'synthetic'), 'm_d': ('Oc1ccccn1', 'np')}
    mols = [{'molecule_id': m, 'truth_key': key(s), 'cohort': c, 'truth_smiles': s} for m, (s, c) in truth.items()]
    filler = ['CCO'] * 25
    r1_answers = {'m_a': ['CC(N)C(=O)O'] + filler[1:],                              # stereo dropped: rank 1
                  'm_b': ['CCO', 'CCN', 'CN1C=NC2=C1C(=O)N(C(=O)N2C)C'] + filler[3:],  # caffeine written differently: rank 3
                  'm_c': filler,                                                    # absent
                  'm_d': ['CCO', 'O=c1cccc[nH]1'] + filler[2:]}                     # other tautomer: rank 2
    with tempfile.TemporaryDirectory() as tmp:
        root, env, glb = _fixture(tmp, mols, r1_answers, 'R1')
        text = _run_cells(env, glb)
        res = json.loads((root / 'work' / 'score_estimate.json').read_text())
        assert abs(res['all']['mrr25'] - round((1 + 1 / 3 + 0 + 1 / 2) / 4, 4)) < 1e-9, res['all']
        assert res['all']['r1'] == 0.25 and res['all']['r25'] == 0.75, res['all']
        assert res['by_cohort']['np']['mrr25'] == 0.75 and res['lb']['lb_estimate'] == 0.531, res
        assert 'EVAL PREFLIGHT: panel' in text and 'SCORE ESTIMATE R1' in text, text
        # R2: one molecule better (m_c found at rank 1), paired against R1's per-molecule file
        (root / 'eval' / 'r1_panel_scores.json').write_text((root / 'work' / 'panel_scores.json').read_text())
        r2_answers = dict(r1_answers, m_c=['O=C(O)c1ccccc1OC(C)=O'] + filler[1:])
        _, env2, glb2 = _fixture(tmp, mols, r2_answers, 'R2')
        _run_cells(env2, glb2)
        res2 = json.loads((root / 'work' / 'score_estimate.json').read_text())
        assert abs(res2['lb']['delta_vs_r1'] - 0.25) < 1e-9 and abs(res2['lb']['lb_estimate'] - 0.781) < 1e-9, res2['lb']
        # E0 stops a run when another test.parquet is visible, or when the labels belong to another panel
        extra = root / 'input' / 'some-dataset'
        extra.mkdir()
        (extra / 'test.parquet').touch()
        try:
            _run_cells(env2, dict(glb2))
            raise SystemExit('E0 accepted a second test.parquet')
        except AssertionError:
            pass
        (extra / 'test.parquet').unlink()
        try:
            _run_cells(env2, dict(glb2, TEST_SIGNATURE='0' * 32))
            raise SystemExit('E0 accepted labels of another panel')
        except AssertionError:
            pass
    # without labels both cells only print
    with tempfile.TemporaryDirectory() as tmp:
        env = {'CASMI26_PANEL_LABELS': str(Path(tmp) / 'none.json'), 'CASMI26_EVAL_WORK': tmp}
        text = _run_cells(env, {'_ARM': 'R3'})
        assert 'no panel labels' in text and not (Path(tmp) / 'score_estimate.json').exists(), text
    print('scoring ok: MRR@25/R@1/R@25 on a 4-molecule fixture (stereo, tautomer, absent), paired delta vs R1, E0 stops on '
          'a second test.parquet and on foreign labels, no-label run prints only')


def check_panel(out_dir):
    key = _key()
    lab = json.loads((Path(out_dir) / 'eval' / 'casmi26_panel_labels.json').read_text())
    bad = [m['molecule_id'] for m in lab['molecules'] if key(m['truth_smiles']) != m['truth_key']]
    assert not bad, ('truth_smiles does not give the metric key', bad)
    for name, pick in (('perfect', lambda m: [m['truth_smiles']] + ['CCO'] * 24), ('placeholder', lambda m: ['CCO'] * 25)):
        with tempfile.TemporaryDirectory() as tmp:
            root, env, glb = _fixture(tmp, lab['molecules'], {m['molecule_id']: pick(m) for m in lab['molecules']}, 'R1')
            _run_cells(env, glb)
            res = json.loads((root / 'work' / 'score_estimate.json').read_text())
            want = 1.0 if name == 'perfect' else 0.0
            assert res['all']['mrr25'] == want, (name, res['all'])
    print(f"panel ok: {lab['panel_id']}, {lab['n_molecules']} molecules, {lab['n_spectra']} spectra, cohorts {lab['cohorts']}; "
          'every truth_smiles gives its metric key; perfect answers score 1.0, the placeholder 0.0')


if __name__ == '__main__':
    test_structure()
    test_scoring()
    if '--panel' in sys.argv:
        check_panel(sys.argv[sys.argv.index('--panel') + 1])
