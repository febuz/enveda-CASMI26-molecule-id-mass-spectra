"""Tests for lpt_shard. Run: python3 -m unittest discover -s experiments/dual_gpu_shard_20261213 -p 'test_*.py'"""
import random
import unittest

from lpt_shard import device_for_shard, imbalance, lpt_assign, shard_loads, split_rows


def synthetic(seed=20261213, n=4000):
    # Candidate counts per molecule, in the range reported for stage-10c (150-4200).
    rng = random.Random(seed)
    return {f'M{i:05d}': rng.randint(150, 4200) for i in range(n)}


def window_stats(rows):
    """Per-molecule float64 statistics: sum, max, and rank of the largest score in the group."""
    out = {}
    for key, scores in rows.items():
        s = sorted(scores, reverse=True)
        out[key] = (sum(scores), max(scores), s.index(max(scores)))
    return out


class TestLPT(unittest.TestCase):
    def test_every_molecule_once_in_range(self):
        sizes = synthetic()
        a = lpt_assign(sizes, k=2)
        self.assertEqual(set(a), set(sizes))
        self.assertTrue(all(v in (0, 1) for v in a.values()))

    def test_deterministic_regardless_of_dict_order(self):
        sizes = synthetic(n=300)
        shuffled = dict(reversed(list(sizes.items())))
        self.assertEqual(lpt_assign(sizes, 2), lpt_assign(shuffled, 2))

    def test_balance_on_synthetic_stage10c_sizes(self):
        sizes = synthetic()
        a = lpt_assign(sizes, 2)
        self.assertLess(imbalance(a, sizes, 2), 1.001)

    def test_empty_and_single(self):
        self.assertEqual(lpt_assign({}, 2), {})
        self.assertEqual(lpt_assign({'x': 5}, 2), {'x': 0})

    def test_bad_k_and_negative(self):
        with self.assertRaises(ValueError):
            lpt_assign({'x': 1}, 0)
        with self.assertRaises(ValueError):
            lpt_assign({'x': -1}, 2)

    def test_shard_loads_sum_to_total(self):
        sizes = synthetic(n=500)
        a = lpt_assign(sizes, 2)
        self.assertEqual(sum(shard_loads(a, sizes, 2)), sum(sizes.values()))


class TestParity(unittest.TestCase):
    def test_sharded_window_stats_equal_unsharded_exactly(self):
        rng = random.Random(7)
        sizes = {f'M{i:03d}': rng.randint(1, 60) for i in range(200)}
        rows = [(k, rng.random()) for k, n in sizes.items() for _ in range(n)]
        grouped = {}
        for k, v in rows:
            grouped.setdefault(k, []).append(v)
        whole = window_stats(grouped)

        a = lpt_assign(sizes, 2)
        parts = split_rows(rows, key_of=lambda r: r[0], assign=a)
        merged = {}
        for part in parts:
            g = {}
            for k, v in part:
                g.setdefault(k, []).append(v)
            merged.update(window_stats(g))
        self.assertEqual(whole, merged)  # exact float64 equality, no tolerance

    def test_no_molecule_split_across_shards(self):
        rng = random.Random(3)
        sizes = {f'M{i:03d}': rng.randint(1, 30) for i in range(120)}
        rows = [(k, i) for k, n in sizes.items() for i in range(n)]
        a = lpt_assign(sizes, 2)
        parts = split_rows(rows, key_of=lambda r: r[0], assign=a)
        seen = {}
        for s, part in enumerate(parts):
            for k, _ in part:
                self.assertEqual(seen.setdefault(k, s), s)


class TestDevice(unittest.TestCase):
    def test_device_strings(self):
        self.assertEqual(device_for_shard(0, 2), 'cuda:0')
        self.assertEqual(device_for_shard(1, 2), 'cuda:1')
        self.assertEqual(device_for_shard(1, 1), 'cpu')
        self.assertEqual(device_for_shard(0, 0), 'cpu')


if __name__ == '__main__':
    unittest.main()
