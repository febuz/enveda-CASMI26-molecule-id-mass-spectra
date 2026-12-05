import datetime as dt
import unittest
from unittest.mock import patch
from controller import existing_daily_refs, verify_submission_refs


class ReceiptSafety(unittest.TestCase):
    def test_receipt_requires_authenticated_reference_and_current_utc_day(self):
        row = {'ref':'123','status':'PENDING','public_score':None,
               'description':'DAILY-CODEX-example','date':dt.datetime.now(dt.timezone.utc).isoformat()}
        with patch('controller.query_submissions', return_value=[row]):
            self.assertEqual(existing_daily_refs(), ['123'])
            self.assertEqual(verify_submission_refs(['123'])[0]['status'], 'PENDING')
            with self.assertRaises(AssertionError):
                verify_submission_refs(['made-up'])
        row['date'] = (dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=1)).isoformat()
        with patch('controller.query_submissions', return_value=[row]):
            self.assertEqual(existing_daily_refs(), [])
            with self.assertRaises(AssertionError):
                verify_submission_refs(['123'])


if __name__ == '__main__':
    unittest.main()
