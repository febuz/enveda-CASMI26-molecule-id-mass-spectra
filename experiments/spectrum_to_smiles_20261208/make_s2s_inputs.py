"""Build the small input dataset of the spectrum-to-SMILES notebooks (Claude, 8 December 2026). No pandas.

Owner 08-12: "toon de gedetailleerde analyse hoe van train spectrum naar correcte (95% recall) smiles te komen"; datasets
available via Kaggle datasets and Google Drive, with a reference to the generator at every block that uses them.

What it writes (OUT_DIR):
* walkthrough_examples.json: worked views from the e5full panels (cohorts R3DEV and FRESHDEV). Per class and outcome
  (rank 1 / rank 2-25 / rank 26-100 / beyond 100 / truth not in the pool), up to PER_CELL views in sha256 order of
  's2s-walk|' + qgroup. For each view:
  * the exact training spectra of the view (train.parquet rows from the r3 / s1v7 group files);
  * the truth (SMILES, formula, InChIKey, monoisotopic mass by RDKit);
  * the channel counts;
  * the top 25 candidates by the panel `baseline`, plus the truth row if it ranks lower. Each carries key features, the
    SMILES when the candidate key is a training structure, and a PubChem CID when the key is in the own PubChem index.
* README.md: what every file is and how to regenerate it.
Small JSON inputs (recall ladder, Alexander review, V39ag report) are copied by the caller next to it.

Usage: python3 make_s2s_inputs.py E5FULL_DIR R3_PANELS_ROOT S1V7_PANELS_ROOT TRAIN_PARQUET PUBCHEM_OWN_DIR OUT_DIR [PER_CELL]
"""
import glob, hashlib, json, sys, time
from pathlib import Path

import numpy as np
import polars as pl

E5, R3P, S1P, TRAIN, PCDIR, OUT = (Path(x) for x in sys.argv[1:7])
PER_CELL = int(sys.argv[7]) if len(sys.argv) > 7 else 2
OUT.mkdir(parents=True, exist_ok=True)
T0 = time.monotonic()
log = lambda **k: print(json.dumps({'t': round(time.monotonic() - T0, 1), **k}), flush=True)
FEATS = ['mass_error_ppm', 'fp_mlp', 'dmax', 'emax', 'analog', 'library', 'coconut', 'cut_peak_coverage', 'v2_int12w',
         'v2_precision', 'pop', 'pop_e1', 'parent_pop', 'pc_pop', 'pc_rank', '_e5']
BUCKETS = ['rank1', 'rank2_25', 'rank26_100', 'beyond100', 'not_in_pool']


def channel_expr():
    """Row source, from the relations validated on r3_p00 (PREREG_V39AG addendum after 18:09 UTC)."""
    exp = (pl.col('parent_pop') > 0) | (((pl.col('pop_e1') + 1.0).abs() < 1e-9) & (pl.col('parent_pop') == 0))
    pc = ~exp & ((pl.col('pop_e1') - pl.col('pop')).abs() > 1e-6)
    # class-3 truth rows are the truth's catalogue record (panel artifact); the pop_e1 channel names their real source
    c3t = (pl.col('cls') == 'class3') & (pl.col('label') > 0)
    via_exp = c3t & ((pl.col('pop_e1') - (pl.col('truth_parent_pop') - 1.0)).abs() < 1e-6)
    return (pl.when(via_exp).then(pl.lit('expansion')).when(c3t).then(pl.lit('pubchem'))
            .when(exp).then(pl.lit('expansion')).when(pc).then(pl.lit('pubchem')).otherwise(pl.lit('catalogue')))


files = sorted(E5.glob('r3_p0[0-7].parquet')) + sorted(E5.glob('FRESHDEV_panels_FRESHDEV_p[0-1].parquet'))
assert len(files) == 10, files
cols = ['_group', 'mid', 'key', 'cls', 'cohort', 'cand_key', 'label', 'draw', 'n_spectra', 'n_cand', 'baseline',
        'truth_pc_rank', 'truth_pc_pop', 'truth_parent_pop'] + FEATS
views, cand_rows = [], []
for f in files:
    d = (pl.read_parquet(f, columns=[c for c in cols if c in pl.read_parquet_schema(f)])
         .filter(pl.col('cohort').is_in(['R3DEV', 'FRESHDEV']))
         .with_columns((pl.lit(f.stem + '_') + pl.col('_group').cast(pl.Utf8)).alias('qgroup'), pl.lit(f.stem).alias('file'))
         .with_columns(channel_expr().alias('channel'))
         .with_columns(pl.col('baseline').rank('ordinal', descending=True).over('qgroup').cast(pl.Int32).alias('rank')))
    v = d.group_by('qgroup', maintain_order=True).agg(
        pl.col('file').first(), pl.col('_group').first(), pl.col('mid').first(), pl.col('key').first(), pl.col('cls').first(),
        pl.col('cohort').first(), pl.col('draw').first(), pl.col('n_spectra').first(), pl.len().alias('pool'),
        pl.col('rank').filter(pl.col('label') > 0).min().alias('truth_rank'),
        pl.col('channel').filter(pl.col('label') > 0).first().alias('truth_channel'),
        pl.col('truth_pc_rank').first(), pl.col('truth_pc_pop').first(), pl.col('truth_parent_pop').first(),
        *[(pl.col('channel') == ch).sum().alias('n_' + ch) for ch in ('catalogue', 'pubchem', 'expansion')])
    views.append(v)
    cand_rows.append(d)
V = pl.concat(views, how='vertical_relaxed')
V = V.with_columns(pl.when(pl.col('truth_rank').is_null()).then(pl.lit('not_in_pool'))
                   .when(pl.col('truth_rank') == 1).then(pl.lit('rank1'))
                   .when(pl.col('truth_rank') <= 25).then(pl.lit('rank2_25'))
                   .when(pl.col('truth_rank') <= 100).then(pl.lit('rank26_100')).otherwise(pl.lit('beyond100')).alias('outcome'),
                   pl.col('qgroup').map_elements(lambda q: hashlib.sha256(('s2s-walk|' + q).encode()).hexdigest(), return_dtype=pl.String).alias('_h'))
log(stage='views', views=V.height, per_class=dict(V.group_by('cls').len().sort('cls').iter_rows()),
    outcomes={f'{c}|{o}': n for c, o, n in V.group_by(['cls', 'outcome']).len().sort(['cls', 'outcome']).iter_rows()})
SEL = (V.sort('_h').group_by(['cls', 'outcome'], maintain_order=True).head(PER_CELL)
       .sort(['cls', pl.col('outcome').replace_strict({b: i for i, b in enumerate(BUCKETS)}, return_dtype=pl.Int32), '_h']))
log(stage='selected', n=SEL.height)

# spectra rows of the selected views: group files map mid -> train row indices
need_mids = set(SEL['mid'].to_list())
gmap = {}
for g in glob.glob(str(R3P / 'p*' / 'groups_*.parquet')) + glob.glob(str(S1P / 'panels_FRESHDEV_p*' / 'groups_*.parquet')):
    for r in pl.read_parquet(g).filter(pl.col('mid').is_in(sorted(need_mids))).iter_rows(named=True):
        gmap.setdefault(r['mid'], [int(x) for x in r['rows']])
missing_mids = sorted(need_mids - set(gmap))
log(stage='group_rows', found=len(gmap), missing=len(missing_mids))
rows_needed = sorted({x for m in gmap.values() for x in m})
spec_cols = ['inchikey14', 'inchikey', 'normalized_smiles', 'molecular_formula', 'adduct', 'precursor_mz', 'precursor_error_ppm',
             'ionization_mode', 'instrument_type', 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities']
S = (pl.scan_parquet(TRAIN).with_row_index('row').filter(pl.col('row').is_in(rows_needed)).select(['row'] + spec_cols).collect())
srow = {r['row']: r for r in S.iter_rows(named=True)}
log(stage='spectra', rows=S.height)

# SMILES for candidate keys that are training structures; PubChem CID for keys in the own PubChem index
C = pl.concat(cand_rows, how='vertical_relaxed').filter(pl.col('qgroup').is_in(SEL['qgroup'].to_list()))
C = C.filter((pl.col('rank') <= 25) | (pl.col('label') > 0)).sort(['qgroup', 'rank'])
keys_needed = sorted(set(C['cand_key'].to_list()) | set(SEL['key'].to_list()))
smi = dict(pl.scan_parquet(TRAIN).select('inchikey14', 'normalized_smiles').filter(pl.col('inchikey14').is_in(keys_needed))
           .group_by('inchikey14').agg(pl.col('normalized_smiles').drop_nulls().first()).collect().iter_rows())
formula = dict(pl.scan_parquet(TRAIN).select('inchikey14', 'molecular_formula').filter(pl.col('inchikey14').is_in(keys_needed))
               .group_by('inchikey14').agg(pl.col('molecular_formula').drop_nulls().first()).collect().iter_rows())
cid = dict(pl.scan_parquet(sorted(glob.glob(str(PCDIR / 'pubchem_own_0*.parquet')))).select('ik14', 'cid')
           .filter(pl.col('ik14').is_in(keys_needed)).group_by('ik14').agg(pl.col('cid').min()).collect().iter_rows())
log(stage='maps', keys=len(keys_needed), smiles=len(smi), pubchem_cid=len(cid))

from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, rdMolDescriptors
RDLogger.DisableLog('rdApp.*')


def mono(s):
    m = Chem.MolFromSmiles(s) if s else None
    return (round(Descriptors.ExactMolWt(m), 6), rdMolDescriptors.CalcMolFormula(m)) if m is not None else (None, None)


def num(x):
    if x is None:
        return None
    if isinstance(x, (list, tuple)):
        return [float(v) for v in x]
    x = float(x)
    return None if not np.isfinite(x) else round(x, 6)


examples = []
for v in SEL.iter_rows(named=True):
    rows = gmap.get(v['mid'], [])
    spectra = [{'train_row': r, 'adduct': srow[r]['adduct'], 'ionization_mode': srow[r]['ionization_mode'],
                'instrument_type': srow[r]['instrument_type'], 'precursor_mz': num(srow[r]['precursor_mz']),
                'precursor_error_ppm': num(srow[r]['precursor_error_ppm']), 'collision_energy_ev': num(srow[r]['collision_energy_ev']),
                'mzs': [round(float(x), 5) for x in (srow[r]['ms2_mzs'] or [])],
                'intensities': [round(float(x), 5) for x in (srow[r]['ms2_normalized_intensities'] or [])]} for r in rows if r in srow]
    t_smiles = smi.get(v['key']) or (srow[rows[0]]['normalized_smiles'] if rows and rows[0] in srow else None)
    t_mass, t_formula = mono(t_smiles)
    cands = []
    for c in C.filter(pl.col('qgroup') == v['qgroup']).iter_rows(named=True):
        k = c['cand_key']
        cands.append({'rank': c['rank'], 'cand_key': k, 'channel': c['channel'], 'is_truth': bool(c['label'] > 0),
                      'baseline': num(c['baseline']), 'smiles': smi.get(k), 'formula': formula.get(k), 'pubchem_cid': cid.get(k),
                      **{f: num(c[f]) for f in FEATS if f in c}})
    examples.append({**{k: v[k] for k in ('qgroup', 'file', '_group', 'mid', 'cohort', 'cls', 'key', 'draw', 'n_spectra', 'pool',
                                          'truth_rank', 'truth_channel', 'outcome', 'n_catalogue', 'n_pubchem', 'n_expansion')},
                     'truth_pc_rank': num(v['truth_pc_rank']), 'truth_pc_pop': num(v['truth_pc_pop']), 'truth_parent_pop': num(v['truth_parent_pop']),
                     'truth': {'smiles': t_smiles, 'formula': t_formula or formula.get(v['key']), 'inchikey14': v['key'], 'mono_mass': t_mass,
                               'pubchem_cid': cid.get(v['key'])},
                     'rows_match_key': bool(rows) and all(srow[r]['inchikey14'] == v['key'] for r in rows if r in srow),
                     'spectra': spectra, 'candidates': cands})
meta = {'generator': 'experiments/spectrum_to_smiles_20261208/make_s2s_inputs.py', 'per_cell': PER_CELL, 'selection': "sha256('s2s-walk|' + qgroup), per class x outcome",
        'cohorts': ['R3DEV', 'FRESHDEV'], 'views_total': V.height, 'examples': len(examples), 'missing_group_rows': missing_mids,
        'inputs': {'e5full': str(E5), 'r3_panels': str(R3P), 's1v7_panels': str(S1P), 'train': str(TRAIN), 'pubchem_own': str(PCDIR)}}
(OUT / 'walkthrough_examples.json').write_text(json.dumps({'meta': meta, 'examples': examples}, indent=0))
log(stage='done', examples=len(examples), bytes=(OUT / 'walkthrough_examples.json').stat().st_size)
