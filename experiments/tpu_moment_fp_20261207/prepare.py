"""Remote CPU preparation from official raw data; no external model or prepared arrays."""
import hashlib
import json
import os
import sys
from pathlib import Path
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import rdkit
from features import moment_features


def prepare_tpu_pilot(raw, repo, groups, out):
    assert not str(Path.cwd()).startswith('/Users/'), 'remote CPU only'
    assert rdkit.__version__ == '2026.03.3', rdkit.__version__
    sys.modules['pandas'] = None
    common_dir = repo/'experiments/own_engine2_recovery_20261205/recovered_prepare'
    sys.path.insert(0, str(common_dir))
    from common import own_structure, own_role, own_sha
    config = json.loads((common_dir/'config.json').read_text())
    assert own_sha(raw) == config['train_sha256'], 'raw data hash mismatch'
    out.mkdir(parents=True, exist_ok=True)
    meta = pl.read_parquet(raw, columns=['normalized_smiles','inchikey14','ingest_lib'])
    banned_raw = set()
    group_hashes = {}
    for path in sorted(groups.glob('groups_*.parquet')):
        if path.name not in {'groups_blind.parquet','groups_eval0.parquet','groups_eval1.parquet','groups_npdev.parquet'}:
            continue
        frame = pl.read_parquet(path, columns=['key'])
        banned_raw.update(str(x)[:14] for x in frame['key'].drop_nulls())
        group_hashes[path.name] = own_sha(path)
    assert len(group_hashes) == 4, 'four frozen exclusion panels required'
    excluded = meta.filter(pl.col('ingest_lib').is_in(config['excluded_libraries']) |
                           pl.col('inchikey14').is_in(sorted(banned_raw)))
    # Propagate the observed raw-ID and canonical aliases across every library row.
    banned_raw.update(str(x)[:14] for x in excluded['inchikey14'].drop_nulls())
    excluded_smiles = set(excluded['normalized_smiles'].drop_nulls())
    banned_metric = set()
    for s in sorted(excluded_smiles):
        parsed = own_structure(s)
        if parsed is not None:
            banned_metric.add(parsed[0])
    metadata = {'stage':'excluded','raw_exclusion_ids':len(banned_raw),
                'metric_exclusion_ids':len(banned_metric),'panel_hashes':group_hashes}
    print(json.dumps(metadata), flush=True)
    pf = pq.ParquetFile(raw)
    columns = ['normalized_smiles','inchikey14','precursor_mz','ms2_mzs','ms2_normalized_intensities']
    batch = next(pf.iter_batches(batch_size=65536, columns=columns)).to_pydict()
    source_rows = len(batch['normalized_smiles'])
    cache, counts, records, xs, ys, roles = {}, {}, [], [], [], []
    for i, s in enumerate(batch['normalized_smiles']):
        rawkey = str(batch['inchikey14'][i])[:14]
        if rawkey in banned_raw or s in excluded_smiles or not isinstance(s, str):
            continue
        if s not in cache:
            cache[s] = own_structure(s)
        parsed = cache[s]
        if parsed is None:
            continue
        key, canonical, mass, bits = parsed
        role = own_role(key, config['split_salt'])
        if key in banned_metric or role not in ('train','dev') or counts.get(key, 0) >= 4:
            continue
        try:
            x = moment_features(batch['ms2_mzs'][i], batch['ms2_normalized_intensities'][i], batch['precursor_mz'][i])
        except (ValueError, TypeError):
            continue
        counts[key] = counts.get(key, 0)+1
        xs.append(x); ys.append(np.unpackbits(bits)[:4096]); roles.append(role=='dev')
        records.append({'raw_row':i,'raw_key':rawkey,'metric_key':key,'role':role,
                        'source_isomeric_smiles':s,'metric_canonical_smiles':canonical})
    assert len(xs) >= 256 and sum(roles) >= 16, 'insufficient bounded training/dev data'
    train_keys = {r['metric_key'] for r in records if r['role']=='train'}
    dev_keys = {r['metric_key'] for r in records if r['role']=='dev'}
    assert not (train_keys & dev_keys or (train_keys | dev_keys) & banned_metric)
    np.savez_compressed(out/'pilot.npz', x=np.stack(xs), y=np.stack(ys).astype(np.uint8),
                        dev=np.asarray(roles, bool))
    pl.DataFrame(records).write_parquet(out/'identity_provenance.parquet')
    metadata.update(status='PASS', raw_sha256=config['train_sha256'], raw_rows_considered=source_rows,
                    rows=len(xs),train_identities=len(train_keys),dev_identities=len(dev_keys),
                    train_dev_metric_overlap=0, excluded_metric_overlap=0,
                    split_salt=config['split_salt'], rdkit_version=rdkit.__version__,
                    common_sha256=own_sha(common_dir/'common.py'),
                    arrays_sha256=own_sha(out/'pilot.npz'),
                    identity_sha256=own_sha(out/'identity_provenance.parquet'),
                    prepare_sha256=own_sha(Path(__file__)), features_sha256=own_sha(Path(__file__).with_name('features.py')))
    (out/'preparation_receipt.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print(json.dumps(metadata), flush=True)


if __name__ == '__main__':
    import argparse
    p=argparse.ArgumentParser()
    for name in ('raw','repo','groups','out'):
        p.add_argument('--'+name, type=Path, required=True)
    a=p.parse_args()
    prepare_tpu_pilot(a.raw,a.repo,a.groups,a.out)
