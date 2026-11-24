"""Record observed source metadata plus known local checkpoint SHA; no inference."""
import json,hashlib
from pathlib import Path
BASE=Path(__file__).resolve().parent;ROOT=BASE.parents[1]
p=ROOT/'reports/evening_release_20261123/checkpoint_audit/casmi26-fpnet-foldsafe-v5/fpnet'
weight=ROOT/'reports/fpnet_foldsafe_v5_20261123/fpnet/fpnet_mlp.pt'
required=ROOT/'reports/fresh_np_manifest/fresh_np_exclude_keys.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files={n:sha(p/n) for n in ['fpnet_config.json','fpnet_excluded_identities.json','fpnet_report.json']}
files['fpnet_mlp.pt']=sha(weight)
assert files['fpnet_mlp.pt']=='1ee92a00636ec86605adfe139d89c3ba71fb18fea879a8b2282ee01a2dc226e9'
assert files['fpnet_excluded_identities.json']=='0c1b5b28ef380249c94b9616e3dcecd5a4008a81ce1ac181eb6a93d14e6182f5'
manifest={'schema_version':1,'bundle_id':'fpnet-foldsafe-v5-mlp-only-v1','source':{'kernel':'develuse/casmi26-fpnet-foldsafe-v5','version':1},'models':['fpnet_mlp.pt'],'files':files,'required_keys_sha256':sha(required),'required_identity_count':1200,'scope':'Checkpoint identity and declared exclusion coverage; no whole-pipeline independence guarantee'}
(BASE/'foldsafe_v5_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest,indent=2))
