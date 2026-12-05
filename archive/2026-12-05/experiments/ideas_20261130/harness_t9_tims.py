"""TIMSDEV harness runner (Claude, 30-11; idea NOISE-1 + TIMSDEV). harness_t9 groups from a manifest (CASMI_TIMS_MANIFEST: key, query_lib,
class1_ok) with split label TIMS. Query spectra come from the identity's enveda-np-examples (timsTOF NP) rows, i.e. the test platform and
chemistry; every spectrum of (identity, query library) leaves the reference library, exactly as for FRESHDEV/R3.
Optional query-only purification (CASMI_PURIFY): 'pct1' drops query peaks below 1% of the spectrum's base peak (test spectra: 92.6% of peaks
are below 1%; public-library panels ~60%). The reference library is never filtered (production uses it as is)."""
from __future__ import annotations
import os
import sys
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import harness_t9 as H
from harness import h

MANIFEST = os.environ['CASMI_TIMS_MANIFEST']; MODE = os.environ.get('CASMI_PURIFY', 'none')


def purify_pct1(spectra):
    out = []
    for s in spectra:
        mz, it = list(s['ms2_mzs'] or []), list(s['ms2_normalized_intensities'] or [])
        if it:
            mx = max(it); keep = [i for i, v in enumerate(it) if v >= 0.01*mx]
            s = {**s, 'ms2_mzs': [mz[i] for i in keep], 'ms2_normalized_intensities': [it[i] for i in keep]}
        out.append(s)
    return out


def build_groups(a, log=lambda **_: None):
    sel = pl.read_parquet(MANIFEST).sort('key'); assert sel['key'].n_unique() == sel.height
    schema = pq.read_schema(a.train).names
    cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'molecular_formula', 'ionization_mode', 'adduct', 'precursor_mz']
    has_ce = 'collision_energy_ev' in schema
    if has_ce:
        cols.append('collision_energy_ev')
    meta = pl.read_parquet(a.train, columns=cols).with_row_index('row_id')
    meta = meta.with_columns(pl.col('ionization_mode').cast(pl.String).str.to_lowercase(), pl.col('row_id').cast(pl.Int64))
    if has_ce and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
    test = pl.read_parquet(a.test, columns=['molecule_id', 'adduct'])
    allowed = set(test['adduct'].drop_nulls().unique().to_list()); per_mol = np.sort(test.group_by('molecule_id').len()['len'].to_numpy())
    qlib = dict(sel.select('key', 'query_lib').iter_rows()); c1 = dict(sel.select('key', 'class1_ok').iter_rows())
    by_pair = meta.filter(pl.col('inchikey14').is_in(list(qlib)) & pl.col('adduct').is_in(list(allowed))).partition_by(['inchikey14', 'ingest_lib'], as_dict=True)
    groups = []
    for key, library in sorted(qlib.items()):
        g = by_pair.get((key, library))
        if g is None or not g.height:
            continue
        rng = np.random.default_rng(h(f'{key}|0|tims-v1') % 2**32); n = int(min(g.height, rng.choice(per_mol)))
        ids = sorted(rng.choice(g['row_id'].to_numpy(), n, replace=False).tolist())
        groups.append({'mid': f'NP_{key}_0', 'subset': 'NP', 'split': 'TIMS', 'key': key, 'draw': 0, 'rows': ids,
                       'smiles': g['normalized_smiles'][0], 'formula': g['molecular_formula'][0], 'class1_ok': bool(c1[key])})
    groups.sort(key=lambda x: h(x['mid'])); log(stage='tims_panel', groups=len(groups), purify=MODE)
    return {'meta': meta, 'groups': groups, 'evaluated': set(qlib), 'has_ce': has_ce, 'cols': cols, 'exclude_pairs': set(qlib.items())}


if __name__ == '__main__':
    H.PROTOCOL = build_groups
    if MODE == 'pct1':
        H.PURIFY = purify_pct1
    sys.exit(H.main())
