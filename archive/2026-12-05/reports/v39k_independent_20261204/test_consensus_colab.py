from pathlib import Path
import numpy as np,json
BLOCK="_fz = (_F_fs @ FSFP_Z[mid]).astype(np.float64)\n_fz_s = np.where(_ok_fs, _fz, -1000000000.0)\n_ord_fs = np.argsort(-_fz_s, kind='stable')\n_rk_fs = np.empty(len(_top_fs), dtype=np.float64)\n_rk_fs[_ord_fs] = np.arange(len(_top_fs), dtype=np.float64)\n_rrf = np.zeros(len(_top_fs), dtype=np.float64)\nfor _ti in range(len(_top_fs)):\n    _w_use = 0.25 if _ti == 0 else 0.65\n    _rrf[_ti] = 1.0 / (30.0 + float(_ti)) + (_w_use / (30.0 + float(_rk_fs[_ti])) if _ok_fs[_ti] else 0.0)\n_base_min = float(_sc_fs[_top_fs].min())\n_base_max = float(_sc_fs[_top_fs].max())\n_span = max(_base_max - _base_min, 1.0)\n_rmin, _rmax = (float(_rrf.min()), float(_rrf.max()))\nif _rmax > _rmin + 1e-12:\n    for _ti, _ri in enumerate(_top_fs):\n        _sc_fs[int(_ri)] = _base_min + _span * (_rrf[_ti] - _rmin) / (_rmax - _rmin)\n    score = _sc_fs\n    fsfp_stats['mols_scored'] += 1"
results=[]
for n in [3,25,80]:
 env={'np':np,'_F_fs':np.eye(n),'FSFP_Z':{'q':np.arange(n,0,-1,dtype=float)},'mid':'q','_ok_fs':np.ones(n,dtype=bool),'_top_fs':np.arange(n),'_sc_fs':np.arange(n,0,-1,dtype=float),'fsfp_stats':{'mols_scored':0}}
 exec(compile(BLOCK,'<exact uploaded RRF block>','exec'),env)
 order=np.argsort(-env['score'],kind='stable').tolist();results.append({'n':n,'both_input_orders':list(range(n)),'output_order':order,'consensus_preserved':order==list(range(n)),'original_leader_new_rank':order.index(0)+1})
result={'target_notebook_sha256':'8494764bc9e28554a08aa1afb03c8f0bf8e7c9ac6568140848d968a14281259c','driver_sha256':'efe6f133d4dc9470294ca437e0afff645f01f1d9d1a3c5d193216c086a0d1903','scope':'Remote synthetic consensus invariant test of exact uploaded fusion block; no model/data/labels, no quality forecast','cases':results,'consensus_invariant_passed':all(r['consensus_preserved'] for r in results)}
Path('/content/v39k_consensus_contract.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
