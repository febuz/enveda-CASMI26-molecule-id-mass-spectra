"""Run these functional contracts remotely on Kaggle CPU."""
import unittest,math
from decision_layer import *

MODEL='a'*64


def taxonomy_rows(n=1200):
    p={'plant':.975,'fungi':.01,'bacteria':.005,'synthetic':.005,'other_np':.005}
    return [{'identity':f'I{i:04d}','axis':'taxonomy','probabilities':p,'labels':['plant']} for i in range(n)]


class DecisionContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy=fit_policy(taxonomy_rows(),{'taxonomy':MODEL},'fixture')
        cls.obs={'taxonomy':taxonomy_rows(1)[0]['probabilities']}

    def test_sufficient_evidence_prioritizes(self):
        d=decide(self.policy,self.obs,{'taxonomy':MODEL},'fixture')
        self.assertEqual(d.mode,'priority');self.assertEqual(d.selected_tags,('taxonomy:plant',))

    def test_insufficient_support_abstains(self):
        p=fit_policy(taxonomy_rows(20),{'taxonomy':MODEL},'fixture')
        self.assertEqual(decide(p,self.obs,{'taxonomy':MODEL},'fixture').mode,'broad')

    def test_unknown_model_domain_and_ood_abstain(self):
        for model,domain,ood in [('b'*64,'fixture',False),(MODEL,'unknown',False),(MODEL,'fixture',True)]:
            self.assertEqual(decide(self.policy,self.obs,{'taxonomy':model},domain,ood).mode,'broad')

    def test_invalid_probabilities_abstain(self):
        for value in [math.nan,math.inf,-.1,1.1,True]:
            p=dict(self.obs['taxonomy']);p['plant']=value
            self.assertEqual(decide(self.policy,{'taxonomy':p},{'taxonomy':MODEL},'fixture').mode,'broad')

    def test_schema_or_normalization_mismatch_abstain(self):
        self.assertEqual(decide(self.policy,{'taxonomy':{'plant':1.}},{'taxonomy':MODEL},'fixture').mode,'broad')
        p=dict(self.obs['taxonomy']);p['plant']=.9
        self.assertEqual(decide(self.policy,{'taxonomy':p},{'taxonomy':MODEL},'fixture').mode,'broad')

    def test_unknown_candidates_retained_and_scores_identical(self):
        c=[{'key':'B','tags':['taxonomy:fungi'],'score':1.},{'key':'A','tags':['taxonomy:plant','chemistry:lipid'],'score':2.},{'key':'C','tags':[],'score':-.5}]
        d=decide(self.policy,self.obs,{'taxonomy':MODEL},'fixture');seen=[]
        def scorer(pool,indices):
            seen.extend(indices);self.assertEqual(len(pool),3)
            # Querywide normalization must see the complete original pool.
            mean=sum(x['score'] for x in pool)/len(pool)
            return [pool[i]['score']-mean for i in indices]
        scores,plan=score_in_order(c,d,scorer)
        self.assertEqual(plan['batches'],[[1],[0,2]]);self.assertEqual(seen,[1,0,2])
        full=[x['score']-sum(v['score'] for v in c)/3 for x in c]
        self.assertEqual(scores,full);self.assertEqual(plan['retained_candidates'],3)

    def test_multilabel_chemistry_is_independent(self):
        rows=[{'identity':f'M{i}','axis':'chemistry','probabilities':{'lipid':.99,'sugar':.99,'alkaloid':.01,'peptide':.01,'other':.01},'labels':['lipid','sugar']} for i in range(1200)]
        p=fit_policy(rows,{'chemistry':MODEL},'fixture')
        d=decide(p,{'chemistry':rows[0]['probabilities']},{'chemistry':MODEL},'fixture')
        self.assertEqual(set(d.selected_tags),{'chemistry:lipid','chemistry:sugar'})

    def test_duplicate_identity_rejected(self):
        with self.assertRaises(AssertionError):fit_policy(taxonomy_rows(2)+taxonomy_rows(1),{'taxonomy':MODEL},'fixture')

    def test_duplicate_candidate_rejected(self):
        with self.assertRaises(AssertionError):candidate_plan([{'key':'A'},{'key':'A'}],Decision('broad',(),(),{}))

    def test_bonferroni_and_exact_zero_error_bound(self):
        self.assertAlmostEqual(exact_error_upper(0,100,.05),1-.05**.01)
        self.assertEqual(exact_error_upper(1,1,.05),1.)
        self.assertGreater(self.policy['fixed_hypotheses'],len(THRESHOLDS))
        self.assertEqual(self.policy['hard_filter_enabled'],False)

    def test_empty_or_nonmatching_pool(self):
        d=decide(self.policy,self.obs,{'taxonomy':MODEL},'fixture')
        self.assertEqual(candidate_plan([],d)['retained_candidates'],0)
        self.assertEqual(candidate_plan([{'key':'A'}],d)['mode'],'broad')

    def test_bad_score_batch_fails(self):
        with self.assertRaises(AssertionError):score_in_order([{'key':'A'}],Decision('broad',(),(),{}),lambda p,i:[float('nan')])


if __name__=='__main__':unittest.main()
