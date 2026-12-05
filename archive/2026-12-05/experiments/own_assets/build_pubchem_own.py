"""Own PubChem structure layer and documentation prior, rebuilt from the primary source (owner 21-11: zero trust; replaces the
third-party dmitriigluzdov/casmi26-pubchem-popularity-prior). Source: NCBI PubChem FTP, Compound/Extras (public domain).

Streams (no full download to disk): CID-Mass, CID-InChI-Key, CID-SID, CID-PMID, CID-SMILES. Keeps neutral, single-component
organic compounds with monoisotopic mass 50-2000 Da. Groups stereo/isotope variants by the InChIKey connectivity block; per group
a representative CID (most substance records), stereo-stripped SMILES and mass. Documentation counts are kept in variants
(all link types vs type 1; group sum vs representative only) so any difference to the V5 prior can be explained, not guessed.
Writes mass-sorted zstd shards and an own prior for our candidate catalogue keyed by the official competition key.
Every format assumption is asserted on a known compound (aspirin, CID 2244) before it is used. No pandas.
"""
from pathlib import Path
import argparse, gzip, hashlib, io, json, sys, time, urllib.request
import numpy as np
import polars as pl

BASE = 'https://ftp.ncbi.nlm.nih.gov/pubchem/Compound/Extras/'
MAXCID = 260_000_000
ASPIRIN = {'cid': 2244, 'formula': 'C9H8O4', 'mono': 180.04225, 'ik14': 'BSYNRYMUTXBXSQ', 'smiles_has': 'CC(=O)OC1=CC=CC=C1C(=O)O'}


def frame(buf, ncols, cols):
    df = pl.read_csv(io.BytesIO(buf), separator='\t', has_header=False, new_columns=[f'c{i}' for i in range(ncols)],
                     quote_char=None, truncate_ragged_lines=True, infer_schema=False)
    return df.select([pl.col(f'c{i}').alias(c) for i, c in cols])


def stream_tsv(name, ncols, cols, log, chunk=1 << 27, limit=0):
    """Yield polars frames (all columns as strings) from a gzipped TSV on the FTP, decompressed on the fly in ~128 MB pieces."""
    req = urllib.request.Request(BASE+name, headers={'User-Agent': 'dataset-build'})
    n = 0
    with urllib.request.urlopen(req, timeout=600) as resp, gzip.GzipFile(fileobj=resp) as gz:
        rest = b''
        while True:
            buf = gz.read(chunk)
            if not buf:
                break
            buf = rest+buf; cut = buf.rfind(b'\n'); rest = buf[cut+1:]; buf = buf[:cut+1]
            if buf:
                df = frame(buf, ncols, cols); n += df.height; yield df
            if limit and n >= limit:
                rest = b''
                break
        if rest.strip():
            df = frame(rest+b'\n', ncols, cols); n += df.height; yield df
    log(stage='streamed', file=name, rows=n)


def counts_into(arr, cids):
    u, c = np.unique(cids, return_counts=True); arr[u] += c.astype(arr.dtype)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--assets', type=Path, default=None, help='dir with training_candidate_catalog/coconut_catalog/canonical_candidates parquet')
    ap.add_argument('--library-keys', type=Path, default=None, help='parquet/csv with a metric_key or inchikey14 column (own spectral library)')
    ap.add_argument('--limit', type=int, default=0, help='rows per file for a smoke run'); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    import resource
    t0 = time.monotonic(); log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), 'rss_gb': round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20, 1), **k}, default=str), flush=True)
    checks, dropped = {}, {}
    # 1. mass + formula: neutral, single component, contains carbon, 50-2000 Da
    mass = np.full(MAXCID, np.nan, np.float32); keep = np.zeros(MAXCID, bool)
    for df in stream_tsv('CID-Mass.gz', 4, [(0, 'cid'), (1, 'formula'), (2, 'mono'), (3, 'exact')], log, limit=a.limit):
        df = df.with_columns(pl.col('cid').cast(pl.Int64, strict=False), pl.col('mono').cast(pl.Float64, strict=False)).drop_nulls(['cid', 'mono'])
        hit = df.filter(pl.col('cid') == ASPIRIN['cid'])
        if hit.height:
            checks['mass_column'] = hit.row(0, named=True)
            assert hit['formula'][0] == ASPIRIN['formula'] and abs(hit['mono'][0]-ASPIRIN['mono']) < 2e-3, f'CID-Mass column layout changed: {hit.row(0)}'
        dropped['mass_cid_ge_max'] = dropped.get('mass_cid_ge_max', 0)+int((df['cid'] >= MAXCID).sum())
        df = df.filter(pl.col('cid') < MAXCID)
        ok = (pl.col('formula').str.contains(r'C([^adeflmnorsu]|$)') & ~pl.col('formula').str.contains(r'[+\-]\d*$') & ~pl.col('formula').str.contains(r'\.')
              & (pl.col('mono') >= 50) & (pl.col('mono') <= 2000))
        c = df['cid'].to_numpy(); mass[c] = df['mono'].to_numpy().astype(np.float32)
        keep[df.filter(ok)['cid'].to_numpy()] = True
    assert 'mass_column' in checks, 'aspirin not seen in CID-Mass'
    assert dropped['mass_cid_ge_max'] == 0, f'raise MAXCID: {dropped}'
    log(stage='mass', kept=int(keep.sum()))
    # 2. InChIKey connectivity block (column 2 = InChIKey, column 1 = InChI)
    ik = np.zeros(MAXCID, 'S14')
    for df in stream_tsv('CID-InChI-Key.gz', 3, [(0, 'cid'), (2, 'key')], log, limit=a.limit):
        df = df.with_columns(pl.col('cid').cast(pl.Int64, strict=False)).drop_nulls().filter(pl.col('cid') < MAXCID)
        hit = df.filter(pl.col('cid') == ASPIRIN['cid'])
        if hit.height:
            checks['inchikey_column'] = hit['key'][0]; assert hit['key'][0][:14] == ASPIRIN['ik14'], f'CID-InChI-Key layout changed: {hit.row(0)}'
        df = df.filter(pl.Series(keep[df['cid'].to_numpy()]))
        ik[df['cid'].to_numpy()] = np.array(df['key'].str.slice(0, 14).to_list(), 'S14')
    keep &= ik != b''; log(stage='inchikey', kept=int(keep.sum()))
    # 3. documentation counts; column 2 = link type (SID: 1 = standardized deposited form; PMID: 1 = depositor-provided)
    cnt = {k: np.zeros(MAXCID, np.uint32) for k in ('sid_all', 'sid_t1', 'pmid_all', 'pmid_t1')}
    for name, tag in (('CID-SID.gz', 'sid'), ('CID-PMID.gz', 'pmid')):
        types, top = {}, 0
        for df in stream_tsv(name, 3, [(0, 'cid'), (2, 'type')], log, limit=a.limit):
            df = df.with_columns(pl.col('cid').cast(pl.Int64, strict=False)).drop_nulls('cid').filter(pl.col('cid') < MAXCID)
            top = max(top, int(df['cid'].max() or 0))
            for t, n in df['type'].value_counts().iter_rows():
                types[str(t)] = types.get(str(t), 0)+n
            counts_into(cnt[f'{tag}_all'], df['cid'].to_numpy()); counts_into(cnt[f'{tag}_t1'], df.filter(pl.col('type') == '1')['cid'].to_numpy())
        checks[f'{tag}_link_types'] = types; checks[f'aspirin_{tag}'] = {'all': int(cnt[f'{tag}_all'][ASPIRIN['cid']]), 't1': int(cnt[f'{tag}_t1'][ASPIRIN['cid']])}
        assert sum(types.values()) > 0, f'no {tag} links parsed'
        # a smoke run may stop before CID 2244 (early CIDs carry ~3,400 SIDs each; CID-PMID is not CID-sorted), so assert on full runs
        if not a.limit or (tag == 'sid' and top > ASPIRIN['cid']):
            assert checks[f'aspirin_{tag}']['all'] > 0, f'no {tag} links for aspirin: layout changed?'
    # 4. group by connectivity block; representative = most SIDs (ties: lowest CID)
    #    memory plan (owner 21-11): free each 260M-slot array as soon as it is consumed; native bytes->string cast (no 100M-item list)
    cids = np.flatnonzero(keep); del keep; keys = ik[cids]; del ik
    order = np.lexsort((cids, -cnt['sid_all'][cids].astype(np.int64), keys)); cids, keys = cids[order], keys[order]; del order
    first = np.r_[True, keys[1:] != keys[:-1]] if len(keys) else np.zeros(0, bool)
    gid = np.cumsum(first)-1; ng = int(gid[-1])+1 if len(gid) else 0; rep = cids[first]
    cols = {'cid': rep.astype(np.int64), 'ik14': pl.Series('ik14', keys[first]).cast(pl.String), 'mono_mass': mass[rep].astype(np.float64),
            'n_cids': np.bincount(gid, minlength=ng).astype(np.int32)}
    del keys, mass
    for k in list(cnt):
        arr = cnt.pop(k)
        cols[f'l{k}_grp'] = np.log1p(np.bincount(gid, weights=arr[cids], minlength=ng)).astype(np.float32)
        cols[f'l{k}_rep'] = np.log1p(arr[rep].astype(np.float64)).astype(np.float32); del arr
    ncomp = len(cids); del cids, gid, first
    grp = pl.DataFrame(cols).with_columns(pop=pl.col('lsid_all_grp')+pl.col('lpmid_all_grp')); del cols
    rep_mask = np.zeros(MAXCID, bool); rep_mask[rep] = True
    log(stage='grouped', compounds=ncomp, connectivity_groups=ng)
    # 5. SMILES of the representatives, joined per streamed chunk (CID-sorted) and spilled per 50 Da bin to keep memory flat;
    #    strip only stereo marks (@ / \\); bracket H counts stay (removing them would create radicals)
    grp = grp.sort('cid'); gcid = grp['cid'].to_numpy(); tmp = a.out/'_tmp'; tmp.mkdir(exist_ok=True); nchunk = 0
    for df in stream_tsv('CID-SMILES.gz', 2, [(0, 'cid'), (1, 'smiles')], log, limit=a.limit):
        df = df.with_columns(pl.col('cid').cast(pl.Int64, strict=False)).drop_nulls().filter(pl.col('cid') < MAXCID)
        hit = df.filter(pl.col('cid') == ASPIRIN['cid'])
        if hit.height:
            checks['smiles_column'] = hit['smiles'][0]; assert hit['smiles'][0].replace('@', '') .startswith('CC(=O)O'), f'CID-SMILES layout changed: {hit.row(0)}'
        df = df.filter(pl.Series(rep_mask[df['cid'].to_numpy()])).with_columns(pl.col('smiles').str.replace_all(r'[@/\\\\]', ''))
        if not df.height:
            continue
        lo, hi = np.searchsorted(gcid, [df['cid'].min(), df['cid'].max()+1])
        part = grp.slice(int(lo), int(hi-lo)).join(df, on='cid', how='inner').with_columns(bin=(pl.col('mono_mass')//50*50).cast(pl.Int32))
        for (b,), sub in part.partition_by('bin', as_dict=True).items():
            sub.drop('bin').write_parquet(tmp/f'b{b:04d}_{nchunk:05d}.parquet')
        nchunk += 1
    shards, nrows = [], 0
    for lo in range(0, 2000, 50):
        files = sorted(tmp.glob(f'b{lo:04d}_*.parquet'))
        if not files:
            continue
        part = pl.read_parquet(files).sort('mono_mass'); f = f'pubchem_own_{lo:04d}.parquet'; part.write_parquet(a.out/f, compression='zstd')
        shards.append({'file': f, 'rows': part.height, 'from': lo, 'sha256': hashlib.sha256((a.out/f).read_bytes()).hexdigest()}); nrows += part.height
        for x in files:
            x.unlink()
    tmp.rmdir()
    log(stage='layer', rows=nrows, groups_without_smiles=grp.height-nrows)
    # 6. own prior for our candidate catalogue: join on the standard InChIKey14 of each catalogue SMILES, key by the official metric key
    cat_rows = 0
    if a.assets:
        from rdkit import Chem, RDLogger, rdBase
        from rdkit.Chem.MolStandardize import rdMolStandardize
        RDLogger.DisableLog('rdApp.*'); checks['rdkit'] = rdBase.rdkitVersion
        cat = pl.concat([pl.read_parquet(a.assets/n, columns=['smiles']).with_columns(pl.lit(n.split('_')[0]).alias('src'))
                         for n in ('training_candidate_catalog.parquet', 'coconut_catalog.parquet')])
        cat = cat.group_by('smiles').agg((pl.col('src') == 'coconut').any().alias('np'), (pl.col('src') == 'training').any().alias('train_struct'))
        cp = a.assets/'canonical_candidates.parquet'   # optional memo of the official key; recomputed with RDKit when absent
        canon = (pl.read_parquet(cp, columns=['smiles', 'metric_key']).unique('smiles') if cp.exists()
                 else pl.DataFrame(schema={'smiles': pl.String, 'metric_key': pl.String}))
        cat = cat.join(canon, on='smiles', how='left'); te = rdMolStandardize.TautomerEnumerator(); std, miss = [], 0
        for s, mk in cat.select('smiles', 'metric_key').iter_rows():
            m = Chem.MolFromSmiles(s)
            if m is None:
                std.append((None, mk)); continue
            k = Chem.MolToInchiKey(m)[:14] or None
            if mk is None:
                miss += 1; Chem.RemoveStereochemistry(m)
                try:
                    mk = Chem.MolToInchiKey(te.Canonicalize(m))[:14]
                except Exception:
                    mk = None
            std.append((k, mk))
        cat = cat.with_columns(pl.Series('std_ik14', [x[0] for x in std], pl.String), pl.Series('inchikey14', [x[1] for x in std], pl.String))
        pc = grp.drop('mono_mass', 'n_cids').rename({'ik14': 'std_ik14', 'cid': 'pubchem_cid'})
        tab = cat.join(pc, on='std_ik14', how='left').with_columns(in_pubchem=pl.col('pubchem_cid').is_not_null())
        fill = [c for c in tab.columns if c.startswith('l') and c.endswith(('_grp', '_rep'))]+['pop']
        tab = tab.with_columns([pl.col(c).fill_null(0.) for c in fill])
        if a.library_keys:
            lk = (pl.read_parquet(a.library_keys) if a.library_keys.suffix == '.parquet' else pl.read_csv(a.library_keys))
            kc = 'metric_key' if 'metric_key' in lk.columns else 'inchikey14'
            tab = tab.with_columns(spec=pl.col('inchikey14').is_in(lk[kc].drop_nulls().unique()))
        tab = tab.drop_nulls('inchikey14')
        tab.write_parquet(a.out/'own_pool_popularity.parquet', compression='zstd')
        agg = tab.group_by('inchikey14').agg(pl.col('pop').max(), pl.col('np').any(), *( [pl.col('spec').any()] if 'spec' in tab.columns else []))
        agg.sort('inchikey14').write_csv(a.out/'own_pool_popularity.csv')
        cat_rows = tab.height
        checks['catalogue'] = {'structures': cat.height, 'keys': agg.height, 'metric_key_recomputed': miss,
                               'in_pubchem_share': round(float(tab['in_pubchem'].mean()), 4)}
    man = {'source': BASE, 'licence': 'PubChem: public domain (NCBI); COCONUT CC0; competition data per rules', 'retrieved_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
           'rules': 'neutral (no trailing charge), single component (no "."), contains carbon, mono mass 50-2000 Da; grouped by InChIKey '
                    'connectivity block; representative = most SIDs then lowest CID; SMILES stereo marks stripped; pop = ln(1+sum SID)+ln(1+sum PMID) over the group',
           'pop_variants': 'l{sid,pmid}_{all,t1}_{grp,rep}', 'checks': checks, 'connectivity_groups': ng, 'layer_rows': nrows,
           'catalogue_prior_rows': cat_rows, 'shards': shards, 'smoke_limit': a.limit, 'pandas_imported': 'pandas' in sys.modules,
           'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'seconds': round(time.monotonic()-t0)}
    (a.out/'pubchem_own_manifest.json').write_text(json.dumps(man, indent=1, default=str)); log(stage='done', **{k: v for k, v in man.items() if k != 'shards'})


if __name__ == '__main__':
    sys.exit(main())
