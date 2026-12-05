import unittest
from jev_adapter import jev_research_request,decode_jev_replay


class JevReplayContracts(unittest.TestCase):
    def test_typed_replay_keeps_multilabels_and_provider_identity(self):
        req=jev_research_request({'peak_count':8},'jev-1.14.0')
        answers={'taxonomy':{'type':'choice','probabilities':{'plant':1.,'fungi':0.,'bacteria':0.,'synthetic':0.,'other_np':0.},'confidence':1.},'sufficient_evidence':{'noul':.7}}
        for label in ['lipid','sugar','alkaloid','peptide','other']:answers['chemical_'+label]={'noul':.9 if label in ['lipid','sugar'] else .1}
        r=decode_jev_replay({'model':'jev-1.14.0','answers':answers},req)
        self.assertEqual(r['observations']['chemistry']['lipid'],.9);self.assertEqual(r['observations']['chemistry']['sugar'],.9)
        self.assertFalse(r['competition_runtime_allowed']);self.assertEqual(len(r['model_hashes']['taxonomy']),64)

    def test_hidden_identity_not_exported(self):
        with self.assertRaises(AssertionError):jev_research_request({'hidden_answer':'molecule'},'jev-1.14.0')

    def test_revision_change_rejected(self):
        req=jev_research_request({},'jev-1.14.0')
        with self.assertRaises(AssertionError):decode_jev_replay({'model':'jev-new'},req)


if __name__=='__main__':unittest.main()
