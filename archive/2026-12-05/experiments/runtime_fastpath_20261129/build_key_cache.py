"""F1 key cache builder (Claude, 30-11; issue #2 = SERVER_BACKLOG E1). Structure-only memoization of the official metric key.
For every input SMILES it computes exactly numeric_contract.identity(): MolFromSmiles -> RemoveStereochemistry -> TautomerEnumerator.Canonicalize
-> (InChIKey[:14], non-isomeric canonical SMILES), RDKit 2026.03.3; invalid structures are skipped (identity returns None for them).
Output = the structure-cache format load_structure_cache() verifies (columns smiles/metric_key/canonical_smiles, per-file sha256 + rows,
status passed_structure_cache, no labels/queries/predictions). Shards of an existing cache can be carried over byte-identically (--base).
No test data is read. Usage (node2): python3 build_key_cache.py --inputs P1.parquet ... --col smiles --out DIR [--base OLD_CACHE_DIR] --workers 24"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
SHARD = 200_000


def _init():
    global Chem, TAUT
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    import rdkit
    assert rdkit.__version__ == '2026.03.3'
    RDLogger.DisableLog('rdApp.*'); TAUT = rdMolStandardize.TautomerEnumerator()


def _keys(smiles):
    out = []
    for s in smiles:
        try:
            m = Chem.MolFromSmiles(s)
            if m is None:
                continue
            Chem.RemoveStereochemistry(m); m = TAUT.Canonicalize(m); k = Chem.MolToInchiKey(m)
            if k:
                out.append((s, k[:14], Chem.MolToSmiles(m, isomericSmiles=False)))
        except (RuntimeError, ValueError, TypeError):
            continue
    return out


def sha(p):
    with open(p, 'rb') as fh:
        return hashlib.file_digest(fh, 'sha256').hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--inputs', nargs='+', type=Path, required=True); ap.add_argument('--col', default='smiles')
    ap.add_argument('--out', type=Path, required=True); ap.add_argument('--base', type=Path); ap.add_argument('--workers', type=int, default=24)
    ap.add_argument('--prefix', default='f1keys'); a = ap.parse_args(); t0 = time.time()
    import polars as pl
    a.out.mkdir(parents=True, exist_ok=True); files = []; known = set()
    if a.base:   # carry the existing cache over byte-identically
        bm = json.loads((a.base/'structure_cache_manifest.json').read_text())
        for it in bm['files']:
            shutil.copy2(a.base/it['file'], a.out/it['file']); files.append(it)
            known |= set(pl.read_parquet(a.out/it['file'], columns=['smiles'])['smiles'].to_list())
    todo = pl.concat([pl.scan_parquet(p).select(pl.col(a.col).alias('smiles')) for p in a.inputs]).drop_nulls().unique().collect()['smiles'].to_list()
    todo = sorted(s for s in todo if s not in known); print(json.dumps({'stage': 'todo', 'n': len(todo), 'carried': len(known)}), flush=True)
    chunks = [todo[i:i+2000] for i in range(0, len(todo), 2000)]; buf = []; n_ok = 0; shard = 0

    def flush():
        nonlocal buf, shard
        if not buf:
            return
        f = f'{a.prefix}_{shard:05d}.parquet'; df = pl.DataFrame(buf, schema=['smiles', 'metric_key', 'canonical_smiles'], orient='row')
        df.write_parquet(a.out/f); files.append({'file': f, 'rows': df.height, 'sha256': sha(a.out/f)}); shard += 1; buf = []
    with ProcessPoolExecutor(a.workers, initializer=_init) as ex:
        for i, res in enumerate(ex.map(_keys, chunks, chunksize=4)):
            buf += res; n_ok += len(res)
            if len(buf) >= SHARD:
                flush()
            if i % 200 == 0:
                print(json.dumps({'stage': 'progress', 'chunks': i, 'of': len(chunks), 'ok': n_ok, 's': round(time.time()-t0)}), flush=True)
    flush()
    man = {'status': 'passed_structure_cache', 'labels_read': False, 'query_ids_stored': False, 'query_peaks_stored': False, 'predictions_stored': False,
           'key': 'raw structure only', 'definition': 'numeric_contract.identity (RDKit 2026.03.3: RemoveStereochemistry, TautomerEnumerator.Canonicalize, InChIKey[:14], non-isomeric SMILES)',
           'builder': 'experiments/runtime_fastpath_20261129/build_key_cache.py', 'inputs': [str(p) for p in a.inputs], 'files': files,
           'rows_total': sum(f['rows'] for f in files), 'new_rows': n_ok, 'seconds': round(time.time()-t0)}
    (a.out/'structure_cache_manifest.json').write_text(json.dumps(man, indent=1)); print(json.dumps({k: v for k, v in man.items() if k != 'files'}), flush=True)


if __name__ == '__main__':
    sys.exit(main())
