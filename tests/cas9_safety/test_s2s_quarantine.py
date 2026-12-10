"""The notebook regeneration path must not re-admit quarantined score fields."""
import ast
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
S2S = ROOT / 'experiments/spectrum_to_smiles_20261208'


class S2SQuarantine(unittest.TestCase):
    def test_generator_delegates_to_canonical_not_sidecars(self):
        tree = ast.parse((S2S / 'generators/prepare_e5_full.py').read_text())
        imports = [n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        self.assertNotIn('residual', imports)
        self.assertNotIn('attach_sidecar', [n.id for n in ast.walk(tree) if isinstance(n, ast.Name)])
        literal = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        self.assertIn('joint_matrix_20261206', literal)
        self.assertIn('prepare_e5_full.py', literal)
        self.assertTrue(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                            and n.func.attr == 'run_path' for n in ast.walk(tree)))

    def test_h2o_notebook_feature_guard(self):
        path = S2S / 'kaggle/casmi26-h2o-sparkling-water-reranker/notebook.ipynb'
        nb = json.loads(path.read_text())
        cell = next(''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code'
                    and 'blocked = [c for c in FEATS' in ''.join(c['source']))
        tree = ast.parse(cell)
        selected = []
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ('FEATS', 'blocked') for t in node.targets):
                selected.append(node)
            elif isinstance(node, ast.If) and isinstance(node.test, ast.Name) and node.test.id == 'blocked':
                selected.append(node)
        self.assertEqual(len(selected), 3)
        code = compile(ast.Module(body=selected, type_ignores=[]), '<actual notebook guard>', 'exec')
        for names in (['dmax', 'fp_mlp'], ['dmax', 'cas9_bi'], ['CAS9_JEPA']):
            state = {'REP': {'features': {'base_list': names}}, 'schema': names}
            if any('cas9' in name.lower() for name in names):
                with self.assertRaisesRegex(ValueError, 'quarantined'):
                    exec(code, state)
            else:
                exec(code, state)
                self.assertEqual(state['FEATS'], names)

    def test_standalone_h2o_selector_excludes_legacy_scores(self):
        tree = ast.parse((S2S / 'h2o_validation/sw_pipeline.py').read_text())
        assignment = next(n for n in ast.walk(tree) if isinstance(n, ast.Assign)
                          and any(isinstance(t, ast.Name) and t.id == 'TOK' for t in n.targets))
        tokens = ast.literal_eval(assignment.value)
        self.assertIn('cas9', tokens)
        names = ['dmax', 'cas9_bi', 'CAS9_JEPA', 'truth_rank']
        self.assertEqual([name for name in names if not any(t in name.lower() for t in tokens)], ['dmax'])


if __name__ == '__main__':
    unittest.main()
