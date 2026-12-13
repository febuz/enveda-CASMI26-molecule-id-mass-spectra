#!/usr/bin/env python3
"""Find every input file of a masked notebook tree that still contains identities of the hidden set H (12-12-2026, Claude 0440f7).

For each parquet, csv, json, jsonl, npz-free text file: the number of H molecules found by InChIKey14 (any string column) and by SMILES
(exact string against several spellings of the truth). Read only. Files outside `public` (sources that also exist for the real test: PubChem,
COCONUT, the expansion made from COCONUT parents) must show 0 hits."""
import argparse
import json
import re
import sys
from pathlib import Path

import polars as pl

KEY = re.compile(r'\b[A-Z]{14}\b')


def spellings(train, labels):
    """SMILES spellings of every H truth: the labels', train's own strings for those identities, and RDKit canonical forms."""
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    out = {}
    lab = pl.read_parquet(labels)
    byk = {}
    for m, s, k1, k2 in lab.select(['molecule_id', 'smiles_truth', 'metric_key', 'inchikey14_raw']).iter_rows():
        byk.setdefault(k1, m)
        byk.setdefault(k2, m)
        out[s] = m
    sch = pl.read_parquet_schema(train)
    kc = next(c for c in sch if 'inchikey14' in c.lower())
    sc = [c for c in sch if 'smiles' in c.lower()]
    t = pl.scan_parquet(train).select([kc, *sc]).filter(pl.col(kc).is_in(list(byk))).unique().collect()
    for k, *ss in t.iter_rows():
        for s in ss:
            if s:
                out[s] = byk[k]
    for s, m in list(out.items()):
        mol = Chem.MolFromSmiles(s)
        if mol is not None:
            out[Chem.MolToSmiles(mol)] = m
            out[Chem.MolToSmiles(mol, isomericSmiles=False)] = m
    return byk, out


def scan_parquet(p, byk, smi):
    s = pl.read_parquet_schema(p)
    n = pl.scan_parquet(p).select(pl.len()).collect().item()
    hits, cols = set(), {}
    for c, t in s.items():
        if t != pl.Utf8:
            continue
        v = pl.read_parquet(p, columns=[c])[c].drop_nulls().unique()
        h = {byk[x[:14]] for x in v.to_list() if len(x) in (14, 25, 27) and x[:14] in byk} | {smi[x] for x in v.to_list() if x in smi}
        if h:
            cols[c] = len(h)
            hits |= h
    return n, len(hits), cols


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--tree', required=True)
    ap.add_argument('--labels', required=True)
    ap.add_argument('--train', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    byk, smi = spellings(a.train, a.labels)
    print('identiteiten', len(set(byk.values())), 'sleutels', len(byk), 'SMILES-spellingen', len(smi), flush=True)
    res = []
    for p in sorted(Path(a.tree).rglob('*')):
        if not p.is_file() or p.suffix in ('.whl', '.pt', '.so', '.py', '.npz', '.npy', '.png', '.pkl', '.joblib'):
            continue
        rel = str(p.relative_to(a.tree))
        try:
            if p.suffix == '.parquet':
                n, h, cols = scan_parquet(p, byk, smi)
            else:
                txt = p.read_text(encoding='utf-8', errors='replace')
                n, cols = txt.count('\n'), {}
                h = len({byk[k] for k in KEY.findall(txt) if k in byk})
                if p.suffix in ('.csv', '.tsv', '.json', '.jsonl', '.smi', '.txt') and len(txt) < 400_000_000:
                    h = max(h, len({smi[t] for t in re.split(r'[,;\t\n" ]+', txt) if t in smi}))
        except Exception as e:
            res.append({'file': rel, 'error': str(e)[:120]})
            print('FOUT', rel, str(e)[:120], flush=True)
            continue
        if h:
            res.append({'file': rel, 'rows': n, 'h_molecules': h, 'columns': cols})
            print(f'{h:5d}  {n:>9d} rijen  {rel}  {cols}', flush=True)
    Path(a.out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    sys.exit(main())
