"""Remote CPU integrity checks before allowing the full exploratory screen."""
import hashlib
import json
from pathlib import Path
import time
import numpy as np
import rdkit
from canonical_crosswalk import canonical_batch
from quality_screen import ranking_metrics, summarize, POLICIES

assert not str(Path.cwd()).startswith('/Users/')
assert rdkit.__version__ == '2026.03.3'
start = time.monotonic()
checks = []
# Distinct measured structural aliases must remain in the source field while
# their official metric identity collapses; keto/enol too.
smiles = ['C[C@H](O)C(=O)O','C[C@@H](O)C(=O)O','CC(=O)C','CC(O)=C','!invalid!']
rows = canonical_batch(smiles)
assert [r[0] for r in rows] == smiles
assert rows[0][1] == rows[1][1] and rows[2][1] == rows[3][1]
assert rows[4][1] is None and rows[4][3]
checks.extend(['stereo_alias_same_metric_rich_preserved','tautomer_alias_same_metric','invalid_structure_explicit'])
assert ranking_metrics(['wrong','truth'],'truth',[1,0],[0,1])['rank'] == 2
assert ranking_metrics(['wrong','truth'],'truth',[np.nan,np.nan],[0,1])['rank'] == 1
assert ranking_metrics(['other'],'truth',[1],[1])['rr25'] == 0
assert ranking_metrics(['b','a'],'a',[1,1],[0,0])['rank'] == 1
checks.extend(['rank_target','absent_channel_baseline_fallback','missing_truth_zero','deterministic_ties'])
try:
    ranking_metrics(['a','a'],'a',[1,1],[0,0])
    raise RuntimeError('accepted metric duplicates')
except AssertionError:
    checks.append('metric_duplicates_rejected')
try:
    ranking_metrics(['a','b'],'a',[1,np.nan],[0,0])
    raise RuntimeError('accepted partial missing candidate scores')
except AssertionError:
    checks.append('partial_missing_scores_rejected')
records = []
# Unequal mid multiplicity: both mids of A must travel in one bootstrap
# cluster, with both classes; its +0.5 and B's -0.5 give weighted +1/6.
for identity, mids in [('A',['A1','A2']),('B',['B1'])]:
    for mid in mids:
        for cls in ('class2','class3'):
            for policy in POLICIES:
                gain = identity == 'A'
                value = (.5 if gain else 1.) if policy == 'unfiltered' else (1. if gain else .5)
                records.append({'mid':mid,'truth_metric_key':identity,'cls':cls,'policy':policy,
                                'rr25':value,'top1':value == 1.,'top5':True,'top25':True,
                                'in_pool':True,'missing_channel':False})
report = summarize(records)
assert report['primary']['identity_clusters'] == 2
assert np.isclose(report['primary']['M1_minus_B0_macro_delta'], 1/6)
assert report['primary']['ci95'] == [-.5,.5]
assert not report['primary']['screen_gate_pass'] and not report['primary']['promotion_allowed']
checks.append('cluster_bootstrap_preserves_identity_multiplicity_and_classes')
sha = lambda p: hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
result = {'status':'PASS','checks':checks,'seconds':time.monotonic()-start,'gpu_used':False,
          'quality_measured':False,'rdkit':rdkit.__version__,
          'source_sha256':{p:sha(Path(__file__).with_name(p)) for p in
                           ['quality_contract.py','quality_screen.py','canonical_crosswalk.py','context_guard.py']}}
Path('quality_contract_report.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result),flush=True)
