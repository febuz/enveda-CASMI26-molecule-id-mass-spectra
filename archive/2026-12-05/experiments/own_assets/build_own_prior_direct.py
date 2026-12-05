"""Fast own documentation prior straight from NCBI FTP for our catalogue only (owner 21-11: better V8 today). Zero-trust.

Same pop definition as the layer build: ln(1 + sum SID links) + ln(1 + sum PMID links), all link types, summed over all CIDs whose
standard InChIKey connectivity block equals that of the catalogue structure. Streams CID-InChI-Key (keeps only catalogue blocks),
CID-SID and CID-PMID. Output key = official competition key: from our structure cache (covers the test mass windows), else
computed in a process pool within --key-budget seconds, else the standard block (flagged key_exact=false). No pandas.
"""
from pathlib import Path
import argparse, hashlib, json, os, sys, time
from multiprocessing import Pool
import numpy as np
import polars as pl
sys.path.insert(0, str(Path(__file__).parent))
from build_pubchem_own import stream_tsv, counts_into, ASPIRIN, MAXCID   # noqa: E402
from build_own_prior import keys, official   # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    for n in ('assets', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--cache', type=Path, default=None); ap.add_argument('--key-budget', type=int, default=900)
    ap.add_argument('--workers', type=int, default=max(1, os.cpu_count() or 4)); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic(); log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=str), flush=True)
    from rdkit import rdBase
    assert rdBase.rdkitVersion == '2026.03.3', rdBase.rdkitVersion
    cat = pl.concat([pl.read_parquet(a.assets/n, columns=['smiles']).with_columns(pl.lit(n.split('_')[0]).alias('src'))
                     for n in ('training_candidate_catalog.parquet', 'coconut_catalog.parquet')])
    cat = cat.group_by('smiles').agg((pl.col('src') == 'coconut').any().alias('np'), (pl.col('src') == 'training').any().alias('train_struct'))
    smiles = cat['smiles'].to_list(); pool = Pool(a.workers)
    sk = pool.map(keys, smiles, chunksize=2000)
    cat = cat.with_columns(pl.Series('std_ik14', [x[0] for x in sk], pl.String), pl.Series('heavy', [x[1] for x in sk], pl.Int32))
    blocks = cat['std_ik14'].drop_nulls().unique(); log(stage='catalogue_std_keys', structures=cat.height, blocks=blocks.len())
    checks = {}
    # CIDs per catalogue block
    keep = np.zeros(MAXCID, bool); parts = []
    for df in stream_tsv('CID-InChI-Key.gz', 3, [(0, 'cid'), (2, 'key')], log):
        df = df.with_columns(pl.col('cid').cast(pl.Int64, strict=False), pl.col('key').str.slice(0, 14).alias('ik14')).drop_nulls(['cid', 'ik14'])
        hit = df.filter(pl.col('cid') == ASPIRIN['cid'])
        if hit.height:
            checks['inchikey_column'] = hit['key'][0]; assert hit['ik14'][0] == ASPIRIN['ik14'], f'CID-InChI-Key layout changed: {hit.row(0)}'
        df = df.filter(pl.col('ik14').is_in(blocks) & (pl.col('cid') < MAXCID)).select('cid', 'ik14')
        keep[df['cid'].to_numpy()] = True; parts.append(df)
    cid2ik = pl.concat(parts); assert 'inchikey_column' in checks; log(stage='cids', cids=cid2ik.height)
    cnt = {'sid': np.zeros(MAXCID, np.uint32), 'pmid': np.zeros(MAXCID, np.uint32)}
    for name, tag in (('CID-SID.gz', 'sid'), ('CID-PMID.gz', 'pmid')):
        types = {}
        for df in stream_tsv(name, 3, [(0, 'cid'), (2, 'type')], log):
            df = df.with_columns(pl.col('cid').cast(pl.Int64, strict=False)).drop_nulls('cid').filter(pl.col('cid') < MAXCID)
            for t, n in df['type'].value_counts().iter_rows():
                types[str(t)] = types.get(str(t), 0)+n
            c = df['cid'].to_numpy(); counts_into(cnt[tag], c[keep[c]])
        checks[f'{tag}_link_types'] = types; checks[f'aspirin_{tag}'] = int(cnt[tag][ASPIRIN['cid']])
    assert checks['aspirin_sid'] > 0 or ASPIRIN['ik14'] not in set(blocks.to_list()), 'aspirin in catalogue but no SID links'
    c = cid2ik['cid'].to_numpy()
    grp = cid2ik.with_columns(pl.Series('nsid', cnt['sid'][c].astype(np.int64)), pl.Series('npmid', cnt['pmid'][c].astype(np.int64))).group_by('ik14').agg(
        pl.len().alias('n_cids'), pl.col('nsid').sum(), pl.col('npmid').sum(), pl.col('cid').min().alias('pubchem_cid'))
    grp = grp.with_columns(lsid=pl.col('nsid').log1p(), lpmid=pl.col('npmid').log1p()).with_columns(pop=pl.col('lsid')+pl.col('lpmid')).rename({'ik14': 'std_ik14'})
    del cnt, keep
    # official key: cache -> pool within budget -> standard block
    cached = 0
    if a.cache:
        memo = pl.concat([pl.read_parquet(a.cache/f['file'], columns=['smiles', 'metric_key'])
                          for f in json.loads((a.cache/'structure_cache_manifest.json').read_text())['files']]).unique('smiles')
        cat = cat.join(memo, on='smiles', how='left'); cached = int(cat['metric_key'].is_not_null().sum())
    else:
        cat = cat.with_columns(pl.lit(None, pl.String).alias('metric_key'))
    todo = cat.filter(pl.col('metric_key').is_null() & (pl.col('heavy') <= 120)).sort('heavy')['smiles'].to_list(); done = {}; tk = time.monotonic()
    for s, k in zip(todo, pool.imap(official, todo, chunksize=200)):
        done[s] = k
        if time.monotonic()-tk > a.key_budget:
            break
    pool.terminate()
    cat = cat.with_columns(pl.col('metric_key').fill_null(pl.col('smiles').replace_strict(done, default=None, return_dtype=pl.String)))
    cat = cat.with_columns(key_exact=pl.col('metric_key').is_not_null(), inchikey14=pl.coalesce('metric_key', 'std_ik14'))
    log(stage='official_keys', cached=cached, computed=len(done), to_compute=len(todo), approx=int((~cat['key_exact']).sum()))
    tab = cat.join(grp, on='std_ik14', how='left').with_columns(in_pubchem=pl.col('pubchem_cid').is_not_null())
    tab = tab.with_columns([pl.col(x).fill_null(0.) for x in ('lsid', 'lpmid', 'pop')]).drop_nulls('inchikey14')
    tab.write_parquet(a.out/'own_pool_popularity.parquet', compression='zstd')
    agg = tab.group_by('inchikey14').agg(pl.col('pop').max(), pl.col('np').any(), pl.col('train_struct').any()).sort('inchikey14')
    agg.write_csv(a.out/'own_pool_popularity.csv')
    man = {'source': 'https://ftp.ncbi.nlm.nih.gov/pubchem/Compound/Extras/ (public domain)', 'retrieved_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
           'pop_definition': 'ln(1+sum SID, all link types) + ln(1+sum PMID, all link types) over all CIDs of the standard InChIKey connectivity block',
           'checks': checks, 'catalogue_structures': cat.height, 'keys': agg.height, 'in_pubchem_share': round(float(tab['in_pubchem'].mean()), 4),
           'official_from_cache': cached, 'official_computed': len(done), 'approx_keys': int((~tab['key_exact']).sum()),
           'csv_sha256': hashlib.sha256((a.out/'own_pool_popularity.csv').read_bytes()).hexdigest(),
           'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'seconds': round(time.monotonic()-t0), 'pandas_imported': 'pandas' in sys.modules}
    (a.out/'own_prior_manifest.json').write_text(json.dumps(man, indent=1)); log(stage='done', **{k: v for k, v in man.items() if k != 'checks'})


if __name__ == '__main__':
    sys.exit(main())
