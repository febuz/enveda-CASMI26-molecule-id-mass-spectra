import unittest
import polars as pl
from train import compare


class BootstrapSafety(unittest.TestCase):
    def test_seeded_intervals_do_not_depend_on_hash_group_order(self):
        rows = [{'_group':f'q{i:03}-{j}', 'key':f'identity{i:03}', 'cls':f'class{j+1}',
                 'rr':1./(i+1), 'top1':i==0, 'recall25':True, 'truth_in_pool':True}
                for i in range(20) for j in range(3)]
        base = pl.DataFrame(rows)
        candidate = base.with_columns((pl.col('rr')*.9).alias('rr'))
        a = compare(base, candidate)
        b = compare(base.reverse(), candidate.reverse())
        self.assertEqual(a['lo90'], b['lo90'])
        self.assertEqual(a['hi90'], b['hi90'])
        self.assertAlmostEqual(a['delta'], b['delta'])


if __name__ == '__main__':
    unittest.main()
