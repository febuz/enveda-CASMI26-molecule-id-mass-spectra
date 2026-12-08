"""Independent exact-source regression checks; run on node2 CPU only."""
import copy
import hashlib
import json
from pathlib import Path

root = Path(__file__).parent
old, new = {}, {}
exec(compile((root/'trackb_base_source_policy.py').read_text(), 'base_policy', 'exec'), old)
exec(compile((root/'trackb_head_source_policy.py').read_text(), 'head_policy', 'exec'), new)
results = []
for path in sorted((root/'source_fixtures').rglob('source_registry.json')):
    registry = json.loads(path.read_text())
    meta = path.with_name('kernel-metadata.json')
    if not meta.exists():
        continue
    metadata = json.loads(meta.read_text())
    references = metadata.get('dataset_sources', []) + metadata.get('kernel_sources', []) + ['competition:'+c for c in metadata.get('competition_sources', [])]
    outcomes = []
    for module in (old, new):
        try:
            outcomes.append({'report': module['validate_sources'](references, registry)})
        except ValueError as exc:
            outcomes.append({'error': str(exc)})
    if any(v.get('nist_status') == new['SANPIER'] for v in registry.values()):
        continue
    results.append({'fixture': str(path.relative_to(root)), 'equal': outcomes[0] == outcomes[1], 'base_accepted': 'report' in outcomes[0]})

source = sorted(new['SANPIER_INVENTORY'])[0]
entry = {'nist_status': new['SANPIER'], 'track':'B', 'owner_exception':'owner 07-12', 'licence':'documented', 'kaggle_version':1, 'evidence':'fixture'}
negative = {}
for field in ('track', 'owner_exception', 'licence', 'kaggle_version', 'evidence'):
    reg = {source: copy.deepcopy(entry)}
    del reg[source][field]
    try:
        new['validate_sources']([source], reg)
        negative['missing_'+field] = False
    except ValueError:
        negative['missing_'+field] = True
for tag, references, registry in (
    ('outside_inventory', ['other/unknown'], {'other/unknown':entry}),
    ('wrong_track', [source], {source:{**entry,'track':'A'}}),
    ('bool_version', [source], {source:{**entry,'kaggle_version':True}}),
    ('unreviewed_dependency', [source], {source:{**entry,'dependencies':['other/unknown']}}),
    ('cycle', [source], {source:{**entry,'dependencies':[source]}}),
):
    try:
        new['validate_sources'](references, registry)
        negative[tag] = False
    except ValueError:
        negative[tag] = True
positive = new['validate_sources']([source], {source:entry})
report = {'head_source_sha256':hashlib.sha256((root/'trackb_head_source_policy.py').read_bytes()).hexdigest(),
          'existing_registry_comparisons':results,'sanpier_negative_cases':negative,
          'sanpier_positive':positive['track']=='B', 'inventory_count':len(new['SANPIER_INVENTORY'])}
report['passed'] = bool(results) and all(r['equal'] for r in results) and all(negative.values()) and report['sanpier_positive']
(root/'reviewer_source_regression.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
raise SystemExit(0 if report['passed'] else 1)
