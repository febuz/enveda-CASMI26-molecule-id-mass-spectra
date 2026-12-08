"""Resumable read-only-source metric crosswalk. Run only on remote CPU.

No relevance labels or predictions are read. Rich source SMILES stay intact;
metric identity is an additional column, never a replacement of chemistry.
"""
import argparse
import concurrent.futures
import glob
import hashlib
import json
import os
from pathlib import Path
import time


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def canonical_batch(items):
    import rdkit
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    assert rdkit.__version__ == '2026.03.3', rdkit.__version__
    RDLogger.DisableLog('rdApp.*')
    enumerator = rdMolStandardize.TautomerEnumerator()
    result = []
    for smiles in items:
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                raise ValueError('invalid_smiles')
            Chem.RemoveStereochemistry(mol)
            mol = enumerator.Canonicalize(mol)
            canonical = Chem.MolToSmiles(mol, canonical=True)
            full_key = Chem.MolToInchiKey(mol)
            if not full_key:
                raise ValueError('empty_inchikey')
            result.append((smiles, full_key[:14], canonical, None))
        except Exception as error:
            result.append((smiles, None, None, type(error).__name__ + ':' + str(error)))
    return result


def atomic_json(path, value):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2) + '\n')
    temp.replace(path)


def main():
    import polars as pl
    import rdkit
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=8)
    parser.add_argument('--chunk-size', type=int, default=256)
    args = parser.parse_args()
    assert 1 <= args.workers <= 8
    assert rdkit.__version__ == '2026.03.3'
    assert not str(Path.cwd()).startswith('/Users/')
    started = time.monotonic()
    args.out.mkdir(parents=True, exist_ok=True)
    train = Path('/home/knight2/casmi26/data/train.parquet')
    panels = sorted(glob.glob('/mnt/pmem1/casmi26/runs/s1v7/panels/panels_FRESHDEV_p*/panels/*.parquet'))
    assert panels
    sources = {str(p): digest(p) for p in [train, *map(Path, panels)]}
    assert sources[str(train)] == '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'
    smiles = pl.concat([
        pl.read_parquet(train, columns=['normalized_smiles']).rename({'normalized_smiles': 'smiles'}),
        *[pl.read_parquet(p, columns=['cand_smiles']).rename({'cand_smiles': 'smiles'}) for p in panels],
    ]).unique().sort('smiles')['smiles'].to_list()
    assert all(isinstance(s, str) and s for s in smiles), 'null/empty source chemistry'
    input_hash = hashlib.sha256(json.dumps(smiles, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    contract = {'source_sha256': digest(__file__), 'rdkit': rdkit.__version__,
                'sources': sources, 'smiles_sha256': input_hash, 'smiles_count': len(smiles),
                'chunk_size': args.chunk_size, 'metric': 'RemoveStereo -> default TautomerEnumerator.Canonicalize -> InChIKey14'}
    contract_path = args.out / 'contract.json'
    if contract_path.exists():
        assert json.loads(contract_path.read_text()) == contract, 'resume contract differs'
    else:
        atomic_json(contract_path, contract)
    chunks = [smiles[i:i + args.chunk_size] for i in range(0, len(smiles), args.chunk_size)]
    pending = []
    for index, chunk in enumerate(chunks):
        path = args.out / f'part-{index:05d}.parquet'
        if path.exists():
            frame = pl.read_parquet(path)
            assert frame['smiles'].to_list() == chunk, f'bad resume shard {index}'
        else:
            pending.append((index, chunk))
    print(json.dumps({'status': 'RUNNING', 'unique_smiles': len(smiles), 'chunks': len(chunks),
                      'pending': len(pending), 'workers': args.workers}), flush=True)
    # Submit bounded batches, persist immediately on completion. Resume never
    # trusts a shard from another source/version/input contract.
    completed = len(chunks) - len(pending)
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(canonical_batch, chunk): index for index, chunk in pending}
        for future in concurrent.futures.as_completed(futures):
            index = futures[future]
            records = future.result()
            frame = pl.DataFrame(records, schema=[('smiles', pl.String), ('metric_key', pl.String),
                    ('canonical_smiles', pl.String), ('error', pl.String)], orient='row')
            path = args.out / f'part-{index:05d}.parquet'
            temp = path.with_suffix('.tmp')
            frame.write_parquet(temp)
            temp.replace(path)
            completed += 1
            if completed % 25 == 0 or completed == len(chunks):
                progress = {'status': 'RUNNING', 'completed_chunks': completed, 'chunks': len(chunks),
                            'seconds': time.monotonic() - started, 'pid': os.getpid()}
                atomic_json(args.out / 'progress.json', progress)
                print(json.dumps(progress), flush=True)
    parts = sorted(args.out.glob('part-*.parquet'))
    frame = pl.concat([pl.read_parquet(p) for p in parts])
    assert frame['smiles'].to_list() == smiles
    invalid = frame.filter(pl.col('metric_key').is_null()).height
    report = {'status': 'COMPLETE' if invalid == 0 else 'COMPLETE_WITH_INVALID_CHEMISTRY',
              'source_sha256': digest(__file__), 'contract_sha256': digest(contract_path),
              'rows': frame.height, 'invalid': invalid, 'metric_keys': frame['metric_key'].n_unique(),
              'parts': {p.name: digest(p) for p in parts}, 'seconds': time.monotonic() - started,
              'gpu_used': False, 'quality_measured': False, 'pandas_imported': 'pandas' in __import__('sys').modules}
    atomic_json(args.out / 'receipt.json', report)
    print(json.dumps({k: v for k, v in report.items() if k != 'parts'}), flush=True)


if __name__ == '__main__':
    main()
