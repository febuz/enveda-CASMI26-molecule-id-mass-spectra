import unittest
from voting import rank_councils

M={'fp_mlp':('inverse','fpnet7'),'fp_tf':('inverse','fpnet7'),'cas9':('inverse','cas9'),
   'ice_live':('forward','iceberg'),'ice_atlas':('forward','iceberg'),'glacier':('forward','glacier'),
   'library':('library','empirical'),'dreams':('library','dreams')}
class VotingContracts(unittest.TestCase):
 def test_no_candidate_cut_at60(self):
  a=['a'+str(i) for i in range(100)];b=['b'+str(i) for i in range(100)]
  r=rank_councils({'fp_mlp':a,'cas9':b},M)
  self.assertEqual(r['pool_size'],200);self.assertEqual(len(r['ranking']),200);self.assertEqual(len(r['top25']),25)
 def test_family_duplicate_never_doubles_weight(self):
  one=rank_councils({'ice_live':['a','b'],'glacier':['b','a']},M)
  two=rank_councils({'ice_live':['a','b'],'ice_atlas':['a','b'],'glacier':['b','a']},M)
  self.assertEqual(one['scores'],two['scores']);self.assertEqual(two['families']['forward'],2)
 def test_fpnet_family_has_one_vote(self):
  a=rank_councils({'fp_mlp':['a','b'],'cas9':['b','a']},M)
  b=rank_councils({'fp_mlp':['a','b'],'fp_tf':['a','b'],'cas9':['b','a']},M)
  self.assertEqual(a['scores'],b['scores'])
 def test_unanimous_order_preserved(self):
  r=rank_councils({'fp_mlp':['a','b','c'],'cas9':['a','b','c'],'ice_live':['a','b','c'],'library':['a','b','c']},M)
  self.assertEqual(r['ranking'],['a','b','c'])
 def test_unknown_model_rejected(self):
  with self.assertRaises(ValueError):rank_councils({'x':['a']},M)
 def test_duplicate_identity_rejected(self):
  with self.assertRaises(ValueError):rank_councils({'fp_mlp':['a','a']},M)
 def test_missing_council_fallback(self):
  r=rank_councils({},M,baseline=['b','a']);self.assertTrue(r['fallback']);self.assertEqual(r['ranking'],['b','a'])
 def test_missing_support_not_fake_vote(self):
  r=rank_councils({'fp_mlp':['a']},M,baseline=['b','a']);self.assertNotIn('b',r['council_ranks']['inverse'])
 def test_minority_candidate_retained(self):
  r=rank_councils({'fp_mlp':['a','b'],'cas9':['rare']},M)
  self.assertIn('rare',r['ranking'])
 def test_negative_weights_rejected(self):
  with self.assertRaises(ValueError):rank_councils({},M,weights={'inverse':-1})
if __name__=='__main__':unittest.main()
