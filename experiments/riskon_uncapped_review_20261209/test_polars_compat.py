"""No inference/checkpoints. Test complete iteration and cleanup on old Polars."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import polars as pl
from polars_batch_compat import query_batches

class CompatibilityTests(unittest.TestCase):
    def test_complete_order_and_duplicates(self):
        for n in (0,1,601,4097,50001):
            source=pl.DataFrame({'id':range(n),'duplicate': [7]*n})
            with query_batches(source.lazy(),4096) as batches:
                parts=list(batches)
            actual=pl.concat(parts) if parts else source.head(0)
            self.assertTrue(actual.equals(source))
            self.assertTrue(all(b.height<=4096 for b in parts))

    def test_early_exit_cleans_disk(self):
        with tempfile.TemporaryDirectory() as parent:
            factory=tempfile.TemporaryDirectory
            with patch('polars_batch_compat.TemporaryDirectory',
                       side_effect=lambda **kw:factory(dir=parent,**kw)):
                with query_batches(pl.DataFrame({'id':range(100)}).lazy(),3) as batches:
                    self.assertEqual(next(iter(batches)).height,3)
            self.assertEqual(list(Path(parent).iterdir()),[])

    def test_invalid_batch_size(self):
        with self.assertRaises(ValueError):
            with query_batches(pl.DataFrame({'id':[1]}).lazy(),0):pass

if __name__=='__main__':unittest.main()
