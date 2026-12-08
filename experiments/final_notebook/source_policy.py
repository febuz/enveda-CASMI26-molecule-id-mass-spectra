"""Check declared input lineage before a new CASMI notebook can run.

The registry is documentary evidence, not an independent certification of files.
Actual loaded-file hashes are recorded separately by the inference pipeline.
"""
import hashlib
import json


HOST_PERMITTED = 'host_permitted_nist_trained_predictions'
UNSTATED_TRAINING = 'owner_exception_unstated_training_set'
SANPIER = 'owner_exception_sanpier'
# Owner decision 07-12: the public "sanpier stack" may be used in 1 of the 2 final submissions (Track B).
# Exactly the third-party inputs of kozykappa/casmi26-lb-0-527-6-scorer-fusion-analog-n12 v36, as inventoried in
# experiments/trackb_sanpier_20261207/kaggle/casmi26-tb-base-kozykappa-repro/source_registry.json. Any other input fails.
SANPIER_INVENTORY = frozenset({
    'ahmedberatozer/casmi26-glacier', 'ahmedberatozer/casmi26-iceberg', 'bgunshui/casmi26-scorer-v2-model',
    'dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets', 'dmitriigluzdov/casmi26-fold-safe-fpnet',
    'dmitriigluzdov/casmi26-natural-product-knowledge-table', 'dmitriigluzdov/casmi26-natural-product-panel-benchmark',
    'dmitriigluzdov/casmi26-pubchem-popularity-prior', 'ishankarnick/casmi-scorer-x1full', 'ishankarnick/casmi26-vt0',
    'ishankarnick/casmi26-vtlp', 'ishankarnick/casmi26-vtpid', 'jnliang/casmi26-scorer-v10-fwdfrag',
    'jnliang/casmi26-scorer-v11-isomercross', 'jnliang/casmi26-scorer-v7-crossphys', 'jnliang/casmi26-scorer-v7-xinst',
    'jnliang/casmi26-scorer-v9-fwdfrag', 'metric/rdkit-2026-3-3-wheel', 'popwenman/casmi26-scorer-train-v80',
    'samartalwar/casmi-2026-spectral-library-massbankharmonized', 'sanpier/casmi-spectrum-model-v1',
    'sanpier/catalogue-experiment-saner', 'taeyangg4/casmi26-extlib-gnps-full', 'taeyangg4/casmi26-fr3to25-clean',
})


def validate_sources(references, registry):
    visited = set()
    nist_trained = set()
    unstated = set()
    sanpier = set()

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
        elif status == UNSTATED_TRAINING:
            # Owner decision 06-12 ("you got an exception, but only for 1/2 final slots"): the UltraMS-Search checkpoint, whose
            # authors do not state its training set. Same requirements as above; the report lists such sources so the final
            # selection can enforce "at most 1 of the 2 final submissions".
            if not entry.get('owner_exception') or not entry.get('retrieval_code'):
                raise ValueError('Unstated-training-set source without owner exception or retrieval code: ' + reference)
            unstated.add(reference)
        elif status == SANPIER:
            # Owner decision 07-12 (Track B only). Valid only for the frozen inventory above, only in an entry that marks
            # track 'B', and only with the owner exception, the stated licence and a Kaggle version verified at build time.
            if reference not in SANPIER_INVENTORY:
                raise ValueError('Sanpier exception outside the Track B inventory: ' + reference)
            if entry.get('track') != 'B':
                raise ValueError('Sanpier exception in an entry without track B: ' + reference)
            if not entry.get('owner_exception') or not entry.get('licence') or type(entry.get('kaggle_version')) is not int:
                raise ValueError('Sanpier exception without owner exception, stated licence or verified version: ' + reference)
            sanpier.add(reference)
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
    if unstated:   # likewise only when present
        report['owner_exception_unstated_training_set'] = sorted(unstated)
    if sanpier:   # likewise only when present; the final selection reads this to allow at most 1 of 2 finals (Track B)
        report['owner_exception_sanpier'] = sorted(sanpier)
        report['track'] = 'B'
    return report
