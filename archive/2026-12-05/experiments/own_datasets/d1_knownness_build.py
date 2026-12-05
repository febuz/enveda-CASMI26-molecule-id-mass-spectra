"""D1 PubChem knownness prior v2 - feature builder (Claude, 28/29-11). Own code; NCBI PubChem Compound/Extras (public domain),
downloaded by link (source_fetch / node2 download.sh), never uploaded as a raw-source dataset.

Per InChIKey14 (stereo-free connectivity block; all CIDs sharing it are aggregated):
  v1 signals : n_cids, lsid = ln(1+SID links), lpmid = ln(1+PMID links), pop_v1 = lsid + lpmid (our current prior's definition)
  v2 signals : lpatent = ln(1+patents), lsyn = ln(1+synonyms), cross-reference flags from synonyms (CAS, Wikidata Q-id, ChEBI, HMDB,
               KEGG, LIPID MAPS, ChEMBL, NSC, UNII, SureChEMBL, ZINC, DSSTox), n_trivial (letter-only names), has_mesh, n_mesh,
               year_first (earliest CID creation date), lchildren = ln(1+CIDs whose parent is this CID).
Target keys: --keys parquet with a column 'ik14' (prototype: FRESHDEV window candidates; production: the whole PubChem layer).
Streaming: pigz/gzip in 256 MB blocks, only rows whose CID belongs to a target key are kept. No pandas.
Usage: python3 d1_knownness_build.py --extras DIR --keys keys.parquet --out features.parquet"""
from __future__ import annotations
import argparse, io, json, re, shutil, subprocess, time
from pathlib import Path
import numpy as np
import polars as pl
T0 = time.monotonic(); MAXCID = 260_000_000
XREF = {'cas': r'^\d{2,7}-\d{2}-\d$', 'wikidata': r'^Q\d+$', 'chebi': r'^CHEBI:\d+', 'hmdb': r'^HMDB\d+', 'kegg': r'^C\d{5}$', 'lipidmaps': r'^LM[A-Z]{2}\d+',
        'chembl': r'^CHEMBL\d+', 'nsc': r'^NSC[- ]?\d+', 'unii': r'^UNII-', 'schembl': r'^SCHEMBL\d+', 'zinc': r'^ZINC\d+', 'dtxsid': r'^DTXSID\d+'}


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}, default=str), flush=True)


def blocks(path: Path, ncols: int, block=1 << 28):
    cmd = ['pigz', '-dc', str(path)] if shutil.which('pigz') and path.suffix == '.gz' else (['gzip', '-dc', str(path)] if path.suffix == '.gz' else ['cat', str(path)])
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); rest = b''
    while True:
        b = p.stdout.read(block)
        if not b:
            break
        b = rest + b; i = b.rfind(b'\n'); rest = b[i+1:]; b = b[:i+1]
        yield pl.read_csv(io.BytesIO(b), separator='\t', has_header=False, new_columns=[f'c{j}' for j in range(ncols)], quote_char=None,
                          truncate_ragged_lines=True, infer_schema=False).with_columns(pl.col('c0').cast(pl.Int64, strict=False)).drop_nulls('c0')
    if rest.strip():
        yield pl.read_csv(io.BytesIO(rest), separator='\t', has_header=False, new_columns=[f'c{j}' for j in range(ncols)], quote_char=None,
                          truncate_ragged_lines=True, infer_schema=False).with_columns(pl.col('c0').cast(pl.Int64, strict=False)).drop_nulls('c0')
    p.wait()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--extras', type=Path, required=True); ap.add_argument('--keys', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args(); E = a.extras
    keys = set(pl.read_parquet(a.keys)['ik14'].drop_nulls().unique().to_list()); log(stage='keys', n=len(keys))
    cache = a.out.with_suffix('.cidmap.parquet')   # fix 29-11: semi-join on a prebuilt key table (is_in(list) per block took 2.4 h) + cached map
    if cache.exists():
        cmap = pl.read_parquet(cache)
    else:
        kdf = pl.DataFrame({'ik14': sorted(keys)}); parts = []
        for df in blocks(E/'CID-InChI-Key.gz', 3):
            k = df.select(pl.col('c0').alias('cid'), pl.col('c2').str.slice(0, 14).alias('ik14')).join(kdf, on='ik14', how='semi')
            if k.height:
                parts.append(k)
        cmap = pl.concat(parts).unique('cid'); cmap.write_parquet(cache)
    cids = cmap['cid'].to_numpy(); log(stage='cid_map', cids=len(cids), keys_found=cmap['ik14'].n_unique())
    mask = np.zeros(MAXCID, bool); mask[cids[cids < MAXCID]] = True
    cnt = {k: np.zeros(MAXCID, np.uint32) for k in ('sid', 'pmid', 'patent', 'syn', 'trivial', 'children', 'mesh')}
    flg = {k: np.zeros(MAXCID, np.uint8) for k in XREF}; year = np.full(MAXCID, 9999, np.uint16)
    def keep(df):
        c = df['c0'].to_numpy(); m = (c < MAXCID) & mask[np.minimum(c, MAXCID-1)]; return df.filter(pl.Series(m)), c[m]
    for name, tag in (('CID-SID.gz', 'sid'), ('CID-PMID.gz', 'pmid'), ('CID-Patent.gz', 'patent')):
        if not (E/name).exists():
            log(stage='missing', file=name); continue
        for df in blocks(E/name, 2 if tag == 'patent' else 3):
            _, c = keep(df); np.add.at(cnt[tag], c, 1)
        log(stage='counted', file=name, nonzero=int((cnt[tag][cids] > 0).sum()))
    for df in blocks(E/'CID-Synonym-filtered.gz', 2):
        d, c = keep(df)
        if not len(c):
            continue
        np.add.at(cnt['syn'], c, 1); s = d['c1']
        triv = s.str.contains(r'^[A-Za-z][A-Za-z \-]{3,29}$').fill_null(False).to_numpy(); np.add.at(cnt['trivial'], c[triv], 1)
        for k, rx in XREF.items():
            hit = s.str.contains(rx).fill_null(False).to_numpy()
            flg[k][c[hit]] = 1
    log(stage='synonyms', with_syn=int((cnt['syn'][cids] > 0).sum()))
    for df in blocks(E/'CID-MeSH', 2):   # fix 29-11: first rows have 2 columns; extra terms are truncated (only the per-CID line count is used)
        _, c = keep(df); np.add.at(cnt['mesh'], c, 1)
    for df in blocks(E/'CID-Date.gz', 2):
        d, c = keep(df)
        y = d['c1'].str.slice(0, 4).cast(pl.Int32, strict=False).fill_null(9999).to_numpy().astype(np.uint16); np.minimum.at(year, c, y)
    for df in blocks(E/'CID-Parent.gz', 2):
        par = df['c1'].cast(pl.Int64, strict=False).fill_null(-1).to_numpy(); ch = df['c0'].to_numpy(); ok = (par >= 0) & (par < MAXCID) & (par != ch)
        par = par[ok]; m = mask[par]; np.add.at(cnt['children'], par[m], 1)
    log(stage='mesh_date_parent_done')
    c = cmap['cid'].to_numpy()
    f = cmap.with_columns([pl.Series(k, cnt[k][c].astype(np.int64)) for k in cnt] + [pl.Series('x_'+k, flg[k][c].astype(np.int8)) for k in flg] + [pl.Series('year', year[c].astype(np.int32))])
    agg = f.group_by('ik14').agg([pl.len().alias('n_cids')] + [pl.col(k).sum() for k in cnt] + [pl.col('x_'+k).max() for k in flg] + [pl.col('year').min()])
    agg = agg.with_columns([pl.col(k).log1p().alias('l'+k) for k in ('sid', 'pmid', 'patent', 'syn', 'children')] + [pl.col('year').replace(9999, None).alias('year_first'),
                            (pl.col('mesh') > 0).cast(pl.Int8).alias('has_mesh'), pl.col('trivial').log1p().alias('ltrivial')])
    agg = agg.with_columns((pl.col('lsid') + pl.col('lpmid')).alias('pop_v1'))
    a.out.parent.mkdir(parents=True, exist_ok=True); agg.write_parquet(a.out)
    log(stage='done', keys=agg.height, coverage=round(agg.height/max(len(keys), 1), 4), cols=agg.columns)


if __name__ == '__main__':
    main()
