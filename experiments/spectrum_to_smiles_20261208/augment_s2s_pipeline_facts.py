"""Add the pipeline facts to view_truths.parquet -> view_truths_v2.parquet (Claude, 8 December 2026). No pandas.

Uses the harness's own numeric_contract (harness_t9.py:26 imports identity and neutral_mass from it). Per view:
* pipeline_mass: nanmedian of neutral_mass(precursor_mz, adduct) over the view's spectra, exactly as harness_t9.py:326-329;
* n_adduct_unparsed: spectra whose adduct gives no finite neutral mass;
* pipeline_mass_err_ppm: (pipeline_mass - truth_mono_mass) / truth_mono_mass * 1e6;
* truth_metric_key: identity(truth SMILES)[0], the key the harness labels with (harness_t9.py:305, label at :499);
* in_engine_catalogue: the truth's standard InChIKey-14 (the view key) is a raw_key of the engine catalogue =
  ensemble_assets training_candidate_catalog + coconut_catalog (polars_catalogue_inference.load_baseline_catalogue);
* truth_catalogue_dmass: smallest |catalogue mass of those rows - pipeline_mass| in Da;
* in_catalogue_window: that distance is within the catalogue window max(3 mDa, 30 ppm) (candidates(), ppm=30).

Usage (IN/OUT may be '-' for stdin/stdout, so it can run on a host without writing there):
  python3 -B augment_s2s_pipeline_facts.py IN_PARQUET OUT_PARQUET R3_PANELS_ROOT S1V7_PANELS_ROOT TRAIN_PARQUET R3_SRC ASSETS_DIR
"""
import glob, hashlib, io, json, sys, time
from pathlib import Path

import numpy as np
import polars as pl

IN, OUT = sys.argv[1], sys.argv[2]
R3P, S1P, TRAIN, R3SRC, ASSETS = (Path(x) for x in sys.argv[3:8])
sys.path.insert(0, str(R3SRC))
import numeric_contract as NC  # noqa: E402

T0 = time.monotonic()
log = lambda **k: print(json.dumps({'t': round(time.monotonic() - T0, 1), **k}), file=sys.stderr, flush=True)

V = pl.read_parquet(io.BytesIO(sys.stdin.buffer.read()) if IN == '-' else IN)
log(stage='in', rows=V.height, numeric_contract_sha256=hashlib.sha256((R3SRC / 'numeric_contract.py').read_bytes()).hexdigest()[:16])

# 1. the view's spectra, the same group files and the same first-occurrence rule as make_s2s_view_truths.py
mids = set(V['mid'].to_list()); gmap = {}
for g in glob.glob(str(R3P / 'p*' / 'groups_*.parquet')) + glob.glob(str(S1P / 'panels_FRESHDEV_p*' / 'groups_*.parquet')):
    for m, rows in pl.read_parquet(g, columns=['mid', 'rows']).filter(pl.col('mid').is_in(sorted(mids))).iter_rows():
        gmap.setdefault(m, [int(x) for x in rows])
rows = sorted({x for r in gmap.values() for x in r})
S = (pl.scan_parquet(TRAIN).with_row_index('row').filter(pl.col('row').is_in(rows))
     .select('row', 'adduct', 'precursor_mz').collect())
R = pl.DataFrame({'mid': [m for m, rr in gmap.items() for _ in rr], 'row': [x for rr in gmap.values() for x in rr]},
                 schema={'mid': pl.String, 'row': pl.UInt32}).join(S.with_columns(pl.col('row').cast(pl.UInt32)), on='row', how='left')


def _nm(mz, a):
    try:
        v = NC.neutral_mass(float(mz), a) if (mz is not None and a is not None) else None
    except Exception:
        v = None
    return float(v) if v is not None and np.isfinite(v) else float('nan')


R = R.with_columns(pl.Series('neutral_mass', [_nm(m, a) for m, a in zip(R['precursor_mz'].to_list(), R['adduct'].to_list())], dtype=pl.Float64))
PM = R.group_by('mid').agg(pl.col('neutral_mass').filter(pl.col('neutral_mass').is_not_nan()).median().alias('pipeline_mass'),
                           pl.col('neutral_mass').is_nan().sum().cast(pl.Int32).alias('n_adduct_unparsed'))
V = (V.join(PM, on='mid', how='left')
      .with_columns(((pl.col('pipeline_mass') - pl.col('truth_mono_mass')) / pl.col('truth_mono_mass') * 1e6).alias('pipeline_mass_err_ppm')))
log(stage='pipeline_mass', spectra=R.height, views_without_mass=int(V['pipeline_mass'].null_count()),
    spectra_unparsed=int(R['neutral_mass'].is_nan().sum()))

# 2. the truth's metric key
tk = {s: (NC.identity(s) or (None,))[0] for s in V['truth_smiles'].drop_nulls().unique().to_list()}
V = V.with_columns(pl.col('truth_smiles').replace_strict(tk, default=None, return_dtype=pl.String).alias('truth_metric_key'))
log(stage='truth_keys', null=int(V['truth_metric_key'].null_count()), key_neq_metric=int((V['key'] != V['truth_metric_key']).sum()))

# 3. the engine catalogue. Its raw_key is the standard InChIKey-14 (checked on 200 sampled rows per file, 8 Dec), so the
#    truth's own standard key (the view key, = train inchikey14) is looked up directly. The structure cache covers only
#    92k of the 755k catalogue SMILES, and identity() on the rest would take hours.
cat = pl.concat([pl.read_parquet(ASSETS / n, columns=['raw_key', 'mass', 'formula'])
                 for n in ('training_candidate_catalog.parquet', 'coconut_catalog.parquet')])
fill = [m if (m is not None and np.isfinite(m)) else NC.formula_mass(f) for m, f in zip(cat['mass'].to_list(), cat['formula'].to_list())]
cat = cat.with_columns(pl.Series('mass', fill, dtype=pl.Float64)).filter(pl.col('mass').is_finite())
cm = cat.group_by('raw_key').agg(pl.col('mass')).rename({'raw_key': 'key', 'mass': '_cat_masses'})
log(stage='catalogue', rows=cat.height, raw_keys=cm.height)
V = V.join(cm, on='key', how='left')
dm = [None if (ms is None or pm is None or not np.isfinite(pm)) else float(np.min(np.abs(np.asarray(ms) - pm)))
      for ms, pm in zip(V['_cat_masses'].to_list(), V['pipeline_mass'].to_list())]
V = (V.with_columns(pl.col('_cat_masses').is_not_null().alias('in_engine_catalogue'), pl.Series('truth_catalogue_dmass', dm, dtype=pl.Float64))
      .with_columns((pl.col('truth_catalogue_dmass') <= pl.max_horizontal(pl.lit(0.003), pl.col('pipeline_mass').abs() * 30e-6))
                    .fill_null(False).alias('in_catalogue_window'))
      .drop('_cat_masses'))

# 4. validation: class 1/2 truths that ARE in the pool should be catalogue keys inside the window
c12 = V.filter(pl.col('cls').is_in(['class1', 'class2']))
log(stage='validate', catalogue_keys=cm.height,
    class12_in_pool=int(c12['in_pool'].sum()),
    class12_in_pool_and_in_window=int((c12['in_pool'] & c12['in_catalogue_window']).sum()),
    class12_missing_and_in_window=int((~c12['in_pool'] & c12['in_catalogue_window']).sum()),
    class12_missing_not_in_catalogue=int((~c12['in_pool'] & ~c12['in_engine_catalogue']).sum()),
    class12_in_pool_not_in_catalogue=int((c12['in_pool'] & ~c12['in_engine_catalogue']).sum()))
buf = io.BytesIO(); V.write_parquet(buf); b = buf.getvalue()
if OUT == '-':
    sys.stdout.buffer.write(b); sys.stdout.buffer.flush()
else:
    Path(OUT).write_bytes(b)
log(stage='done', rows=V.height, bytes=len(b), sha256=hashlib.sha256(b).hexdigest()[:16])
