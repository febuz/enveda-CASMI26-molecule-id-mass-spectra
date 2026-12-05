"""Remote end-to-end fixture: pair fitting, identity OOF and absent-truth denominator."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import polars as pl


class PipelineSafety(unittest.TestCase):
    def test_oof_pipeline_keeps_empty_group_and_holdout_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            prepared = root/'prepared'
            prepared.mkdir()
            (prepared/'preparation.json').write_text(json.dumps({'holdout_opened': False}))
            rows, universe = [], []
            for i in range(32):
                cohort = 'R3TRAIN' if i < 28 else 'R3DEV'
                key, group = f'identity{i:04}', f'query{i:04}'
                cls = f'class{i % 3 + 1}'
                universe.append({'gid': group, 'key': key, 'cls': cls, 'cohort': cohort})
                if i == 27:
                    continue  # Entire query lost its candidates; it still belongs in the metric.
                for j in range(3):
                    rows.append({'_group': group, 'key': key, 'cls': cls, 'cohort': cohort,
                        'cand_key': f'C{j}', 'label': j == i % 2, 'baseline': 1.-j*.2,
                        'dmax': .1, 'cas9_bi': float(j), 'cas9_jepa': float(-j)})
            pl.DataFrame(rows).write_parquet(prepared/'p00.parquet')
            pl.DataFrame(universe).write_parquet(prepared/'p00_universe.parquet')
            result = subprocess.run([sys.executable, str(Path(__file__).with_name('train.py')),
                                     '--prepared', str(prepared), '--out', str(root/'model')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            report = json.loads((root/'model/report.json').read_text())
            self.assertFalse(report['holdout_opened'])
            self.assertFalse(report['promotion_allowed'])
            self.assertAlmostEqual(report['query_feature_coverage']['cas9_bi'], 27/28)
            self.assertEqual(report['training_cohort_identities'], 28)
            for arm, metrics in report['oof'].items():
                self.assertEqual(metrics['queries'], 28)
                self.assertLess(metrics['candidate_pool_recall'], 1.)
                oof = pl.read_parquet(root/f'model/{arm}_oof.parquet')
                self.assertEqual(oof.filter(pl.col('_group') == 'query0027')['rr'].item(), 0.)


if __name__ == '__main__':
    unittest.main()
