import json
from pathlib import Path
import tempfile
import unittest
from registry import summarize, sync, live_official_rows
from types import SimpleNamespace

MODEL={'kernel':'owner/model','kernel_version':1,'notebook_sha256':'a'*64}
CELL={'cls':'class2','stratum':'non_msg','n':108,'pool_limit':60,'n_in_pool':90,'n_top25':85,'n_top1':41,'mrr25':.5035156752166668}
OFFICIAL=[{'ref':'123','publicScore':'.385','status':'COMPLETE','date':'now','description':'test'}]
BINDING={'submission_ref':'123',**MODEL}

class Contracts(unittest.TestCase):
    def test_partition(self):
        r=summarize(CELL)
        self.assertEqual([r[k] for k in ('n_absent','n_rank26_to_pool','n_rank2_to25','n_top1')],[18,5,44,41])
        self.assertAlmostEqual(r['pool_recall']*r['conditional_mrr25'],r['mrr25'])
        self.assertAlmostEqual(r['retrieval_loss']+r['ranking_loss'],1-r['mrr25'])
    def test_impossible_counts(self):
        with self.assertRaises(ValueError):summarize({**CELL,'n_in_pool':80})
    def test_inconsistent_mrr(self):
        with self.assertRaises(ValueError):summarize({**CELL,'mrr25':.99})
    def test_estimate_not_measurement(self):
        with self.assertRaises(ValueError):summarize({'cls':'class1','mrr25':.8})
    def evidence(self,root,**changes):
        folder=root/'reports/submission_class_metrics/evidence';folder.mkdir(parents=True)
        item={'model':MODEL,'scope':'development_proxy','cohort_id':'test','cohort_sha256':'b'*64,'cells':[CELL],**changes}
        (folder/'test.json').write_text(json.dumps(item))
    def test_exact_binding_and_missing_class(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.evidence(root)
            r=sync(root,OFFICIAL,[BINDING]);s=r['submissions'][0]
            self.assertEqual(s['classes']['class1']['status'],'not_measured')
            self.assertEqual(s['classes']['class2']['evaluations'][0]['n_absent'],18)
            self.assertEqual(s['official_public_mrr25'],.385)
    def test_new_version_never_inherits(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.evidence(root)
            r=sync(root,OFFICIAL,[{**BINDING,'kernel_version':2}])
            self.assertEqual(r['submissions'][0]['classes']['class2']['status'],'not_measured')
    def test_new_hash_never_inherits(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.evidence(root)
            r=sync(root,OFFICIAL,[{**BINDING,'notebook_sha256':'c'*64}])
            self.assertEqual(r['submissions'][0]['classes']['class2']['status'],'not_measured')
    def test_sample_test_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.evidence(root,sample_execution_only=True)
            r=sync(root,OFFICIAL,[BINDING]);self.assertEqual(len(r['evidence_errors']),1)
            self.assertEqual(r['submissions'][0]['classes']['class2']['status'],'not_measured')
    def test_conflicting_receipts(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.evidence(root)
            r=sync(root,OFFICIAL,[BINDING,{**BINDING,'kernel_version':2}])
            self.assertEqual(r['submissions'][0]['classes']['class2']['status'],'not_measured')
            self.assertTrue(r['evidence_errors'])
    def test_official_refresh(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);sync(root,[{**OFFICIAL[0],'publicScore':''}],[])
            r=sync(root,OFFICIAL,[])
            self.assertEqual(len(r['submissions']),1)
            self.assertEqual(r['submissions'][0]['official_public_mrr25'],.385)
    def test_no_receipt_means_no_binding(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.evidence(root)
            r=sync(root,OFFICIAL,[])
            self.assertEqual(r['submissions'][0]['classes']['class2']['status'],'not_measured')
    def test_duplicate_reference_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):sync(Path(d),OFFICIAL*2,[])

    def test_paginated_history(self):
        def fetch(token):
            page=int(token or '1')
            rows=[SimpleNamespace(ref=str(page*100+i),public_score='.385') for i in range(20)]
            return rows,str(page+1) if page<3 else None
        self.assertEqual(len(live_official_rows(fetch)),60)
    def test_repeated_page_refused(self):
        def fetch(token):
            return [SimpleNamespace(ref='123',public_score='.385')],'same'
        with self.assertRaises(ValueError):live_official_rows(fetch)

if __name__=='__main__':unittest.main()
