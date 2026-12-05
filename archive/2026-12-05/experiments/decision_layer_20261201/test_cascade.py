import unittest
from decision_layer import Decision
from cascade import certify_exit,run_cascade,choose_heavy_model


class CascadeContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=[{'identity':f'A{i}','confidence':.999,'class_dispatch_accepted':True,'cheap_top1_correct':True,'cheap_rr25':1.,'full_rr25':1.} for i in range(1200)]
        cls.certificate=certify_exit(cls.rows,'b'*64,['separate-selection'],'fixture',routing_policy_hash='c'*64)
        cls.candidates=[{'key':f'K{i}'} for i in range(30)]

    def test_certified_molecule_skips_gpu(self):
        calls=[]
        cheap=lambda q,c:{'model_hash':'b'*64,'confidence':.999,'ranked_keys':[x['key'] for x in c[:25]]}
        def heavy(q,c,d):calls.append(1);return {}
        r=run_cascade({'domain':'fixture'},self.candidates,Decision('priority',('chemistry:lipid',),(),{'policy_sha256':'c'*64}),cheap,heavy,self.certificate)
        self.assertEqual(r['route'],'cpu_exit');self.assertFalse(r['gpu_requested']);self.assertEqual(calls,[])

    def test_category_alone_never_skips_gpu(self):
        for certificate in [None,certify_exit(self.rows[:10],'b'*64,[],'fixture',routing_policy_hash='c'*64)]:
            r=run_cascade({'domain':'fixture'},self.candidates,Decision('priority',('taxonomy:plant',),(),{}),lambda q,c:{},lambda q,c,d:{'model':'heavy'},certificate)
            self.assertTrue(r['gpu_requested'])

    def test_invalid_cheap_list_escalates(self):
        r=run_cascade({'domain':'fixture'},self.candidates,Decision('priority',('chemistry:lipid',),(),{'policy_sha256':'c'*64}),lambda q,c:{'model_hash':'b'*64,'confidence':.999,'ranked_keys':['K0']*25},lambda q,c,d:{},self.certificate)
        self.assertTrue(r['gpu_requested'])

    def test_selection_audit_overlap_rejected(self):
        with self.assertRaises(AssertionError):certify_exit(self.rows,'b'*64,['A1'],'fixture',routing_policy_hash='c'*64)

    def test_failed_or_untrained_cas9_uses_current_ranker(self):
        self.assertEqual(choose_heavy_model({'cas9':{'trained':False,'production_ready':False},'current_ranker':{'production_ready':True}}),'current_ranker')
        with self.assertRaises(RuntimeError):choose_heavy_model({'cas9':{'trained':True,'production_ready':False}})


if __name__=='__main__':unittest.main()
