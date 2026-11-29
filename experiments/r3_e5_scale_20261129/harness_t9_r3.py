"""T9 harness on the R3 cohorts (Claude, 29-11): harness_t9_fresh.build_groups with the R3 manifest (CASMI_R3_MANIFEST) instead of the
fresh DEV-1000. One query library per identity; every spectrum of (identity, query library) leaves the reference library. Split label R3
for all cohorts (the cohort is joined back from the manifest by key), subset NP, so harness_t9.main filters with --t9-split R3.
class1 is built when the identity has spectra in another library (harness_v4 rule), so the TRAIN panels carry all three classes.
Use with the FPNet v7 directory: every R3 identity is inside its exclusion list (harness_t9 asserts this)."""
from __future__ import annotations
import os
import sys
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import harness_t9 as H
from harness import h

MANIFEST = os.environ['CASMI_R3_MANIFEST']


def build_groups(a, log=lambda **_: None):
    selected = pl.read_parquet(MANIFEST).sort('key')
    assert set(selected['cohort'].to_list()) <= {'R3TRAIN', 'R3DEV', 'R3HOLD'} and selected['key'].n_unique() == selected.height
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
    allowed = set(test['adduct'].drop_nulls().unique().to_list())
    per_mol = np.sort(test.group_by('molecule_id').len()['len'].to_numpy())
    qlib = dict(selected.select('key', 'query_lib').iter_rows()); c1 = dict(selected.select('key', 'class1_ok').iter_rows())
    keys = set(qlib)
    qrows = meta.filter(pl.col('inchikey14').is_in(list(keys)) & pl.col('adduct').is_in(list(allowed)))
    by_pair = qrows.partition_by(['inchikey14', 'ingest_lib'], as_dict=True)
    groups = []
    for key, library in sorted(qlib.items()):
        g = by_pair.get((key, library))
        if g is None or not g.height:
            continue
        rng = np.random.default_rng(h(f'{key}|0|r3-v1') % 2**32)
        n = int(min(g.height, rng.choice(per_mol)))
        ids = sorted(rng.choice(g['row_id'].to_numpy(), n, replace=False).tolist())
        groups.append({'mid': f'NP_{key}_0', 'subset': 'NP', 'split': 'R3', 'key': key, 'draw': 0, 'rows': ids,
                       'smiles': g['normalized_smiles'][0], 'formula': g['molecular_formula'][0], 'class1_ok': bool(c1[key])})
    groups.sort(key=lambda x: h(x['mid']))
    log(stage='r3_panel', groups=len(groups), class1_ok=sum(g['class1_ok'] for g in groups))
    return {'meta': meta, 'groups': groups, 'evaluated': keys, 'has_ce': has_ce, 'cols': cols,
            'exclude_pairs': {(key, library) for key, library in qlib.items()}}


if __name__ == '__main__':
    H.PROTOCOL = build_groups
    sys.exit(H.main())
