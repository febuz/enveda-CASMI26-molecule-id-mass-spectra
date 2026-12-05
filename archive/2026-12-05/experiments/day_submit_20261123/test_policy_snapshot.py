"""Control-plane regressions only; no model/data experiment on the laptop."""
from pathlib import Path
import json,sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'final_notebook'))
from source_policy import validate_sources
from submission_policy_snapshot import validate_snapshot_policy


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'notebook.ipynb'
        self.registry={'own':{'nist_status':'excluded_by_documented_lineage','dependencies':[],'evidence':'Primary source'}}
        self.p.write_text(json.dumps({'cells':[{'cell_type':'code','source':['source_registry = '+repr(self.registry)]}]}))
        self.logged=validate_sources(['own'],self.registry)
    def tearDown(self):self.tmp.cleanup()
    def test_unrelated_append_does_not_block(self):
        current={**self.registry,'unrelated':self.registry['own']}
        r=validate_snapshot_policy(self.p,['own'],current,self.logged)
        self.assertTrue(r['matches_logged_snapshot']);self.assertTrue(r['reachable_approvals_unchanged'])
    def test_changed_used_evidence_blocks(self):
        current={'own':{**self.registry['own'],'evidence':'Changed review'}}
        self.assertFalse(validate_snapshot_policy(self.p,['own'],current,self.logged)['reachable_approvals_unchanged'])
    def test_revocation_blocks(self):
        with self.assertRaises(ValueError):
            validate_snapshot_policy(self.p,['own'],{'own':{**self.registry['own'],'nist_status':'prohibited'}},self.logged)
    def test_wrong_log_blocks(self):
        bad={**self.logged,'registry_sha256':'wrong'}
        self.assertFalse(validate_snapshot_policy(self.p,['own'],self.registry,bad)['matches_logged_snapshot'])
    def test_missing_input_blocks(self):
        with self.assertRaises(ValueError):validate_snapshot_policy(self.p,['unknown'],self.registry,self.logged)


if __name__=='__main__':unittest.main()
