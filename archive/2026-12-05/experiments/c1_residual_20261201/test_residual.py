"""Remote CPU fixtures for score safety, keyed alignment, and honest no-truth metrics."""
import unittest
import numpy as np
import polars as pl
from residual import apply_c1_residual, attach_sidecar, feature_matrix, identity_fold, query_metrics


def fixture():
    return pl.DataFrame({'_group': ['a']*3+['b']*3, 'mid': ['m1']*3+['m2']*3,
        'key': ['identity1']*3+['identity2']*3, 'cls': ['class1']*3+['class2']*3,
        'cand_key': ['A','B','C']*2, 'baseline': [1., .99, .5, .8, .7, .6],
        'dmax': [.8, .1, .1, .1, .1, .1], 'cas9_bi': [-10., 10., 0., 0., 10., -10.],
        'cas9_jepa': [-1., 1., 0., 0., 1., -1.], 'label': [True,False,False,False,False,False]})


class ResidualSafety(unittest.TestCase):
    def test_zero_coefficients_preserve_every_score(self):
        d = fixture()
        np.testing.assert_array_equal(apply_c1_residual(d, np.zeros(3), ('cas9_bi',)), d['baseline'])

    def test_missing_queries_keep_all_scores(self):
        d = fixture().with_columns(pl.lit(float('nan')).alias('cas9_bi'))
        np.testing.assert_array_equal(apply_c1_residual(d, np.array([10., 0., 0.]), ('cas9_bi',)), d['baseline'])

    def test_one_missing_candidate_keeps_its_score(self):
        d = fixture().with_columns(pl.Series('cas9_bi', [float('nan'), 10., 0., 0., 10., -10.]))
        out = apply_c1_residual(d, np.array([10., 0., 0.]), ('cas9_bi',))
        self.assertEqual(out[0], d['baseline'][0])
        self.assertEqual(np.argmax(out[:3]), 0)

    def test_library_winner_protected(self):
        d = fixture()
        out = apply_c1_residual(d, np.array([100., 0., 0.]), ('cas9_bi',))
        self.assertEqual(np.argmax(out[:3]), 0)
        self.assertTrue(out[1] < out[0])

    def test_bound_and_candidate_count(self):
        d = fixture()
        out = apply_c1_residual(d, np.array([100., 100., 100.]), ('cas9_bi',))
        self.assertEqual(len(out), d.height)
        for ii in (slice(0, 3), slice(3, 6)):
            self.assertLessEqual(np.abs(out[ii]-d['baseline'].to_numpy()[ii]).max(), .1*np.std(d['baseline'].to_numpy()[ii])+1e-12)

    def test_truth_absent_retains_query_denominator(self):
        d = fixture()
        m = query_metrics(d, d['baseline'].to_numpy())
        self.assertEqual(m.height, 2)
        self.assertEqual(m['rr'].mean(), .5)
        self.assertFalse(m.filter(pl.col('_group') == 'b')['truth_in_pool'].item())

    def test_relative_features_recomputed_on_pool(self):
        d = fixture().filter(pl.col('_group') == 'a')
        X, _ = feature_matrix(d, ('cas9_bi',))
        self.assertAlmostEqual(X[:, 0].mean(), 0.)
        self.assertAlmostEqual(X[:, 0].std(), 1.)
        self.assertEqual(identity_fold('identity1'), identity_fold('identity1'))

    def test_duplicate_keys_do_not_multiply_rows(self):
        d = fixture().select('mid', 'cand_key').with_columns(pl.lit('duplicate').alias('cand_key'))
        side = d.with_row_index('panel_row').with_columns(pl.lit('hash').alias('panel_sha256'),
            pl.lit(1.).alias('cas9_bi'), pl.lit(2.).alias('cas9_jepa'))
        self.assertEqual(attach_sidecar(d, side, 'hash').height, d.height)
        with self.assertRaises(AssertionError):
            attach_sidecar(d, side.reverse(), 'hash')
        with self.assertRaises(AssertionError):
            attach_sidecar(d, side, 'other hash')


if __name__ == '__main__':
    unittest.main()
