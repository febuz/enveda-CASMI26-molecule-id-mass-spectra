"""T9 harness on the fresh NP DEV-1000 cohort (Claude, 26-11; AUDIT 'Pre-registration: fresh confirmation cohort').

Groups exactly as harness_confirm200.build_groups (Codex's frozen fresh_np_manifest; one query library per identity, spectra of that
(identity, library) pair excluded from the reference library), but for cohort DEV (never scored by any panel; CONFIRM-200 stays sealed).
Split label FRESHDEV, subset NP, so harness_t9.main can filter it with --t9-split FRESHDEV. Use with the fold-safe v5 FPNet (the DEV-1000
identities are inside its exclusions; the v4 bundle saw them).
"""
from __future__ import annotations
import os
import sys
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import harness_t9 as H
from harness import h

MANIFEST = os.environ['CASMI_FRESH_MANIFEST']


def build_groups(a, log=lambda **_: None):
    manifest = pl.read_parquet(MANIFEST)
    assert set(manifest['cohort'].to_list()) == {'DEV', 'CONFIRM'}
    selected = manifest.filter(pl.col('cohort') == 'DEV').sort('key')
    assert selected.height == 1000
    assert not set(selected['key'].to_list()) & set(manifest.filter(pl.col('cohort') == 'CONFIRM')['key'].to_list())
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
    qlib = dict(selected.select('key', 'query_lib').iter_rows())
    keys = set(qlib)
    qrows = meta.filter(pl.col('inchikey14').is_in(list(keys)) & pl.col('adduct').is_in(list(allowed)))
    by_pair = qrows.partition_by(['inchikey14', 'ingest_lib'], as_dict=True)
    groups = []
    for key, library in sorted(qlib.items()):
        g = by_pair.get((key, library))
        if g is None or not g.height:
            continue
        rng = np.random.default_rng(h(f'{key}|0|fresh-np-v1') % 2**32)
        n = int(min(g.height, rng.choice(per_mol)))
        ids = sorted(rng.choice(g['row_id'].to_numpy(), n, replace=False).tolist())
        groups.append({'mid': f'NP_{key}_0', 'subset': 'NP', 'split': 'FRESHDEV', 'key': key, 'draw': 0, 'rows': ids,
                       'smiles': g['normalized_smiles'][0], 'formula': g['molecular_formula'][0]})
    groups.sort(key=lambda x: h(x['mid']))
    log(stage='fresh_dev_panel', groups=len(groups))
    return {'meta': meta, 'groups': groups, 'evaluated': keys, 'has_ce': has_ce, 'cols': cols,
            'exclude_pairs': {(key, library) for key, library in qlib.items()}}


if __name__ == '__main__':
    H.PROTOCOL = build_groups
    sys.exit(H.main())
