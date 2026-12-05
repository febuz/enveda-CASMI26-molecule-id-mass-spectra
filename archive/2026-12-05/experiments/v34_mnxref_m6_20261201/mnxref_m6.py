"""M6: KEGG / MetaCyc membership and reaction degree per InChIKey14, from MetaNetX MNXref 4.5 (CC BY 4.0) only
(Claude, 01-12; owner: "MetaCyc en KEGG erbij"; issue #15/#19).
KEGG and MetaCyc themselves need a paid/commercial licence (and fail competition rule 2.6 'no cost to other participants'), so no KEGG or
MetaCyc content is used: only MNXref's own cross-reference table (which compounds carry a KEGG or MetaCyc identifier) and MNXref reactions.
Score (fixed before any evaluation, by analogy with BIO5 M2):
    raw6 = tanh(0.25*log1p(n_reac) + 0.30*kegg + 0.30*metacyc);  conf6 = 0.85 if (kegg or metacyc) else 0.55
    hub (n_reac >= 1000): raw6 = 0.10, conf6 = 0.15;   m6 = raw6 * conf6;   rows kept only if kegg or metacyc or n_reac > 0
Inputs are sha256-pinned; downloads use url + checksum (generator-notebook rule). Polars only, no RDKit, no pandas.
Usage: python3 mnxref_m6.py --src DIR [--download] --out m6_mnxref.parquet"""
from __future__ import annotations
import argparse, hashlib, json, math, re, urllib.request
from pathlib import Path
import polars as pl

BASE = 'https://www.metanetx.org/ftp/4.5/'
SHA = {'chem_prop.tsv': '8463f8ee94a1eaec6d6820a05bf09455675a9eb41ac72230dd0d85c9d6c800d2',
       'chem_xref.tsv': 'ba2451ffd9ba3342f8a64a966f8540d08ca82d9f70a28ee84a03aeb0bf6ed135',
       'reac_prop.tsv': '8582cc187d03ce127f8e914f8f298282ac9036f1448918117af044ac55b980db'}
KEGG = ('keggC', 'keggD', 'keggG', 'kegg.compound', 'kegg.drug', 'kegg.glycan')
META = ('metacycM', 'metacyc.compound')


def digest(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def fetch(src, download):
    for n, h in SHA.items():
        p = src/n
        for _ in range(6):
            if p.exists() and digest(p) == h:
                break
            if not download:
                raise SystemExit(f'{n} missing or hash mismatch')
            urllib.request.urlretrieve(BASE + n, p)
        assert digest(p) == h, f'MNXref hash mismatch: {n}'


def tsv(p, cols):
    return pl.read_csv(p, separator='\t', comment_prefix='#', has_header=False, new_columns=cols, quote_char=None, infer_schema=False)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--src', type=Path, required=True); ap.add_argument('--download', action='store_true')
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args(); a.src.mkdir(parents=True, exist_ok=True)
    fetch(a.src, a.download)
    prop = tsv(a.src/'chem_prop.tsv', ['ID', 'name', 'reference', 'formula', 'charge', 'mass', 'InChI', 'InChIKey', 'SMILES']).select('ID', 'InChIKey')
    prop = prop.filter(pl.col('InChIKey').str.len_chars() >= 14).with_columns(pl.col('InChIKey').str.slice(0, 14).alias('ik14'))
    xr = tsv(a.src/'chem_xref.tsv', ['source', 'ID', 'description']).with_columns(pl.col('source').str.split(':').list.first().alias('db'))
    mem = xr.group_by('ID').agg(pl.col('db').is_in(KEGG).any().alias('kegg'), pl.col('db').is_in(META).any().alias('metacyc'))
    eq = tsv(a.src/'reac_prop.tsv', ['rid', 'eq', 'reference', 'classifs', 'is_balanced', 'is_transport'])
    tok = re.compile(r'(\S+)@')
    cnt = {}
    for rid, e in eq.select('rid', 'eq').iter_rows():
        for m in set(tok.findall(e or '')):
            cnt[m] = cnt.get(m, 0) + 1
    deg = pl.DataFrame({'ID': list(cnt), 'n_reac': list(cnt.values())}, schema={'ID': pl.String, 'n_reac': pl.Int64})
    t = prop.join(mem, on='ID', how='left').join(deg, on='ID', how='left').with_columns(pl.col('kegg').fill_null(False), pl.col('metacyc').fill_null(False), pl.col('n_reac').fill_null(0))
    t = t.group_by('ik14').agg(pl.col('kegg').any(), pl.col('metacyc').any(), pl.col('n_reac').max()).filter(pl.col('kegg') | pl.col('metacyc') | (pl.col('n_reac') > 0))
    rows = []
    for ik, k, m, n in t.select('ik14', 'kegg', 'metacyc', 'n_reac').iter_rows():
        if n >= 1000:
            raw, conf = 0.10, 0.15
        else:
            raw, conf = math.tanh(0.25*math.log1p(n) + 0.30*k + 0.30*m), (0.85 if (k or m) else 0.55)
        rows.append((ik, bool(k), bool(m), int(n), raw*conf))
    out = pl.DataFrame(rows, schema={'ik14': pl.String, 'kegg': pl.Boolean, 'metacyc': pl.Boolean, 'n_reac': pl.Int64, 'm6': pl.Float64}, orient='row').sort('ik14')
    out.write_parquet(a.out)
    rep = {'what': __doc__.splitlines()[0], 'source': BASE, 'source_sha256': SHA, 'licence': 'MNXref CC BY 4.0 (metanetx.org/mnxdoc/mnxref.html)',
           'rows': out.height, 'kegg': int(out['kegg'].sum()), 'metacyc': int(out['metacyc'].sum()), 'with_reactions': int((out['n_reac'] > 0).sum()),
           'hubs': int((out['n_reac'] >= 1000).sum()), 'out_sha256': digest(a.out), 'pandas_imported': 'pandas' in __import__('sys').modules}
    a.out.with_suffix('.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
