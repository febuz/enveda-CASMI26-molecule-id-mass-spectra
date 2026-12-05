"""Own documentation prior for our candidate catalogue, from the own PubChem layer (casmi26-own-pubchem). Zero-trust.

Split from build_pubchem_own.py (21-11): the layer job only streams/aggregates NCBI FTP; this job maps our catalogue
(training_candidate_catalog + coconut_catalog) onto it. Join key: standard InChIKey14 of each catalogue SMILES (PubChem's own
key block). Output key: the official competition key (RDKit 2026.03.3 tautomer-canonical, stereo-free InChIKey14), taken from
our structure cache where present, else computed in a process pool. Molecules with > MAX_HEAVY heavy atoms keep the standard
key and are flagged (key_exact = false) instead of risking hour-long tautomer enumeration. No pandas.
Output: own_pool_popularity.csv (inchikey14, pop, np, train_struct) + .parquet with all pop variants + manifest.
"""
from pathlib import Path
import argparse, hashlib, json, os, sys, time
from multiprocessing import Pool
import polars as pl

MAX_HEAVY = 120
_TE = None


def keys(smiles):
    """(standard InChIKey14, heavy atoms) for one SMILES."""
    global _TE
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    if _TE is None:
        RDLogger.DisableLog('rdApp.*'); _TE = rdMolStandardize.TautomerEnumerator()
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        return None, 0
    return Chem.MolToInchiKey(m)[:14] or None, m.GetNumHeavyAtoms()


def official(smiles):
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
    ap = argparse.ArgumentParser()
    for n in ('layer', 'assets', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--cache', type=Path, default=None, help='structure cache dir (structure_cache_manifest.json)')
    ap.add_argument('--workers', type=int, default=max(1, os.cpu_count() or 4)); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic(); log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=str), flush=True)
    from rdkit import rdBase
    assert rdBase.rdkitVersion == '2026.03.3', rdBase.rdkitVersion
    assert official('CC(=O)OC1=CC=CC=C1C(=O)O') == 'BSYNRYMUTXBXSQ'
    shards = sorted(a.layer.glob('pubchem_own_*.parquet')); assert shards, 'no layer shards'
    lman = json.loads(next(a.layer.glob('pubchem_own_manifest.json')).read_text()); assert not lman.get('smoke_limit'), 'layer is a smoke build'
    vcols = [c for c in pl.read_parquet_schema(shards[0]) if c.startswith('l') and c.endswith(('_grp', '_rep'))]
    pc = pl.scan_parquet(shards).select(pl.col('ik14').alias('std_ik14'), pl.col('cid').alias('pubchem_cid'), *vcols, 'pop').collect()
    log(stage='layer', groups=pc.height)
    cat = pl.concat([pl.read_parquet(a.assets/n, columns=['smiles']).with_columns(pl.lit(n.split('_')[0]).alias('src'))
                     for n in ('training_candidate_catalog.parquet', 'coconut_catalog.parquet')])
    cat = cat.group_by('smiles').agg((pl.col('src') == 'coconut').any().alias('np'), (pl.col('src') == 'training').any().alias('train_struct'))
    smiles = cat['smiles'].to_list()
    with Pool(a.workers) as pool:
        sk = pool.map(keys, smiles, chunksize=2000)
        log(stage='standard_keys', n=len(sk))
        cat = cat.with_columns(pl.Series('std_ik14', [x[0] for x in sk], pl.String), pl.Series('heavy', [x[1] for x in sk], pl.Int32))
        cached = 0
        if a.cache:
            parts = [pl.read_parquet(a.cache/f['file'], columns=['smiles', 'metric_key'])
                     for f in json.loads((a.cache/'structure_cache_manifest.json').read_text())['files']]
            memo = pl.concat(parts).unique('smiles'); cat = cat.join(memo, on='smiles', how='left'); cached = int(cat['metric_key'].is_not_null().sum())
        else:
            cat = cat.with_columns(pl.lit(None, pl.String).alias('metric_key'))
        todo = cat.filter(pl.col('metric_key').is_null() & (pl.col('heavy') <= MAX_HEAVY))['smiles'].to_list()
        log(stage='official_keys_start', cached=cached, to_compute=len(todo))
        done = dict(zip(todo, pool.map(official, todo, chunksize=500)))
    cat = cat.with_columns(pl.col('metric_key').fill_null(pl.col('smiles').replace_strict(done, default=None, return_dtype=pl.String)))
    cat = cat.with_columns(key_exact=pl.col('metric_key').is_not_null(), inchikey14=pl.coalesce('metric_key', 'std_ik14'))
    log(stage='official_keys_done', exact=int(cat['key_exact'].sum()), approx=int((~cat['key_exact']).sum()))
    tab = cat.join(pc, on='std_ik14', how='left').with_columns(in_pubchem=pl.col('pubchem_cid').is_not_null())
    tab = tab.with_columns([pl.col(c).fill_null(0.) for c in vcols+['pop']]).drop_nulls('inchikey14')
    tab.write_parquet(a.out/'own_pool_popularity.parquet', compression='zstd')
    agg = tab.group_by('inchikey14').agg(pl.col('pop').max(), pl.col('np').any(), pl.col('train_struct').any()).sort('inchikey14')
    agg.write_csv(a.out/'own_pool_popularity.csv')
    man = {'layer_manifest_sha256': lman.get('script_sha256'), 'layer_retrieved_utc': lman.get('retrieved_utc'), 'rdkit': rdBase.rdkitVersion,
           'catalogue_structures': cat.height, 'keys': agg.height, 'official_from_cache': cached, 'official_computed': len(todo),
           'approx_keys_heavy_gt': MAX_HEAVY, 'approx_keys': int((~tab['key_exact']).sum()), 'in_pubchem_share': round(float(tab['in_pubchem'].mean()), 4),
           'pop_definition': 'ln(1+sum SID all types) + ln(1+sum PMID all types) over the InChIKey connectivity block (layer column pop)',
           'csv_sha256': hashlib.sha256((a.out/'own_pool_popularity.csv').read_bytes()).hexdigest(), 'workers': a.workers,
           'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'seconds': round(time.monotonic()-t0), 'pandas_imported': 'pandas' in sys.modules}
    (a.out/'own_prior_manifest.json').write_text(json.dumps(man, indent=1)); log(stage='done', **man)


if __name__ == '__main__':
    sys.exit(main())
