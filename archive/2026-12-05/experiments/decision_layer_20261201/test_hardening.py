import copy,unittest
from decision_layer import fit_policy,decide,Decision,exact_error_upper
from cascade import certify_exit,run_cascade
from test_decision import taxonomy_rows


class EvidenceBindingContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy=fit_policy(taxonomy_rows(),{'taxonomy':'a'*64},'fixture')
        cls.decision=decide(cls.policy,{'taxonomy':taxonomy_rows(1)[0]['probabilities']},{'taxonomy':'a'*64},'fixture')
        rows=[{'identity':f'E{i}','confidence':.999,'class_dispatch_accepted':True,'cheap_top1_correct':True,'cheap_rr25':1.,'full_rr25':1.}for i in range(1200)]
        cls.cert=certify_exit(rows,'b'*64,cls.policy['calibration_identities'],'fixture',routing_policy_hash=cls.policy['policy_sha256'])
        cls.pool=[{'key':f'K{i}'}for i in range(30)]

    def test_modified_policy_falls_back(self):
        policy=copy.deepcopy(self.policy);policy['rules']['taxonomy:plant']['upper_error']=0
        self.assertEqual(decide(policy,{'taxonomy':taxonomy_rows(1)[0]['probabilities']},{'taxonomy':'a'*64},'fixture').reasons,('policy_hash_mismatch',))

    def test_corrupted_certificate_cannot_exit(self):
        cert=copy.deepcopy(self.cert);cert['rule']['threshold']=.1
        cheap=lambda q,c:{'model_hash':'b'*64,'confidence':.999,'ranked_keys':[r['key']for r in c[:25]]}
        r=run_cascade({'domain':'fixture'},self.pool,self.decision,cheap,lambda q,c,d:{},cert)
        self.assertEqual(r['route'],'heavy');self.assertEqual(r['reason'],'exit_certificate_changed')

    def test_changed_dispatch_policy_cannot_reuse_exit(self):
        changed=Decision('priority',('taxonomy:plant',),(),{'policy_sha256':'d'*64})
        r=run_cascade({'domain':'fixture'},self.pool,changed,lambda q,c:{},lambda q,c,d:{},self.cert)
        self.assertEqual(r['reason'],'routing_policy_changed')

    def test_cheap_exception_escalates(self):
        def broken(q,c):raise RuntimeError('private callback details must not enter routing log')
        r=run_cascade({'domain':'fixture'},self.pool,self.decision,broken,lambda q,c,d:{},self.cert)
        self.assertEqual(r['route'],'heavy');self.assertEqual(r['reason'],'cheap_path_failure:RuntimeError')

    def test_error_interval_is_conservative(self):
        bound=exact_error_upper(5,100,.05)
        self.assertGreater(bound,.05);self.assertLess(bound,1)

    def test_uncalibrated_policy_stays_broad(self):
        self.assertEqual(decide(None,{}, {},'fixture').mode,'broad')
