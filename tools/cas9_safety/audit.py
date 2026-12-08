"""Static source inventory and active-tree CAS9 quarantine check; no model run."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


REVIEW_FILE = 'docs/issue10/reviewed_source_uses.json'
REVIEW_ROLES = {
    'reference_or_unaffected_components',
    'cuda_research',
    'checkpoint_bookkeeping',
    'diagnostic_only',
    'experimental_score_intake_blocked',
}


def load_source_reviews(path):
    """Read exact source dispositions. These never certify a CPU checkpoint."""
    if not path.exists():
        return {}
    manifest = json.loads(path.read_text(encoding='utf-8'))
    if manifest.get('schema_version') != 1 or not isinstance(manifest.get('sources'), list):
        raise ValueError(f'Unsupported source review schema in {path}')
    reviews = {}
    for entry in manifest['sources']:
        name = entry['path']
        if (name in reviews or entry['role'] not in REVIEW_ROLES
                or not re.fullmatch(r'[0-9a-f]{64}', entry['sha256'])
                or not entry['evidence'].strip()):
            raise ValueError(f'Invalid or duplicate source review for {name}')
        reviews[name] = entry
    return reviews


def audit(root):
    root = Path(root)
    paths = sorted(set(subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).decode().split('\0')))
    reviews = load_source_reviews(root / REVIEW_FILE)
    rows, violations = [], []
    seen_reviews = set()
    for name in paths:
        path = root/name
        if path.suffix not in {'.py', '.ipynb', '.sh'} or not path.is_file():
            continue
        source = path.read_bytes()
        text = source.decode('utf-8', errors='replace')
        if path.suffix == '.ipynb':
            notebook = json.loads(text)
            text = '\n'.join(''.join(c.get('source', [])) for c in notebook['cells'] if c['cell_type'] == 'code')
        review = reviews.get(name)
        if review is None and 'cas9' not in (name + text).lower():
            continue
        digest = hashlib.sha256(source).hexdigest()
        if review is not None:
            seen_reviews.add(name)
            if digest == review['sha256']:
                status = 'reviewed_' + review['role']
            else:
                status = 'BLOCKED_SOURCE_CHANGED_SINCE_REVIEW'
        elif name.startswith('archive/'):
            status = 'archived_not_authorized_for_execution'
        elif name.startswith(('tools/cas9_safety/', 'tests/cas9_safety/')):
            status = 'guard_or_regression'
        else:
            status = 'BLOCKED_REQUIRES_GUARDED_INTEGRATION'
        row = dict(path=name, sha256=digest, status=status,
                   explicit_mha_off='set_fastpath_enabled(False)' in text,
                   cuda_autocast="autocast('cuda'" in text or 'autocast("cuda"' in text,
                   encoder_reference='encode_spec' in text or 'CAS9Spec' in text,
                   cpu_reference="'cpu'" in text or '"cpu"' in text,
                   lines=[i for i, line in enumerate(text.splitlines(), 1) if 'cas9' in line.lower() or 'set_fastpath_enabled' in line])
        if review is not None:
            row['review'] = {key: review[key] for key in ('sha256', 'role', 'evidence')}
        rows.append(row)
        if status.startswith('BLOCKED_'):
            violations.append(name)
    missing_reviews = sorted(reviews.keys() - seen_reviews)
    return dict(schema_version=2, scope='Git-tracked Python, notebook code cells and shell; source dispositions only',
                paths=rows, active_unguarded_paths=violations, missing_review_paths=missing_reviews,
                passed=not violations and not missing_reviews)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Write a dated inventory separately from historical evidence')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    report = audit(root)
    if args.output is not None:
        args.output.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'passed': report['passed'], 'paths': len(report['paths']),
                      'active_unguarded_paths': report['active_unguarded_paths'],
                      'missing_review_paths': report['missing_review_paths']}))
    raise SystemExit(0 if report['passed'] else 1)
