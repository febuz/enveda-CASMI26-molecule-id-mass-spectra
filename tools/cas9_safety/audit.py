"""Static source inventory and active-tree CAS9 quarantine check; no model run."""
import hashlib
import json
from pathlib import Path
import subprocess


def audit(root):
    root = Path(root)
    paths = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).decode().split('\0')
    rows, violations = [], []
    for name in paths:
        path = root/name
        if path.suffix not in {'.py', '.ipynb', '.sh'} or not path.is_file():
            continue
        text = path.read_text(errors='replace')
        if path.suffix == '.ipynb':
            notebook = json.loads(text)
            text = '\n'.join(''.join(c.get('source', [])) for c in notebook['cells'] if c['cell_type'] == 'code')
        if 'cas9' not in (name + text).lower():
            continue
        archived = name.startswith('archive/')
        safety = name.startswith(('tools/cas9_safety/', 'tests/cas9_safety/'))
        status = 'archived_not_authorized_for_execution' if archived else 'guard_or_regression' if safety else 'BLOCKED_REQUIRES_GUARDED_INTEGRATION'
        row = dict(path=name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), status=status,
                   explicit_mha_off='set_fastpath_enabled(False)' in text,
                   cuda_autocast="autocast('cuda'" in text or 'autocast("cuda"' in text,
                   encoder_reference='encode_spec' in text or 'CAS9Spec' in text,
                   cpu_reference="'cpu'" in text or '"cpu"' in text,
                   lines=[i for i, line in enumerate(text.splitlines(), 1) if 'cas9' in line.lower() or 'set_fastpath_enabled' in line])
        rows.append(row)
        if not archived and not safety:
            violations.append(name)
    return dict(schema_version=1, scope='git-tracked Python, notebook CODE cells and shell; static audit, no remote deployment attestation',
                paths=rows, active_unguarded_paths=violations, passed=not violations)


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[2]
    report = audit(root)
    destination = root/'docs/issue10/source_inventory.json'
    destination.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'passed': report['passed'], 'paths': len(report['paths']), 'active_unguarded_paths': report['active_unguarded_paths']}))
    raise SystemExit(0 if report['passed'] else 1)
