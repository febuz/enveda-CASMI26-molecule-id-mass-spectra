"""Metadata contract regressions; numerical results are the preserved remote run."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.cas9_safety.guard import CHECKPOINT, OVERLAY, REPORT_PATH, require_parity
from tools.cas9_safety.audit import audit


class Contract(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT/REPORT_PATH).read_text())

    def check(self, report=None, ckpt=CHECKPOINT, overlay=OVERLAY, torch='2.11.0+cpu'):
        return require_parity(report or self.report, ckpt, overlay, torch)

    def test_exact_record_passes(self):
        self.assertTrue(self.check())

    def test_changed_versions_rejected(self):
        for args in ({'ckpt': '0'*64}, {'overlay': '0'*64}, {'torch': '2.6.0+cpu'}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.check(**args)

    def test_unsafe_reports_rejected(self):
        for key, value in [('status', 'failed'), ('mha_fastpath', True), ('reference_sha256', '0'*64), ('queries', 39)]:
            report = copy.deepcopy(self.report)
            report[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check(report)

    def test_query_regressions_rejected(self):
        for key, value in [('finite', False), ('top1_equal', False), ('spearman', .98), ('max_abs_diff', .003), ('max_abs_diff', float('nan'))]:
            report = copy.deepcopy(self.report)
            report['details'][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check(report)

    def test_input_mismatch_rejected(self):
        self.report['input_manifest']['payload_sha256'] = '0'*64
        with self.assertRaises(ValueError):
            self.check()

    def test_singleton_is_not_rank_evidence(self):
        self.assertEqual(len([d for d in self.report['details'] if not d['informative']]), 1)
        self.assertTrue(self.check())

    def test_quarantine_detects_new_cpu_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'bad.py').write_text('import cas9_overlay\n')
            with patch('subprocess.check_output', return_value=b'bad.py\0'):
                self.assertEqual(audit(root)['active_unguarded_paths'], ['bad.py'])

    def test_notebook_code_scanned_markdown_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/'new.ipynb'
            for kind, expected in [('markdown', True), ('code', False)]:
                path.write_text(json.dumps({'cells': [{'cell_type': kind, 'source': ['import cas9_overlay']}]}))
                with patch('subprocess.check_output', return_value=b'new.ipynb\0'):
                    self.assertEqual(audit(root)['passed'], expected)


if __name__ == '__main__':
    unittest.main()
