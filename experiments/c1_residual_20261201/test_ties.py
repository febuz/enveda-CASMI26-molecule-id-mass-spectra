import unittest
import numpy as np
import polars as pl
from test_residual import fixture
from residual import apply_c1_residual


class TieSafety(unittest.TestCase):
    def test_constant_baseline_stays_identical(self):
        d = fixture().with_columns(pl.lit(1.).alias('baseline'))
        for coefficients in (np.zeros(3), np.array([10., 0., 0.])):
            np.testing.assert_array_equal(apply_c1_residual(d, coefficients, ('cas9_bi',)), d['baseline'])

    def test_nonfinite_model_rejected(self):
        with self.assertRaises(AssertionError):
            apply_c1_residual(fixture(), np.array([np.nan, 0., 0.]), ('cas9_bi',))


if __name__ == '__main__':
    unittest.main()
