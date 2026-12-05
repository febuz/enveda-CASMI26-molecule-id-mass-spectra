import datetime as dt
from pathlib import Path
import tempfile
import unittest
from zoneinfo import ZoneInfo
from controller import checked_artifacts, command, due_phase, write_json


class DailySafety(unittest.TestCase):
    def test_schedule_and_retry_do_not_duplicate_a_completed_phase(self):
        now = dt.datetime(2026,12,2,16,0,tzinfo=ZoneInfo('Europe/Amsterdam'))
        self.assertEqual(due_phase({}, now), 'research')
        self.assertEqual(due_phase({'research':{'outcome':'done'}}, now), 'release')
        self.assertEqual(due_phase({'research':{'attempts':2},'release':{'attempts':8}}, now), None)

    def test_retry_cooldown_does_not_block_the_next_phase(self):
        now = dt.datetime(2026,12,2,21,0,tzinfo=ZoneInfo('Europe/Amsterdam'))
        state = {'research':{'outcome':'done'},'release':{'attempts':1,'finished_utc':now.astimezone(dt.timezone.utc).isoformat()}}
        self.assertEqual(due_phase(state, now), 'paper')

    def test_executor_keeps_sandbox_and_inherits_model(self):
        cmd = command({'codex_binary':'/real/codex','checkout':'/project','writable_dirs':['/evidence']}, Path('/result'))
        self.assertIn('workspace-write', cmd)
        self.assertNotIn('--model', cmd)
        self.assertFalse(any('dangerously' in arg for arg in cmd))

    def test_artifacts_need_real_files_within_authorized_roots(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'receipt.json'
            write_json(path, {'status':'tested'})
            self.assertEqual(checked_artifacts([str(path)], [temp]), [str(path.resolve())])
            with self.assertRaises(AssertionError):
                checked_artifacts([str(path)], ['/different-project'])


if __name__ == '__main__':
    unittest.main()
