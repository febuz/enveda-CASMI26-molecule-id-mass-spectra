"""E1 (server backlog): official competition key for every structure of the own PubChem layer, on the EPYC.

Official key = InChIKey14 of the RDKit 2026.03.3 tautomer-canonical, stereo-free molecule (same definition as
polars_catalogue_inference.official_key). Input: the shards of casmi26-own-pubchem (cid, smiles). Output per shard:
keys_<shard>.parquet with cid, metric_key (null when RDKit cannot parse). Resumable: finished shards are skipped.
Usage: python build_pubchem_keys.py --layer DIR --out DIR [--workers N]. No pandas.
"""
from pathlib import Path
import argparse, hashlib, json, os, sys, time
from multiprocessing import Pool
import polars as pl

_TE = None


def key(smiles):
    global _TE
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    if _TE is None:
        RDLogger.DisableLog('rdApp.*'); _TE = rdMolStandardize.TautomerEnumerator()
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        return None
    Chem.RemoveStereochemistry(m)
    try:
        return Chem.MolToInchiKey(_TE.Canonicalize(m))[:14] or None
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--layer', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 8)-4)); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    from rdkit import rdBase
    assert rdBase.rdkitVersion == '2026.03.3', f'metric needs RDKit 2026.03.3, found {rdBase.rdkitVersion}'
    assert key('CC(=O)OC1=CC=CC=C1C(=O)O') == 'BSYNRYMUTXBXSQ'
    t0 = time.monotonic(); done = []
    with Pool(a.workers) as pool:
        for shard in sorted(a.layer.glob('pubchem_own_*.parquet')):
            dst = a.out/shard.name.replace('pubchem_own_', 'keys_')
            if not dst.exists():
                df = pl.read_parquet(shard, columns=['cid', 'smiles'])
                ks = pool.map(key, df['smiles'].to_list(), chunksize=2000)
                df.select('cid').with_columns(pl.Series('metric_key', ks, pl.String)).write_parquet(dst, compression='zstd')
            k = pl.read_parquet(dst)
            done.append({'file': dst.name, 'rows': k.height, 'null_keys': k['metric_key'].null_count(), 'sha256': hashlib.sha256(dst.read_bytes()).hexdigest()})
            print(json.dumps({'t': round(time.monotonic()-t0), **done[-1]}), flush=True)
    (a.out/'keys_manifest.json').write_text(json.dumps({'definition': 'InChIKey14 of RDKit tautomer-canonical stereo-free molecule',
        'rdkit': rdBase.rdkitVersion, 'workers': a.workers, 'shards': done, 'seconds': round(time.monotonic()-t0),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}, indent=1))


if __name__ == '__main__':
    sys.exit(main())
