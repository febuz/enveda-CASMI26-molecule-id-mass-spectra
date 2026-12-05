"""Check declared input lineage before a new CASMI notebook can run.

The registry is documentary evidence, not an independent certification of files.
Actual loaded-file hashes are recorded separately by the inference pipeline.
"""
import hashlib
import json


HOST_PERMITTED = 'host_permitted_nist_trained_predictions'


def validate_sources(references, registry):
    visited = set()
    nist_trained = set()

    def visit(reference, ancestors):
        if reference in ancestors:
            raise ValueError('Cyclic provenance: ' + reference)
        if reference in visited:
            return
        entry = registry.get(reference)
        if not entry:
            raise ValueError('Unreviewed source: ' + reference)
        status = entry.get('nist_status')
        if status == HOST_PERMITTED:
            # Owner decision 05-12: host-permitted predictions from a NIST-trained model (ICEBERG / GLACIER PubChem atlas).
            # Never a NIST spectrum; the entry must name the owner exception and the retrieval code that reproduces the bytes.
            if not entry.get('owner_exception') or not entry.get('retrieval_code'):
                raise ValueError('NIST-trained predictions without owner exception or retrieval code: ' + reference)
            nist_trained.add(reference)
        elif status != 'excluded_by_documented_lineage':
            raise ValueError('NIST lineage unresolved or prohibited: ' + reference)
        if not entry.get('evidence'):
            raise ValueError('Missing source evidence: ' + reference)
        for dependency in entry.get('dependencies', []):
            visit(dependency, ancestors | {reference})
        visited.add(reference)

    for reference in references:
        visit(reference, set())
    canonical = json.dumps(registry, sort_keys=True, separators=(',', ':')).encode()
    report = {'source_policy': 'passed', 'registry_sha256': hashlib.sha256(canonical).hexdigest(),
              'checked_sources': sorted(visited),
              'scope': 'declared lineage only; asset bytes and unknown historical exposure require separate audits'}
    if nist_trained:   # only then, so reports of registries without such sources stay byte-identical to before
        report['host_permitted_nist_trained_predictions'] = sorted(nist_trained)
    return report
