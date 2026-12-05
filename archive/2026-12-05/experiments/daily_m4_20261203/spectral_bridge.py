"""M4-S1 remote-only spectral pathway-transfer diagnostic; no competition inference."""
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import time
import zipfile
from datetime import datetime, timezone

import numpy as np
import polars as pl
from rdkit import Chem, RDLogger, rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize


def file_hash(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def metric_key(smiles):
    mol = Chem.MolFromSmiles(smiles or '')
    if mol is None or mol.GetNumAtoms() == 0:
        return None
    Chem.RemoveStereochemistry(mol)
    mol = rdMolStandardize.TautomerEnumerator().Canonicalize(mol)
    return Chem.MolToInchiKey(mol)[:14]


def pathway_recall(scores, truth):
    order = np.argsort(-scores, axis=1, kind='stable')[:, :10]
    return np.take_along_axis(truth, order, axis=1).sum(axis=1) / truth.sum(axis=1)


def m4_spectral_bridge():
    assert socket.gethostname() == 'node2', 'Remote node2 only'
    assert rdBase.rdkitVersion == '2026.03.3'
    assert importlib.util.find_spec('pandas') is None
    RDLogger.DisableLog('rdApp.*')
    started = time.monotonic()
    out = Path('/mnt/pmem1/casmi26/research_ext/metacyc_20261203/spectral_results')
    out.mkdir(parents=True, exist_ok=True)
    assert not (out / 'report.json').exists(), 'No unregistered reruns'
    train = Path('/home/knight2/casmi26/data/train.parquet')
    data = Path('/mnt/pmem1/casmi26/research_ext/metacyc_20261201/data')
    exclusions = [Path('/mnt/pmem1/casmi26/runs/r3/data/casmi26-fpnet-foldsafe-v5/fpnet/fpnet_excluded_identities.json'),
                  Path('/mnt/pmem1/casmi26/research_ext/metacyc_20261202/checkout/reports/fresh_np_manifest/fresh_np_exclude_keys.json')]
    expected = {train: '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98',
                data / 'normalized_metacyc_research_only.parquet': 'b5f54a3b4bde304fa86305a037683b48076170200c8e6be6cfe2e2bc8ef2d8f2',
                data / 'MetaCyc.zip': '3ebdb2cb018f5eac53b03a741cd3f75cb0f91b01233538abbb5574b26b0e1de8',
                exclusions[0]: '0c1b5b28ef380249c94b9616e3dcecd5a4008a81ce1ac181eb6a93d14e6182f5',
                exclusions[1]: 'd8b9f5239f2d5a35bc74a80394bd7c7db260b4cbb812c7c7e243d3e347f935d7'}
    for path, digest in expected.items():
        assert file_hash(path) == digest, str(path)
    with zipfile.ZipFile(data / 'MetaCyc.zip') as archive:
        raw = archive.read('MetaCyc/data/datasets/compound-to-pathway/metacyc.json')
    assert hashlib.sha256(raw).hexdigest() == 'b9cf6fd3d879f2152d23ce14e92274a045e56eda1cb27fa52789387af86b4d1f'
    links = json.loads(raw)
    excluded = set().union(*(set(json.loads(p.read_text())) for p in exclusions))
    table = pl.scan_parquet(train).with_row_index('source_row')
    # Read structures of excluded identities across ALL source libraries to close alias exclusions.
    excluded_structures = (table.filter(pl.col('inchikey14').is_in(sorted(excluded)))
                           .select('normalized_smiles').unique().collect(engine='streaming'))
    canonical_excluded = {metric_key(s) for s in excluded_structures['normalized_smiles']}
    canonical_excluded.discard(None)
    canonical_excluded |= excluded
    meta = pl.read_parquet(data / 'normalized_metacyc_research_only.parquet').filter(pl.col('status') == 'valid')
    # Preserve ambiguity instead of merging conflicting annotations from canonical aliases.
    single = meta.filter(pl.len().over('metric_key') == 1)
    annotation = {r['metric_key']: sorted(set(links[r['source_id']])) for r in single.to_dicts()}
    raw_keys = sorted(set(meta['connectivity_key']) | set(meta['metric_key']))
    # A bounded, explicit connectivity-prefilter cohort, not exhaustive tautomer coverage.
    eligible = table.filter((pl.col('ingest_lib') == 'enveda-180') &
                            (pl.col('ionization_mode') == 'positive') & (pl.col('adduct') == '[M+H]+') &
                            pl.col('inchikey14').is_in(raw_keys))
    structures = eligible.select('normalized_smiles').unique().collect(engine='streaming')
    mapping = {s: metric_key(s) for s in structures['normalized_smiles']}
    allowed = {s: k for s, k in mapping.items() if k in annotation and k not in canonical_excluded}
    candidates = (eligible.filter(pl.col('normalized_smiles').is_in(sorted(allowed)))
                  .select('source_row', 'normalized_smiles', 'inchikey', 'precursor_mz', 'num_peaks',
                          'ms2_mzs', 'ms2_normalized_intensities').collect(engine='streaming'))
    rows_by_key = {}
    for row in candidates.sort(['num_peaks', 'source_row'], descending=[True, False]).iter_rows(named=True):
        key = allowed[row['normalized_smiles']]
        mz, intensity = row['ms2_mzs'], row['ms2_normalized_intensities']
        if key in rows_by_key or not np.isfinite(row['precursor_mz']) or row['precursor_mz'] <= 0:
            continue
        if mz is None or intensity is None or len(mz) != len(intensity) or not len(mz):
            continue
        vector = np.zeros(4000, dtype=np.float32)
        for peak, weight in zip(mz, intensity):
            if not np.isfinite(peak) or not np.isfinite(weight) or weight <= 0:
                continue
            for offset, value in [(0, peak), (2000, row['precursor_mz'] - peak)]:
                if 0 <= value < 2000:
                    vector[offset + int(value)] += weight
        vector = np.sqrt(vector)
        norm = np.linalg.norm(vector)
        if norm > 0:
            rows_by_key[key] = (row, vector / norm)
    keys = sorted(rows_by_key, key=lambda k: hashlib.sha256(('M4-S1-sample:' + k).encode()).hexdigest())[:1000]
    keys.sort()  # All nearest-neighbour and pathway ties are lexical.
    assert not set(keys) & canonical_excluded
    report = {'utc': datetime.now(timezone.utc).isoformat(), 'code_sha256': file_hash(__file__),
              'inputs': {str(p): h for p, h in expected.items()}, 'rdkit': rdBase.rdkitVersion,
              'numpy': np.__version__, 'polars': pl.__version__, 'pandas_available': False,
              'connectivity_prefilter': True, 'eligible_spectra': candidates.height,
              'eligible_identities': len(rows_by_key), 'evaluated_identities': len(keys),
              'excluded_raw_keys': len(excluded), 'excluded_canonical_keys': len(canonical_excluded),
              'exclusion_structure_count': excluded_structures.height,
              'source_spectral_library': 'competition train.parquet:enveda-180:positive:[M+H]+',
              'nist_spectra_read_for_prediction': False, 'test_or_confirm_labels_read': False,
              'authors_code_executed': False, 'kaggle_tested': False, 'colab_tested': False,
              'redistribution_cleared': False, 'casmi_mrr_measured': False}
    if len(keys) < 100:
        report.update(status='INSUFFICIENT_COHORT', further_study_gate_passed=False)
    else:
        pathways = sorted({p for k in keys for p in annotation[k]})
        lookup = {p: j for j, p in enumerate(pathways)}
        x = np.stack([rows_by_key[k][1] for k in keys])
        masses = np.array([rows_by_key[k][0]['precursor_mz'] for k in keys])
        y = np.zeros((len(keys), len(pathways)), dtype=np.float32)
        for i, key in enumerate(keys):
            y[i, [lookup[p] for p in annotation[key]]] = 1
        folds = np.array([int(hashlib.sha256(('M4-S1-fold:' + k).encode()).hexdigest(), 16) % 5 for k in keys])
        values = {a: np.zeros(len(keys)) for a in ['spectrum_nn', 'mass_nn', 'permuted_spectrum_nn', 'frequency']}
        fold_reports, records = [], []
        for fold in range(5):
            tr, te = np.flatnonzero(folds != fold), np.flatnonzero(folds == fold)
            assert len(te) and len(tr) and not set(keys[i] for i in tr) & set(keys[i] for i in te)
            labels, truth = y[tr], y[te]
            freq = labels.sum(axis=0)
            neighbour = np.argmax(x[te] @ x[tr].T, axis=1)
            mass_neighbour = np.argmin(abs(masses[te, None] - masses[None, tr]), axis=1)
            perm = np.arange(len(tr))
            rng = np.random.default_rng(20261203 + fold)
            for degree in np.unique(labels.sum(axis=1)):
                ix = np.flatnonzero(labels.sum(axis=1) == degree)
                perm[ix] = rng.permutation(ix)
            assert np.array_equal(labels[perm].sum(axis=0), freq)
            assert np.array_equal(labels[perm].sum(axis=1), labels.sum(axis=1))
            scores = {'spectrum_nn': labels[neighbour] * (len(tr) + 1) + freq,
                      'mass_nn': labels[mass_neighbour] * (len(tr) + 1) + freq,
                      'permuted_spectrum_nn': labels[perm][neighbour] * (len(tr) + 1) + freq,
                      'frequency': np.broadcast_to(freq, truth.shape)}
            fr = {'fold': fold, 'train': len(tr), 'test': len(te), 'overlap': 0,
                  'unsupported_truth_edges': int(truth[:, freq == 0].sum()),
                  'permuted_rows_changed': int(np.any(labels != labels[perm], axis=1).sum())}
            for arm, score in scores.items():
                values[arm][te] = pathway_recall(score, truth)
                fr[arm] = float(values[arm][te].mean())
            fold_reports.append(fr)
            for j, i in enumerate(te):
                row = rows_by_key[keys[i]][0]
                record = {'metric_key': keys[i], 'full_inchikey': row['inchikey'], 'fold': fold,
                          'source_row': row['source_row'], 'spectrum_neighbour': keys[tr[neighbour[j]]],
                          'mass_neighbour': keys[tr[mass_neighbour[j]]], 'annotation_count': int(y[i].sum())}
                record.update({a: float(v[i]) for a, v in values.items()})
                records.append(record)
        deltas = {}
        for arm in ['mass_nn', 'permuted_spectrum_nn', 'frequency']:
            delta = values['spectrum_nn'] - values[arm]
            rng = np.random.default_rng(20261203)
            boot = [float(delta[rng.integers(len(keys), size=len(keys))].mean()) for _ in range(1000)]
            deltas[arm] = {'mean': float(delta.mean()), 'ci90': np.quantile(boot, [.05, .95]).tolist()}
        gate = (all(deltas[a]['mean'] >= .02 and deltas[a]['ci90'][0] > 0 for a in ['mass_nn', 'permuted_spectrum_nn'])
                and all(f['spectrum_nn'] > f['frequency'] for f in fold_reports))
        saved = out / 'per_identity_research_only.parquet'
        pl.DataFrame(records).sort('metric_key').write_parquet(saved)
        report.update(status='COMPLETE_DIAGNOSTIC', pathways=len(pathways), folds=fold_reports,
                      recall10={a: float(v.mean()) for a, v in values.items()}, paired_differences=deltas,
                      further_study_gate_passed=gate, remote_output={'path': str(saved), 'bytes': saved.stat().st_size, 'sha256': file_hash(saved)})
    report['runtime_seconds'] = time.monotonic() - started
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    m4_spectral_bridge()
