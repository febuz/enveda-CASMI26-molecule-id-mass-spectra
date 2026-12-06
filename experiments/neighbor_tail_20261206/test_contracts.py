"""Remote CPU contracts for spectral matching and bounded label-blind reranking."""
import hashlib
import json
from pathlib import Path
import unittest
import numpy as np
from rdkit import DataStructs,rdBase
from network import prepare_spectrum,modified_cosine,build_neighbor_graph,rerank_neighbor_tail


class NeighborContracts(unittest.TestCase):
    def test_self_and_shift_matching(self):
        a=prepare_spectrum([10,20,30,40,50,60],[1]*6,100,'pos|H')
        b=prepare_spectrum([15,25,35,45,55,65],[1]*6,105,'pos|H')
        self.assertAlmostEqual(modified_cosine(a,a)[0],1.)
        self.assertEqual(modified_cosine(a,b)[1],6)
        self.assertAlmostEqual(modified_cosine(a,b)[0],1.)
        self.assertEqual(len(build_neighbor_graph([a,b])[0]),1)

    def test_channel_and_precursor_rejection(self):
        a=prepare_spectrum([10,20,30,40,50,60],[1]*6,100,'pos|H')
        b=prepare_spectrum([10,20,30,40,50,60],[1]*6,100,'neg|-H')
        self.assertEqual(modified_cosine(a,b),(0.,0))
        p=prepare_spectrum([98,99,100,101],[1]*4,100,'pos|H')
        self.assertEqual(p.mz.tolist(),[98.])

    def test_duplicates_cannot_inflate_matches(self):
        a=prepare_spectrum([10]*20,[1]*20,100,'p')
        self.assertEqual(len(a.mz),1)
        self.assertEqual(modified_cosine(a,a)[1],1)
        self.assertEqual(build_neighbor_graph([a,a]),[[],[]])

    def test_invalid_peaks_and_peak_cap(self):
        a=prepare_spectrum([np.nan,10,20,30],[1,1,np.nan,-1],100,'p')
        self.assertEqual(a.mz.tolist(),[10.])
        b=prepare_spectrum(np.arange(1,201),np.arange(1,201),300,'p')
        self.assertEqual(len(b.mz),128)
        self.assertTrue(np.all(np.diff(b.mz)>0))
        self.assertAlmostEqual(float(np.linalg.norm(b.intensity)),1.)
        with self.assertRaises(ValueError):prepare_spectrum([1],[1,2],100,'p')
        with self.assertRaises(ValueError):prepare_spectrum([1],[1],np.nan,'p')

    def test_empty_and_no_edges(self):
        self.assertEqual(build_neighbor_graph([]),[])
        orders,audit=rerank_neighbor_tail([[]],[np.array([])],{},[[]])
        self.assertEqual(orders[0].tolist(),[])
        self.assertEqual(audit[0]['reason'],'no_usable_neighbor')

    def test_top_two_pool_and_below25_frozen(self):
        keys=[[f'k{i:02}' for i in range(30)],[f'a{i}' for i in range(5)]]
        scores=[np.r_[4.,3.,1.,.99,np.linspace(.9,.1,26)],np.arange(5.,0.,-1.)]
        fps={}
        for i,k in enumerate(keys[0]+keys[1]):
            v=DataStructs.ExplicitBitVect(2048);v.SetBit(i);fps[k]=v
        fps['a0']=fps['k03']
        orders,audit=rerank_neighbor_tail(keys,scores,fps,[[(1,1.,6)],[]])
        self.assertEqual(orders[0][:2].tolist(),[0,1])
        self.assertEqual(orders[0][2],3)
        self.assertEqual(orders[0][25:].tolist(),list(range(25,30)))
        self.assertEqual(set(orders[0]),set(range(30)))
        self.assertEqual(audit[0]['used_neighbors'],1)
        self.assertEqual(keys[0][2],'k02')
        self.assertEqual(scores[0][3],.99)
        del fps['k03']
        fallback,a=rerank_neighbor_tail(keys,scores,fps,[[(1,1.,6)],[]])
        self.assertEqual(fallback[0].tolist(),list(range(30)))
        self.assertEqual(a[0]['reason'],'missing_target_chemistry')

    def test_invalid_evidence_fails(self):
        with self.assertRaises(ValueError):rerank_neighbor_tail([['x','x']],[[2,1]],{},[[]])
        with self.assertRaises(ValueError):rerank_neighbor_tail([['x']],[[np.nan]],{},[[]])
        with self.assertRaises(ValueError):rerank_neighbor_tail([['x']],[[1]],{},[[(0,1.,6)]])
        with self.assertRaises(ValueError):rerank_neighbor_tail([['x']],[[1]],{},[[(1,1.,6)]])


if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(NeighborContracts)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    report={'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'passed':result.wasSuccessful(),
        'rdkit_version':rdBase.rdkitVersion,'platform':'node2 CPU','source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__),Path(__file__).with_name('network.py'))},'quality_or_official_score_proven':False}
    print(json.dumps(report,indent=2));Path('contract_report.json').write_text(json.dumps(report,indent=2)+'\n')
    raise SystemExit(0 if result.wasSuccessful() else 1)
