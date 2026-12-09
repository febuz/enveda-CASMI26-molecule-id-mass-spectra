"""Per-view truth table for the recall analysis (Claude, 8 December 2026). No pandas.

For every view of the e5full panels (r3 cohorts R3TRAIN/R3DEV and FRESHDEV) it records what is needed to explain why the
true structure is or is not in the candidate pool:
* pool facts from the panels: in_pool, truth_rank (panel `baseline`, ordinal), truth_channel, pool size and channel counts;
* spectrum facts from train.parquet (the view's exact rows): adducts, instruments, |precursor_error_ppm| min/median/max;
* truth facts: SMILES, formula, monoisotopic mass (RDKit);
* source facts:
  * in_own_pool: the key is in own_pool_popularity.csv (the prior's key universe);
  * in_pubchem_own: the key is in the own PubChem index;
  * pubchem_own_window_10ppm: how many own-PubChem records lie within ±10 ppm of the truth mass.
* pipeline facts: see augment_s2s_pipeline_facts.py (view_truths_v2.parquet).
Usage: python3 make_s2s_view_truths.py E5FULL_DIR R3_PANELS_ROOT S1V7_PANELS_ROOT TRAIN_PARQUET POP_CSV PUBCHEM_OWN_DIR OUT_PARQUET
"""
import glob, json, sys, time
from pathlib import Path

import numpy as np
import polars as pl

E5, R3P, S1P, TRAIN, POPCSV, PCDIR, OUT = (Path(x) for x in sys.argv[1:8])
T0 = time.monotonic()
log = lambda **k: print(json.dumps({'t': round(time.monotonic() - T0, 1), **k}), flush=True)

exp = (pl.col('parent_pop') > 0) | (((pl.col('pop_e1') + 1.0).abs() < 1e-9) & (pl.col('parent_pop') == 0))
pc = ~exp & ((pl.col('pop_e1') - pl.col('pop')).abs() > 1e-6)
c3t = (pl.col('cls') == 'class3') & (pl.col('label') > 0)
via_exp = c3t & ((pl.col('pop_e1') - (pl.col('truth_parent_pop') - 1.0)).abs() < 1e-6)
channel = (pl.when(via_exp).then(pl.lit('expansion')).when(c3t).then(pl.lit('pubchem'))
           .when(exp).then(pl.lit('expansion')).when(pc).then(pl.lit('pubchem')).otherwise(pl.lit('catalogue')))
files = sorted(E5.glob('r3_p0[0-7].parquet')) + sorted(E5.glob('FRESHDEV_panels_FRESHDEV_p[0-1].parquet'))
assert len(files) == 10
cols = ['_group', 'mid', 'key', 'cls', 'cohort', 'label', 'baseline', 'pop', 'pop_e1', 'parent_pop', 'truth_parent_pop',
        'truth_pc_rank', 'n_spectra']
V = []
for f in files:
    d = (pl.read_parquet(f, columns=cols).with_columns(channel.alias('channel'))
         .with_columns(pl.col('baseline').rank('ordinal', descending=True).over('_group').cast(pl.Int32).alias('rank')))
    V.append(d.group_by('_group', maintain_order=True).agg(
        pl.col('mid').first(), pl.col('key').first(), pl.col('cls').first(), pl.col('cohort').first(), pl.col('n_spectra').first(),
        pl.len().alias('pool'), (pl.col('label') > 0).any().alias('in_pool'),
        pl.col('rank').filter(pl.col('label') > 0).min().alias('truth_rank'),
        pl.col('channel').filter(pl.col('label') > 0).first().alias('truth_channel'),
        pl.col('truth_pc_rank').first(),
        *[(pl.col('channel') == ch).sum().alias('n_' + ch) for ch in ('catalogue', 'pubchem', 'expansion')])
        .with_columns((pl.lit(f.stem + '_') + pl.col('_group').cast(pl.Utf8)).alias('qgroup'), pl.lit(f.stem).alias('file')))
V = pl.concat(V, how='vertical_relaxed')
log(stage='views', n=V.height, cohorts=dict(V.group_by('cohort').len().sort('cohort').iter_rows()))

mids = set(V['mid'].to_list()); gmap = {}
for g in glob.glob(str(R3P / 'p*' / 'groups_*.parquet')) + glob.glob(str(S1P / 'panels_FRESHDEV_p*' / 'groups_*.parquet')):
    for m, rows in pl.read_parquet(g, columns=['mid', 'rows']).filter(pl.col('mid').is_in(sorted(mids))).iter_rows():
        gmap.setdefault(m, [int(x) for x in rows])
log(stage='group_rows', found=len(gmap), missing=len(mids - set(gmap)))
rows = sorted({x for r in gmap.values() for x in r})
S = (pl.scan_parquet(TRAIN).with_row_index('row').filter(pl.col('row').is_in(rows))
     .select('row', 'inchikey14', 'adduct', 'instrument_type', 'precursor_error_ppm').collect())
R = pl.DataFrame({'mid': [m for m, rr in gmap.items() for _ in rr], 'row': [x for rr in gmap.values() for x in rr]},
                 schema={'mid': pl.String, 'row': pl.UInt32})
R = R.join(S.with_columns(pl.col('row').cast(pl.UInt32)), on='row', how='left')
SV = R.group_by('mid').agg(pl.col('adduct').drop_nulls().unique().sort().str.join('|').alias('adducts'),
                           pl.col('instrument_type').drop_nulls().unique().sort().str.join('|').alias('instruments'),
                           pl.col('precursor_error_ppm').abs().min().alias('ppm_abs_min'),
                           pl.col('precursor_error_ppm').abs().median().alias('ppm_abs_median'),
                           pl.col('precursor_error_ppm').abs().max().alias('ppm_abs_max'),
                           pl.len().alias('spectra_rows'), pl.col('inchikey14').n_unique().alias('row_keys'))
V = V.join(SV, on='mid', how='left')
log(stage='spectra', rows=S.height)

keys = sorted(set(V['key'].to_list()))
T = (pl.scan_parquet(TRAIN).select('inchikey14', 'normalized_smiles', 'molecular_formula').filter(pl.col('inchikey14').is_in(keys))
     .group_by('inchikey14').agg(pl.col('normalized_smiles').drop_nulls().first(), pl.col('molecular_formula').drop_nulls().first())
     .collect())
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors
RDLogger.DisableLog('rdApp.*')
mm = {}
for k, s in T.select('inchikey14', 'normalized_smiles').iter_rows():
    m = Chem.MolFromSmiles(s) if s else None
    mm[k] = float(Descriptors.ExactMolWt(m)) if m is not None else None
T = T.with_columns(pl.col('inchikey14').replace_strict(mm, default=None, return_dtype=pl.Float64).alias('truth_mono_mass'))
V = V.join(T.rename({'inchikey14': 'key', 'normalized_smiles': 'truth_smiles', 'molecular_formula': 'truth_formula'}), on='key', how='left')
pop = (pl.read_csv(POPCSV, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64})
       .drop_nulls()['inchikey14'].unique())
V = V.with_columns(pl.col('key').is_in(pop.to_list()).alias('in_own_pool'))
pcf = sorted(glob.glob(str(PCDIR / 'pubchem_own_0*.parquet')))
pck = set(pl.scan_parquet(pcf).select('ik14').filter(pl.col('ik14').is_in(keys)).unique().collect()['ik14'].to_list())
masses = np.sort(pl.scan_parquet(pcf).select('mono_mass').collect()['mono_mass'].to_numpy())
tm = V['truth_mono_mass'].to_numpy().astype(np.float64)
ok = np.isfinite(tm)
lo, hi = np.full(len(tm), 0), np.full(len(tm), 0)
lo[ok] = np.searchsorted(masses, tm[ok] * (1 - 10e-6), side='left'); hi[ok] = np.searchsorted(masses, tm[ok] * (1 + 10e-6), side='right')
V = V.with_columns(pl.col('key').is_in(sorted(pck)).alias('in_pubchem_own'),
                   pl.Series('pubchem_own_window_10ppm', np.where(ok, hi - lo, -1).astype(np.int64)))
log(stage='sources', pubchem_own_records=len(masses), own_pool_keys=pop.len(), in_pubchem_own=len(pck))
OUT.parent.mkdir(parents=True, exist_ok=True)
V.drop('_group').write_parquet(OUT)
log(stage='done', rows=V.height, bytes=OUT.stat().st_size,
    miss_by_class={c: int(n) for c, n in V.filter(~pl.col('in_pool')).group_by('cls').len().sort('cls').iter_rows()})
