"""Pin the fold-safe v5 TF bundle in Codex's checkpoint_guard schema v1 (hashes and JSON checks only; no torch, no inference, no labels).

Input: the downloaded output of develuse/casmi26-fpnet-foldsafe-v5-tf (fpnet_config.json, fpnet_excluded_identities.json,
fpnet_report.json, fpnet_tf.pt) in reports/fpnet_foldsafe_v5_tf_20261124/fpnet/. Output: foldsafe_v5_tf_manifest.json next to
this script. Also applies the usability rule fixed in the AUDIT before the result (24-11 16:07 UTC): exclusion 3,110, all 12
epochs, TF VAL isomer MRR@25 >= 0.50. Attribution: Claude (Opus 5.5)."""
from pathlib import Path
import argparse, hashlib, json, sys

BASE = Path(__file__).resolve().parent; ROOT = BASE.parents[1]
ap = argparse.ArgumentParser()
ap.add_argument('--src', type=Path, default=ROOT/'reports/fpnet_foldsafe_v5_tf_20261124/fpnet')
ap.add_argument('--version', type=int, required=True, help='Kaggle kernel version that produced the files')
a = ap.parse_args()
required = ROOT/'reports/fresh_np_manifest/fresh_np_exclude_keys.json'
mlp = json.loads((ROOT/'experiments/checkpoint_guard_20261124/foldsafe_v5_manifest.json').read_text())


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


names = ['fpnet_config.json', 'fpnet_excluded_identities.json', 'fpnet_report.json', 'fpnet_tf.pt']
files = {n: sha(a.src/n) for n in names}
pts = sorted(p.name for p in a.src.glob('fpnet_*.pt'))
assert pts == ['fpnet_tf.pt'], f'unexpected checkpoints {pts}'   # no MLP/CNN or old TF in this bundle

rep = json.loads((a.src/'fpnet_report.json').read_text())
excl = json.loads((a.src/'fpnet_excluded_identities.json').read_text())
req = json.loads(required.read_text())
assert rep['production'] is False and set(rep['results']) == {'tf'}, (rep['production'], list(rep['results']))
assert sha(required) == mlp['required_keys_sha256'] and len(set(req)) == 1200
missing = set(req) - set(excl)

tf = rep['results']['tf']; hist = tf.get('history') or []; val = tf['best_val']['isomer_mrr25']
rule = {'exclusion_3110': len(set(excl)) == 3110 and not missing,
        'epochs_12': len(hist) == 12 and hist[-1]['epoch'] == 11,
        'val_isomer_mrr25_ge_0.50': val >= 0.50}
same = {n: files[n] == mlp['files'][n] for n in ('fpnet_config.json', 'fpnet_excluded_identities.json')}
manifest = {'schema_version': 1, 'bundle_id': 'fpnet-foldsafe-v5-tf-only-v1',
            'source': {'kernel': 'develuse/casmi26-fpnet-foldsafe-v5-tf', 'version': a.version},
            'models': ['fpnet_tf.pt'], 'files': files, 'required_keys_sha256': mlp['required_keys_sha256'],
            'required_identity_count': 1200,
            'scope': 'Checkpoint identity and declared exclusion coverage; no whole-pipeline independence guarantee'}
(BASE/'foldsafe_v5_tf_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
print(json.dumps({'manifest': manifest, 'usability_rule': rule, 'usable': all(rule.values()),
                  'val': tf['best_val'], 'parameters': tf.get('parameters'), 'seconds': rep.get('seconds'),
                  'byte_identical_to_v5_mlp_bundle': same}, indent=1))
sys.exit(0 if all(rule.values()) else 3)
