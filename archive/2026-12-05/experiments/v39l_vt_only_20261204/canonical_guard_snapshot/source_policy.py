"""Check declared input lineage before a new CASMI notebook can run.

The registry is documentary evidence, not an independent certification of files.
Actual loaded-file hashes are recorded separately by the inference pipeline.
"""
import hashlib
import json


def validate_sources(references, registry):
    visited = set()

    def visit(reference, ancestors):
        if reference in ancestors:
            raise ValueError('Cyclic provenance: ' + reference)
        if reference in visited:
            return
        entry = registry.get(reference)
        if not entry:
            raise ValueError('Unreviewed source: ' + reference)
        if entry.get('nist_status') != 'excluded_by_documented_lineage':
            raise ValueError('NIST lineage unresolved or prohibited: ' + reference)
        if not entry.get('evidence'):
            raise ValueError('Missing source evidence: ' + reference)
        for dependency in entry.get('dependencies', []):
            visit(dependency, ancestors | {reference})
        visited.add(reference)

    for reference in references:
        visit(reference, set())
    canonical = json.dumps(registry, sort_keys=True, separators=(',', ':')).encode()
    return {'source_policy': 'passed', 'registry_sha256': hashlib.sha256(canonical).hexdigest(),
            'checked_sources': sorted(visited),
            'scope': 'declared lineage only; asset bytes and unknown historical exposure require separate audits'}
