"""Harness v4: natural-product protocol with a fresh, unused holdout (replaces the domain-mismatched v3 panels).

Why: the organisers state that enveda-180 is synthetic drug-like chemistry, "a different region of chemical
space from the test molecules", so v3 pools S1b/S2 (enveda-180) are dev-only evidence (selection_guard.py).
Pools:
  NP  identities with spectra in public libraries (riken, gnps, massbank, mona, msdial, spectraverse, masaryk)
      whose InChIKey14 is in COCONUT (natural products); hash split DEV 15% / HOLDOUT 15% / TRAIN 70%.
      Query = 1..n spectra (test spectra-per-molecule distribution, test adducts) from ONE public library;
      all spectra of (identity, query library) are removed from the reference library (no self-matches);
      class 1 only if the identity has spectra in another library.
  S1  enveda-np-examples (timsTOF, the test platform; already observed in v2/v3) in DEV only, for continuity.
Excluded: frozen-ranker dev/audit identities and every v3 harness identity (S1b/S2 pools).
The panel computation itself is harness_v3.main (same features incl. entropy, fragment v2, repetition v3).
"""
from pathlib import Path
import json, sys, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import harness_v3 as H
from harness import h, ENVEDA

PUBLIC = ('riken', 'gnps', 'massbank', 'mona', 'msdial', 'spectraverse', 'masaryk')
CAPS = {'DEV': 300, 'HOLDOUT': 300, 'TRAIN': 1200}


def split_v4(k):
    r = h(k+'np-v4') % 100
    return 'DEV' if r < 15 else 'HOLDOUT' if r < 30 else 'TRAIN'


def build_groups_np(a, log=lambda **k: None):
    schema = pq.read_schema(a.train).names
    cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'molecular_formula', 'ionization_mode', 'adduct', 'precursor_mz']
    has_ce = 'collision_energy_ev' in schema; cols += ['collision_energy_ev'] if has_ce else []
    meta = pl.read_parquet(a.train, columns=cols).with_row_index('row_id')
    meta = meta.with_columns(pl.col('ionization_mode').cast(pl.String).str.to_lowercase(), pl.col('row_id').cast(pl.Int64))
    if has_ce and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
    test = pl.read_parquet(a.test, columns=['molecule_id', 'adduct'])
    allowed = set(test['adduct'].drop_nulls().unique().to_list()); per_mol = np.sort(test.group_by('molecule_id').len()['len'].to_numpy()); del test
    excluded = set(pl.read_parquet(a.validation_manifest, columns=['inchikey14'])['inchikey14'].to_list()) | set(json.loads(a.audit_keys_json))
    coconut = set(pl.read_parquet(Path(a.assets)/'coconut_catalog.parquet', columns=['raw_key'])['raw_key'].to_list())
    libs = meta.group_by('inchikey14').agg(pl.col('ingest_lib').unique().alias('libs'))
    s1 = sorted(k for k, l in libs.iter_rows() if 'enveda-np-examples' in l and k not in excluded)
    v3_ids = {k for k, l in libs.iter_rows() if 'enveda-180' in l}          # every possible v3 S1b/S2 identity
    np_ids = sorted(k for k, l in libs.iter_rows() if k in coconut and k not in excluded and k not in v3_ids
                    and k not in set(s1) and any(x in PUBLIC for x in l))
    del libs
    # query library per identity: the public library with most allowed-adduct spectra (ties: PUBLIC order)
    cand = (meta.filter(pl.col('inchikey14').is_in(np_ids) & pl.col('ingest_lib').is_in(list(PUBLIC)) & pl.col('adduct').is_in(list(allowed)))
                .group_by(['inchikey14', 'ingest_lib']).len())
    order = {lib: i for i, lib in enumerate(PUBLIC)}
    best = {}
    for k, lib, n in cand.iter_rows():
        if k not in best or (n, -order[lib]) > (best[k][1], -order[best[k][0]]):
            best[k] = (lib, n)
    any_lib = dict(meta.filter(pl.col('inchikey14').is_in(list(best))).group_by('inchikey14').agg(pl.col('ingest_lib').unique()).iter_rows())
    chosen = []
    by = {}
    for k in sorted(best, key=lambda k: h(k+'order-v4')):
        by.setdefault(split_v4(k), []).append(k)
    for split, ks in by.items():
        if (a.part == 'eval') == (split in ('DEV', 'HOLDOUT')):
            chosen += [(k, 'NP', split) for k in ks[:CAPS[split]]]
    if a.part == 'eval':
        chosen += [(k, 'S1', 'DEV') for k in s1]
    qlib = {k: (best[k][0] if sub == 'NP' else 'enveda-np-examples') for k, sub, _ in chosen}
    qrows = meta.filter(pl.col('inchikey14').is_in([k for k, _, _ in chosen]) & pl.col('adduct').is_in(list(allowed)))
    parts = {}
    for (k, lib), g in qrows.partition_by(['inchikey14', 'ingest_lib'], as_dict=True).items():
        if qlib.get(k) == lib:
            parts[k] = g.sort('row_id')
    groups = []
    for k, subset, split in chosen:
        g = parts.get(k)
        if g is None or not g.height:
            continue
        other = [x for x in any_lib.get(k, []) if x != qlib[k]] if subset == 'NP' else [x for x in any_lib.get(k, []) if x not in ENVEDA]
        for d in range(2 if subset == 'S1' else 1):
            rng = np.random.default_rng(h(f'{k}|{d}|v4') % 2**32); n = int(min(g.height, rng.choice(per_mol)))
            n = int(getattr(a, 'n_override', {}).get(f'{subset}_{k}_{d}', n))
            ids = sorted(rng.choice(g['row_id'].to_numpy(), n, replace=False).tolist())
            groups.append({'mid': f'{subset}_{k}_{d}', 'subset': subset, 'split': split, 'key': k, 'draw': d, 'rows': ids,
                           'smiles': g['normalized_smiles'][0], 'formula': g['molecular_formula'][0], 'qlib': qlib[k],
                           'class1_ok': bool(other)})
    groups.sort(key=lambda x: h(x['mid']))
    evaluated = {k for k, _, _ in chosen}
    pairs = {(k, qlib[k]) for k in evaluated}
    log(stage='pools_v4', np_pool=len(np_ids), with_query_lib=len(best), s1=len(s1), chosen=len(chosen), groups=len(groups),
        by_split={f'{s}/{sp}': sum(1 for _, s2, sp2 in chosen if s2 == s and sp2 == sp) for s in ('NP', 'S1') for sp in ('DEV', 'HOLDOUT', 'TRAIN')},
        class1_ok=sum(g['class1_ok'] for g in groups), query_libs={lib: sum(1 for k in evaluated if qlib[k] == lib) for lib in set(qlib.values())})
    return {'meta': meta, 'groups': groups, 'evaluated': evaluated, 'has_ce': has_ce, 'cols': cols, 'exclude_pairs': pairs}


if __name__ == '__main__':
    H.PROTOCOL = build_groups_np
    sys.exit(H.main())
