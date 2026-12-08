"""The active source check accepts only individually reviewed evidence."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.cas9_safety.audit import REVIEW_FILE, audit


class ReviewedSourceContract(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        self.source = self.root / 'metadata.py'
        self.source.write_text('MODEL_LINEAGE = "CAS9 molecular features"\n')
        self.entry = dict(
            path=self.source.name,
            sha256=hashlib.sha256(self.source.read_bytes()).hexdigest(),
            role='reference_or_unaffected_components',
            evidence='Literal lineage label in this fixture',
        )
        self.write_manifest([self.entry])

    def write_manifest(self, entries):
        manifest = self.root / REVIEW_FILE
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps({'schema_version': 1, 'sources': entries}))

    def audit_paths(self, *names):
        with patch('subprocess.check_output', return_value=b'\0'.join(name.encode() for name in names) + b'\0'):
            return audit(self.root)

    def test_exact_review_retains_inventory_row(self):
        result = self.audit_paths(self.source.name)
        self.assertTrue(result['passed'])
        self.assertEqual(len(result['paths']), 1)
        self.assertEqual(result['paths'][0]['review']['sha256'], self.entry['sha256'])

    def test_new_path_cannot_inherit_review(self):
        other = self.root / 'copy.py'
        other.write_bytes(self.source.read_bytes())
        result = self.audit_paths(self.source.name, other.name)
        self.assertFalse(result['passed'])
        self.assertEqual(result['active_unguarded_paths'], [other.name])

    def test_changed_reviewed_bytes_fail_even_if_text_marker_is_gone(self):
        self.source.write_text('MODEL_LINEAGE = "changed"\n')
        result = self.audit_paths(self.source.name)
        self.assertFalse(result['passed'])
        self.assertEqual(result['paths'][0]['status'], 'BLOCKED_SOURCE_CHANGED_SINCE_REVIEW')

    def test_missing_reviewed_file_and_duplicate_rows_fail(self):
        self.assertEqual(self.audit_paths()['missing_review_paths'], [self.source.name])
        self.write_manifest([self.entry, self.entry])
        with self.assertRaisesRegex(ValueError, 'duplicate source review'):
            self.audit_paths(self.source.name)

    def test_manifest_cannot_declare_cpu_checkpoint_parity(self):
        self.write_manifest([dict(self.entry, role='cpu_encoder_allowed')])
        with self.assertRaisesRegex(ValueError, 'Invalid or duplicate'):
            self.audit_paths(self.source.name)
