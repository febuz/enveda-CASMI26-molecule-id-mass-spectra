"""Build the spectrum-to-SMILES recall notebook for Kaggle and Colab (Claude, 8 December 2026).

Owner 08-12:
* process Alexander's review (node2) into new notebooks;
* make them user-friendly on Colab and Kaggle;
* show the detailed analysis of how to get from a training spectrum to the correct SMILES (95% recall);
* serve the datasets via Google Drive (ehhauwert@gmail.com) and/or Kaggle datasets, with a reference at every block to
  the notebook/script that regenerates the data.

Usage: python3 build_s2s_notebooks.py   (writes kaggle/casmi26-spectrum-to-smiles-recall/)
"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from s2s_cells import SETUP, data_layer, data_md  # noqa: E402

SLUG = 'casmi26-spectrum-to-smiles-recall'
ALEXANDER_MD = (HERE / 'alexander_section.md').read_text()


def md(s):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': s.strip('\n').splitlines(True)}


def code(s):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': s.strip('\n').splitlines(True)}


INTRO = r'''
# CASMI26: from a training spectrum to the correct SMILES, and where recall is won and lost (toward 95%)

This notebook follows real **training spectra** through our candidate pipeline, one step at a time:

**spectrum → neutral mass → candidate pool (catalogue / PubChem / expansion) → evidence features → score → rank → SMILES**

It then measures, for every one of the 4,437 training views in our panels, **at which step the correct structure is
lost and why**. That gives a quantified route toward 95% recall. It also processes the review by *Alexander* (the
node2 council) into concrete checks; section 9 explains the cause of the four lost references in that review.

**How to run**
* **Kaggle:** attach `develuse/casmi26-e5full-foldsafe` and `develuse/casmi26-spectrum-to-smiles-inputs`, then *Run all*.
  CPU is enough (a few minutes); no GPU needed.
* **Colab:** *Run all*. The notebook mounts Google Drive and reads the data from `MyDrive/CASMI26_Colab/datasets/`.
  * On the first run, any dataset not yet on Drive is downloaded once from Kaggle and cached on Drive. This needs a
    Kaggle API token in the Colab secrets (key icon): `KAGGLE_API_TOKEN`, or `KAGGLE_USERNAME` + `KAGGLE_KEY`.
* **Conventions:** polars only, no pandas. RDKit is optional and only used for the molecule drawings.

Every block that reads data says which dataset it uses and **how to regenerate that dataset**.
'''

OPTIONS = r'''
# Options
INSTALL_RDKIT = True                    # pip-installs RDKit for the molecule drawings when it is missing (needs internet)
EXAMPLE_PICK = ('class2', 'rank2_25')   # which worked view to follow in section 3: (class, outcome); see the table in 1.1
W_CLASS = {'class1': 0.25, 'class2': 0.20, 'class3': 0.55}   # assumed class mix of the hidden test (MRR@25 weights)
TARGET_MRR = 0.80                       # owner target on the leaderboard
'''


def cells():
    C = [md(INTRO), code(OPTIONS)]
    C.append(md('## 0. Setup (Kaggle, Colab or local)'))
    C.append(code(SETUP))
    C.append(md(r'''
## 1. Data: Kaggle datasets, or Google Drive on Colab
`dataset_dir(name)` looks in three places, in this order:
1. the attached Kaggle dataset;
2. the Google Drive cache `MyDrive/CASMI26_Colab/datasets/<name>/` (Colab);
3. a one-time Kaggle API download, which is then cached on Drive.

`regenerate(name)` prints how a dataset is rebuilt.
'''))
    C.append(code(data_layer()))
    C.append(md('### 1.1 The worked views'))
    C.append(md(data_md('inputs', 'for the worked views (the exact training spectra, the truth and the top-25 candidates)')))
    C.append(code(r'''
INP = dataset_dir('inputs'); regenerate('inputs')
WALK = json.loads((INP / 'walkthrough_examples.json').read_text())
EX = WALK['examples']
print(len(EX), 'worked views;', WALK['meta']['selection'])
pl.DataFrame([{'i': i, 'class': x['cls'], 'outcome': x['outcome'], 'cohort': x['cohort'], 'truth_rank': x['truth_rank'],
               'truth_channel': x['truth_channel'], 'formula': x['truth']['formula'], 'spectra': len(x['spectra']),
               'pool': x['pool'], 'catalogue': x['n_catalogue'], 'pubchem': x['n_pubchem'], 'expansion': x['n_expansion']}
              for i, x in enumerate(EX)], strict=False, infer_schema_length=None)
'''))
    C.append(md(r'''
## 2. The task and the score
* **Input:** one or more MS/MS spectra of an unknown molecule (`precursor_mz`, `adduct`, peak list).
* **Output:** up to 25 SMILES in ranked order.
* **Score:** **MRR@25**, i.e. 1/rank of the first correct structure when it is in the top 25, else 0. "Correct" means
  the same InChIKey first block after stereo removal and tautomer canonicalisation (the *metric key*).
* **Classes** in our panels (r3 harness):
  * **class 1:** the structure and its library spectra are known;
  * **class 2:** the structure is known, but its library spectra are hidden;
  * **class 3:** novel. The structure is removed from the catalogue, so only PubChem or expansion can bring it back.
* **Recall at four depths:**
  * in the pool (the truth is a candidate at all);
  * @100, the rerank depth;
  * @25, which counts for MRR;
  * @1.
* `W_CLASS` is our assumed class mix for the hidden test.
'''))
    C.append(md(r'''
## 3. One training spectrum, step by step
### 3.1 The spectra of the view
A *view* is one identity with a draw of its training spectra, as the harness presented it. Change `EXAMPLE_PICK` and
re-run sections 3.1–3.6 to follow another view.
'''))
    C.append(code(r'''
EXAMPLE = next(i for i, x in enumerate(EX) if (x['cls'], x['outcome']) == tuple(EXAMPLE_PICK))
e = EX[EXAMPLE]
print('view', EXAMPLE, json.dumps({k: e[k] for k in ('qgroup', 'cls', 'cohort', 'outcome', 'truth_rank', 'truth_channel', 'pool')}))
print('truth:', e['truth']['formula'], e['truth']['mono_mass'], e['truth']['smiles'])
fig, axes = plt.subplots(len(e['spectra']), 1, figsize=(11, 2.3 * len(e['spectra'])), squeeze=False)
for ax, s in zip(axes[:, 0], e['spectra']):
    ax.vlines(s['mzs'], 0, s['intensities'], lw=1.1, color='tab:blue')
    ax.axvline(s['precursor_mz'], color='tab:red', ls='--', lw=0.9)
    ax.set_title(f"train row {s['train_row']}: {s['adduct']}  precursor m/z {s['precursor_mz']}  {s['instrument_type']}  "
                 f"CE {s['collision_energy_ev']}  peaks {len(s['mzs'])}", fontsize=9)
    ax.set_ylabel('rel. int.'); ax.set_xlim(0, (s['precursor_mz'] or max(s['mzs'] or [100])) * 1.08)
axes[-1, 0].set_xlabel('m/z'); plt.tight_layout(); plt.show()
'''))
    C.append(md(r'''
### 3.2 From precursor m/z and adduct to the neutral mass
For an ion `[nM + adducts]^z`: `m/z = (n·M + Σ adducts − z·mₑ) / |z|`, so `M = (m/z·|z| − Σ adducts + z·mₑ) / n`.

The pipeline converts every spectrum of the view and takes the **median** (`harness_t9.py:326-329`:
`np.nanmedian(neutral_mass(precursor_mz, adduct))`). It then searches:
* the catalogue and the expansion within **±30 ppm** (at least 3 mDa);
* PubChem within **±10 ppm**.

If the median mass is off by more than that, the correct structure cannot enter the pool, whatever happens later.
The parser below is a readable re-implementation for this notebook. The pipeline uses `numeric_contract.neutral_mass`.
'''))
    C.append(code(r'''
import re
ELECTRON = 0.000548579909
GROUP = {'H': 1.00782503207, 'Na': 22.9897692809, 'K': 38.96370668, 'Li': 7.01600455, 'NH4': 18.03437413, 'Cl': 34.96885268,
         'Br': 78.9183371, 'H2O': 18.0105646837, 'HCOO': 44.997654, 'FA': 46.005479, 'HCOOH': 46.005479, 'CH3COO': 59.013304,
         'Hac': 60.021129, 'CH3COOH': 60.021129, 'ACN': 41.026549, 'CH3OH': 32.026215, 'MeOH': 32.026215, 'NH3': 17.026549}

def neutral_mass(mz, adduct):
    m = re.fullmatch(r'\[(\d*)M([^\]]*)\](\d*)([+-])', (adduct or '').replace(' ', ''))
    if not m or mz is None:
        return None
    n = int(m.group(1) or 1); z = int(m.group(3) or 1) * (1 if m.group(4) == '+' else -1); delta = 0.0
    for sign, cnt, grp in re.findall(r'([+-])(\d*)([A-Z][A-Za-z0-9]*)', m.group(2)):
        if grp not in GROUP:
            return None
        delta += (1 if sign == '+' else -1) * int(cnt or 1) * GROUP[grp]
    return (mz * abs(z) - delta + z * ELECTRON) / n

rows = []
for s in e['spectra']:
    M = neutral_mass(s['precursor_mz'], s['adduct'])
    rows.append({'train_row': s['train_row'], 'adduct': s['adduct'], 'precursor_mz': s['precursor_mz'], 'neutral_mass': M,
                 'truth_mass': e['truth']['mono_mass'],
                 'ppm_vs_truth': None if M is None else (M - e['truth']['mono_mass']) / e['truth']['mono_mass'] * 1e6,
                 'competition_precursor_error_ppm': s['precursor_error_ppm']})
T = pl.DataFrame(rows, strict=False, infer_schema_length=None)
med = T['neutral_mass'].drop_nulls().median()
if med is not None:
    print(f"median neutral mass {med:.5f}  truth {e['truth']['mono_mass']:.5f}  ->  "
          f"{(med - e['truth']['mono_mass']) / e['truth']['mono_mass'] * 1e6:+.2f} ppm (catalogue window ±30 ppm, PubChem ±10 ppm)")
else:
    print('no parsable adduct in this view')
T
'''))
    C.append(md(r'''
### 3.3 The candidate pool: three channels
* **catalogue:** the engine catalogue (training structures + COCONUT) within the mass window. For class 3 the truth
  is removed.
* **PubChem:** the own PubChem index within ±10 ppm. Candidates are ranked by FPNet probability-Tanimoto, i.e. the
  fingerprint predicted from the spectrum against each candidate's fingerprint. The channel keeps the union of the
  top 150 by fingerprint and the top K2 by fingerprint + popularity.
* **expansion:** reaction-enumerated analogs of catalogue parents (np_expansion), plus T2 analogs.

The source of each row is recovered from the panel columns (`pop`, `pop_e1`, `parent_pop`). These relations were
validated on 407,879 panel rows (PREREG_V39AG).
'''))
    C.append(code(r'''
counts = {'catalogue': e['n_catalogue'], 'pubchem': e['n_pubchem'], 'expansion': e['n_expansion']}
plt.figure(figsize=(5, 2.6)); plt.bar(list(counts), list(counts.values()), color=['tab:gray', 'tab:green', 'tab:purple'])
plt.title(f"pool of {e['pool']} candidates; truth via: {e['truth_channel'] or 'NOT IN POOL'}"); plt.tight_layout(); plt.show()
print({k: e[k] for k in ('truth_pc_rank', 'truth_pc_pop', 'truth_parent_pop')})
'''))
    C.append(md(r'''
### 3.4 Evidence per candidate, and the score
Each candidate gets evidence features:
* **mass:** `mass_error_ppm`;
* **spectrum → fingerprint:** `fp_mlp`, FPNet's predicted bits against the candidate's fingerprint;
* **fragmentation:** `cut_peak_coverage` and `v2_int12w`, i.e. how much of the observed spectrum a bond-cut model of
  the candidate explains;
* **library similarity:** `dmax` and `emax`;
* **priors:** `pop` and `pop_e1`.

Five LightGBM rankers score the pool. Their per-view z-scores are combined with weights 0.40 / 0.20 / 0.15 / 0.10 /
0.15, plus `0.15·pop_e1`, into `_e5`. The M1 adjustment turns that into `baseline`. The table shows the top 25 and the
truth, wherever it is.
'''))
    C.append(code(r'''
show = ['rank', 'is_truth', 'channel', 'baseline', '_e5', 'mass_error_ppm', 'fp_mlp', 'cut_peak_coverage', 'v2_int12w', 'dmax', 'emax',
        'pop_e1', 'formula', 'smiles', 'pubchem_cid', 'cand_key']
CT = pl.DataFrame([{k: c.get(k) for k in show} for c in e['candidates']], strict=False, infer_schema_length=None)
CT.with_columns(pl.col('smiles').str.slice(0, 60))
'''))
    C.append(md(r'''
### 3.5 The molecules: truth against the top candidates
The drawings need RDKit and a known SMILES. Candidates that are not training structures show their PubChem CID
instead (`https://pubchem.ncbi.nlm.nih.gov/compound/<CID>`).
'''))
    C.append(code(r'''
if HAVE_RDKIT:
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Draw
    from IPython.display import display
    RDLogger.DisableLog('rdApp.*')
    items = [('TRUTH  ' + (e['truth']['formula'] or ''), e['truth']['smiles'])]
    items += [(f"#{c['rank']} {c['channel']}{'  = TRUTH' if c['is_truth'] else ''}", c['smiles']) for c in e['candidates'][:11] if c['smiles']]
    mols = [(lab, Chem.MolFromSmiles(s)) for lab, s in items if s]
    mols = [(lab, m) for lab, m in mols if m is not None]
    display(Draw.MolsToGridImage([m for _, m in mols], molsPerRow=4, subImgSize=(260, 200), legends=[lab for lab, _ in mols]))
    print('top-25 candidates without a training SMILES (PubChem CIDs):',
          [c['pubchem_cid'] for c in e['candidates'][:25] if not c['smiles'] and c['pubchem_cid']][:15])
else:
    print('RDKit not available: drawings skipped.')
'''))
    C.append(md(r'''
### 3.6 What this view needs to be solved
For this view the code below prints:
* the truth's rank and its MRR@25 contribution;
* the gap between the truth and the rank-1 candidate on each evidence feature (a negative gap means the truth scores
  lower there). These are the features that must change for the truth to move up.
'''))
    C.append(code(r'''
tr = [c for c in e['candidates'] if c['is_truth']]
if not tr:
    print('The truth is NOT in the pool: no ranking can recover this view. Section 6 explains why, per category.')
else:
    t, top = tr[0], e['candidates'][0]
    print(f"truth rank {t['rank']}  ->  MRR@25 contribution {1 / t['rank'] if t['rank'] <= 25 else 0:.3f}")
    gaps = {f: (t[f] - top[f]) if (t.get(f) is not None and top.get(f) is not None) else None
            for f in ('_e5', 'mass_error_ppm', 'fp_mlp', 'cut_peak_coverage', 'v2_int12w', 'dmax', 'emax', 'pop_e1')}
    print('truth minus rank-1 candidate:', json.dumps({k: (round(v, 4) if v is not None else None) for k, v in gaps.items()}))
'''))
    C.append(md(r'''
### 3.7 All worked views at a glance
Two views per class and outcome (sha256 order). Per view: the median precursor error against the truth, the truth's
rank and channel, and the rank-1 candidate.
'''))
    C.append(code(r'''
rows = []
for i, x in enumerate(EX):
    Ms = [neutral_mass(s['precursor_mz'], s['adduct']) for s in x['spectra']]
    Ms = [m for m in Ms if m]
    ppm = (float(np.median(Ms)) - x['truth']['mono_mass']) / x['truth']['mono_mass'] * 1e6 if Ms and x['truth']['mono_mass'] else None
    top = x['candidates'][0] if x['candidates'] else {}
    rows.append({'i': i, 'class': x['cls'], 'outcome': x['outcome'], 'truth_rank': x['truth_rank'], 'via': x['truth_channel'],
                 'median_ppm_vs_truth': None if ppm is None else round(ppm, 2),
                 'instruments': '|'.join(sorted({s['instrument_type'] or '' for s in x['spectra']})),
                 'adducts': '|'.join(sorted({s['adduct'] for s in x['spectra']})), 'truth_formula': x['truth']['formula'],
                 'rank1_formula': top.get('formula'), 'rank1_channel': top.get('channel')})
pl.DataFrame(rows, strict=False, infer_schema_length=None)
'''))
    C.append(md('## 4. The recall ladder over all 4,437 training views'))
    C.append(md(data_md('e5full', 'for the pool, the truth label and the `baseline` rank of every candidate of every view')))
    C.append(code(r'''
E5 = dataset_dir('e5full'); regenerate('e5full')
files = sorted(E5.glob('r3_p0[0-7].parquet')) + sorted(E5.glob('FRESHDEV_panels_FRESHDEV_p[0-1].parquet'))
assert len(files) == 10, files
parts = []
for f in files:
    d = (pl.read_parquet(f, columns=['_group', 'key', 'cls', 'cohort', 'label', 'baseline'])
         .with_columns((pl.col('label').cast(pl.Int8) > 0).alias('is_truth'),
                       pl.col('baseline').rank('ordinal', descending=True).over('_group').cast(pl.Int32).alias('rank')))
    parts.append(d.group_by('_group', maintain_order=True).agg(
        pl.col('key').first(), pl.col('cls').first(), pl.col('cohort').first(), pl.len().alias('pool'),
        pl.col('is_truth').any().alias('in_pool'), pl.col('rank').filter(pl.col('is_truth')).min().alias('truth_rank'))
        .with_columns((pl.lit(f.stem + '_') + pl.col('_group').cast(pl.Utf8)).alias('qgroup')).drop('_group'))
VIEWS = pl.concat(parts, how='vertical_relaxed')
print(VIEWS.height, 'views;', dict(VIEWS.group_by('cohort').len().sort('cohort').iter_rows()))
'''))
    C.append(md(r'''
Per cohort and class:
* **pool:** the truth is anywhere in the candidates;
* **@k:** the truth is within the top k by `baseline`;
* **MRR@25:** the mean of 1/rank, counting 0 beyond 25.

All recalls are over all views. The weighted row uses `W_CLASS`; FRESHDEV has no class 1, so its weights are
renormalised.
'''))
    C.append(code(r'''
def ladder(gb):
    r = pl.col('truth_rank')
    return gb.agg(pl.len().alias('views'), pl.col('in_pool').mean().alias('pool'),
                  (r <= 100).fill_null(False).mean().alias('at100'), (r <= 25).fill_null(False).mean().alias('at25'),
                  (r <= 10).fill_null(False).mean().alias('at10'), (r == 1).fill_null(False).mean().alias('at1'),
                  pl.when(r <= 25).then(1.0 / r).otherwise(0.0).fill_null(0.0).mean().alias('mrr25'))
METRICS = ['pool', 'at100', 'at25', 'at10', 'at1', 'mrr25']
LAD = ladder(VIEWS.group_by(['cohort', 'cls'])).sort(['cohort', 'cls'])
def weighted(t):
    out = []
    for coh, g in t.group_by('cohort'):
        w = np.array([W_CLASS[c] for c in g['cls']]); w = w / w.sum()
        out.append({'cohort': coh[0], 'cls': 'weighted', 'views': int(g['views'].sum()),
                    **{m: float((g[m].to_numpy() * w).sum()) for m in METRICS}})
    return pl.DataFrame(out).with_columns(pl.col('views').cast(t['views'].dtype))
LADW = pl.concat([LAD, weighted(LAD)]).sort(['cohort', 'cls'])
LADW.with_columns(pl.col(METRICS).round(4))
'''))
    C.append(code(r'''
fig, axes = plt.subplots(1, 3, figsize=(14, 3.6), sharey=True)
stages = ['pool', 'at100', 'at25', 'at10', 'at1']
for ax, cls in zip(axes, ['class1', 'class2', 'class3']):
    g = LAD.filter(pl.col('cls') == cls)
    for j, coh in enumerate(g['cohort'].to_list()):
        vals = g.filter(pl.col('cohort') == coh).select(stages).row(0)
        ax.bar(np.arange(len(stages)) + j * 0.27, vals, width=0.27, label=coh)
    ax.axhline(0.95, color='tab:red', ls='--', lw=1); ax.text(0, 0.955, '95% target', color='tab:red', fontsize=8)
    ax.set_xticks(np.arange(len(stages)) + 0.27); ax.set_xticklabels(stages); ax.set_title(cls); ax.set_ylim(0, 1.02)
axes[0].set_ylabel('recall (share of views)'); axes[-1].legend(fontsize=8); plt.tight_layout(); plt.show()
'''))
    C.append(md(r'''
### 4.1 MRR@25 = Rpool × S25 × C25 (review recommendation 2)
* **Rpool:** share of views with the truth in the pool.
* **S25:** share of those with the truth in the top 25.
* **C25:** mean 1/rank among the views in the top 25.

The product equals MRR@25 exactly. An oracle ranker reaches at most Rpool. The last column is the R25 = Rpool × S25
needed for `TARGET_MRR` at the current C25.
'''))
    C.append(code(r'''
r = pl.col('truth_rank')
DEC = (VIEWS.group_by('cls').agg(pl.len().alias('views'), pl.col('in_pool').mean().alias('Rpool'),
       ((r <= 25).fill_null(False).sum() / pl.col('in_pool').sum()).alias('S25'),
       pl.when(r <= 25).then(1.0 / r).otherwise(None).mean().alias('C25'),
       pl.when(r <= 25).then(1.0 / r).otherwise(0.0).fill_null(0.0).mean().alias('MRR25'))
       .with_columns((pl.col('Rpool') * pl.col('S25') * pl.col('C25')).alias('product'),
                     (pl.lit(TARGET_MRR) / pl.col('C25')).alias('R25_needed_for_target'))
       .sort('cls'))
assert (DEC['product'] - DEC['MRR25']).abs().max() < 1e-9
DEC.with_columns(pl.exclude('cls', 'views').round(4))
'''))
    C.append(md('## 5. Join the per-view truth facts, and check reproducibility'))
    C.append(md(data_md('inputs', 'for `view_truths_v2.parquet`: per view, the truth SMILES and mass, the precursor errors, the '
                        "pipeline's own median neutral mass, and which of our sources contain the truth")))
    C.append(code(r'''
VT = pl.read_parquet(INP / 'view_truths_v2.parquet')
keep = ['qgroup', 'in_pool', 'truth_rank', 'truth_channel', 'adducts', 'instruments', 'ppm_abs_min', 'ppm_abs_median', 'ppm_abs_max', 'truth_formula',
        'truth_mono_mass', 'truth_smiles', 'in_own_pool', 'in_pubchem_own', 'pubchem_own_window_10ppm', 'n_catalogue', 'n_pubchem',
        'n_expansion', 'pipeline_mass', 'n_adduct_unparsed', 'pipeline_mass_err_ppm', 'truth_metric_key', 'in_engine_catalogue',
        'truth_catalogue_dmass', 'in_catalogue_window']
J = VIEWS.join(VT.select(keep).rename({'in_pool': 'vt_in_pool', 'truth_rank': 'vt_truth_rank'}), on='qgroup', how='left')
assert J['vt_in_pool'].null_count() == 0, 'view_truths does not cover every view'
assert (J['in_pool'] == J['vt_in_pool']).all(), 'pool membership differs between the panels and view_truths'
assert J.select((pl.col('truth_rank').fill_null(-1) == pl.col('vt_truth_rank').fill_null(-1)).all()).item(), 'truth ranks differ'
print('reproducibility check passed: pool membership and truth ranks recomputed here equal view_truths_v2.parquet for all',
      J.height, 'views')
'''))
    C.append(md(r'''
### 5.1 Which channel brings the truth in
The Kaggle copy of the panels leaves out the label-derived `truth_*` columns. The truth's channel therefore comes from
`view_truths_v2.parquet`, which was computed on node2 from the full panels with the channel markers of section 3.3.
'''))
    C.append(code(r'''
(J.filter(pl.col('in_pool')).group_by(['cls', 'truth_channel']).len()
 .with_columns((pl.col('len') / pl.col('len').sum().over('cls')).round(3).alias('share')).sort(['cls', 'truth_channel']))
'''))
    C.append(md(r'''
## 6. Why the truth is missing from the pool
Each view whose truth is not in the pool gets the **first** reason that applies. The pipeline mass is the median
neutral mass of the view's spectra, computed with the harness's own `numeric_contract`. The windows are the harness's:
`max(3 mDa, 30 ppm)` for catalogue/expansion and `max(3 mDa, 10 ppm)` for PubChem.

| | reason | what it means |
|---|---|---|
| A | no neutral mass | no spectrum of the view has an adduct the parser knows |
| B | pipeline mass off > 30 ppm | the median precursor is wrong (low-resolution instrument, outlier spectra, wrong adduct label), so no channel can retrieve the truth |
| C | class 1/2: not in the engine catalogue | a training structure missing from the engine catalogue (training_candidate_catalog + COCONUT, matched on the standard InChIKey-14) |
| D | class 1/2: in the catalogue and in the window | should not happen; would point to a key, identity or dedup defect |
| E | class 1/2: in the catalogue, outside the window | the catalogue's stored mass for the truth differs from the pipeline mass |
| F | class 3: mass 10–30 ppm | inside the catalogue window but outside the PubChem window, and class 3 depends on PubChem or expansion |
| G | class 3: in own PubChem, not selected | the truth is in the window of the own PubChem index (100.4 M records) but not among the ~300 the channel keeps |
| H | class 3: not in own PubChem | only expansion or new sources can reach it (matched on the view key) |
'''))
    C.append(code(r'''
tol30 = pl.max_horizontal(pl.lit(0.003), pl.col('pipeline_mass').abs() * 30e-6)
tol10 = pl.max_horizontal(pl.lit(0.003), pl.col('pipeline_mass').abs() * 10e-6)
dM = (pl.col('pipeline_mass') - pl.col('truth_mono_mass')).abs()
c12 = pl.col('cls') != 'class3'
WHY = (pl.when(pl.col('pipeline_mass').is_null()).then(pl.lit('A no neutral mass'))
       .when(dM > tol30).then(pl.lit('B pipeline mass off > 30 ppm'))
       .when(c12 & ~pl.col('in_engine_catalogue')).then(pl.lit('C not in engine catalogue'))
       .when(c12 & pl.col('in_catalogue_window')).then(pl.lit('D in catalogue + window, missing'))
       .when(c12).then(pl.lit('E catalogue mass outside window'))
       .when(dM > tol10).then(pl.lit('F class 3: mass 10-30 ppm'))
       .when(pl.col('in_pubchem_own')).then(pl.lit('G class 3: in PubChem, not selected'))
       .otherwise(pl.lit('H class 3: not in own PubChem')))
M = J.filter(~pl.col('in_pool')).with_columns(WHY.alias('why'))
NV = J.group_by('cls').len().rename({'len': 'views'})
WHYT = (M.group_by(['cls', 'why']).len().join(NV, on='cls').with_columns((pl.col('len') / pl.col('views')).round(4).alias('share_of_views'))
        .sort(['cls', 'why']))
ok = J.filter(c12 & pl.col('in_pool'))
print(f"check of the method: class 1/2 truths that ARE in the pool lie in the catalogue window in "
      f"{ok['in_catalogue_window'].mean():.4f} of {ok.height} views")
WHYT
'''))
    C.append(code(r'''
piv = {c: dict(WHYT.filter(pl.col('cls') == c).select('why', 'share_of_views').iter_rows()) for c in ['class1', 'class2', 'class3']}
reasons = sorted({w for d in piv.values() for w in d})
fig, ax = plt.subplots(figsize=(10, 3.4)); left = np.zeros(3)
for w in reasons:
    vals = np.array([piv[c].get(w, 0.0) for c in ['class1', 'class2', 'class3']])
    ax.barh(['class1', 'class2', 'class3'], vals, left=left, label=w); left += vals
ax.set_xlabel('share of views whose truth is NOT in the pool'); ax.legend(fontsize=8, loc='lower right'); plt.tight_layout(); plt.show()
'''))
    C.append(md(r'''
### 6.1 Restricted to high-resolution views (closest to the timsTOF hidden test)
The hidden test is all Bruker timsTOF, so its precursor errors should be small and reason B should mostly disappear.
Here we keep only the views whose largest |precursor error| is at most 10 ppm, and rebuild the ladder and the reasons.
'''))
    C.append(code(r'''
HR = J.filter(pl.col('ppm_abs_max') <= 10)
print(HR.height, 'high-resolution views of', J.height)
print(ladder(HR.group_by('cls')).sort('cls').with_columns(pl.col(METRICS).round(4)))
WHY_HR = (M.filter(pl.col('ppm_abs_max') <= 10).group_by(['cls', 'why']).len().join(HR.group_by('cls').len().rename({'len': 'views'}), on='cls')
          .with_columns((pl.col('len') / pl.col('views')).round(4).alias('share_of_views')).sort(['cls', 'why']))
WHY_HR
'''))
    C.append(md(r'''
### 6.2 Reason B under the magnifier: which instruments and adducts give wrong precursor masses
'''))
    C.append(code(r'''
B = M.filter(pl.col('why') == 'B pipeline mass off > 30 ppm')
print(B.height, 'views; |pipeline mass error| (ppm) quantiles:',
      {q: round(float(B['pipeline_mass_err_ppm'].abs().quantile(q)), 1) for q in (0.1, 0.5, 0.9)} if B.height else None)
print(B['instruments'].value_counts().sort('count', descending=True).head(10))
B['adducts'].value_counts().sort('count', descending=True).head(10)
'''))
    C.append(md(r'''
### 6.3 Reasons C–E: catalogue coverage and keys (classes 1 and 2)
These checks ask whether a known structure is lost for any reason other than its mass:
* missing from the engine catalogue;
* present and inside the window, yet absent from the pool;
* stored with a mass outside the window.

The last table compares pool recall for truths whose standard key differs from their metric key (tautomer-sensitive
structures, review defect D1) with the rest.
'''))
    C.append(code(r'''
c12m = M.filter(pl.col('cls') != 'class3')
print('class 1/2 views whose truth is not in the pool:', c12m.height, '| by reason:', dict(c12m.group_by('why').len().sort('why').iter_rows()))
print('class 1/2 truths missing from the engine catalogue (in the pool or not):', J.filter(c12 & ~pl.col('in_engine_catalogue')).height)
print('class 1/2 misses whose catalogue entry lies inside the window:', c12m.filter(pl.col('in_catalogue_window')).height)
(J.with_columns((pl.col('key') != pl.col('truth_metric_key')).alias('key_differs_from_metric_key'))
  .group_by(['cls', 'key_differs_from_metric_key']).agg(pl.len().alias('views'), pl.col('in_pool').mean().round(4).alias('pool'),
       (pl.col('truth_rank') <= 25).fill_null(False).mean().round(4).alias('at25')).sort(['cls', 'key_differs_from_metric_key']))
'''))
    C.append(md(r'''
### 6.4 Reason G under the magnifier: class 3 truths in PubChem but not selected
The own PubChem window around the truth mass holds thousands of records, and the channel keeps about 300.
* The harness records the truth's PubChem rank (`truth_pc_rank`) **only when the truth was selected**, so the rank it
  would have needed is not logged for these misses.
* **Instrumentation fix:** log the truth's fingerprint rank over the whole window. The recall-versus-K curve, i.e. how
  large K must be for 95%, can then be read off directly.
'''))
    C.append(code(r'''
G = M.filter(pl.col('why') == 'G class 3: in PubChem, not selected')
if G.height:
    print(G.height, 'views; own-PubChem records within ±10 ppm of the truth:',
          {q: int(G['pubchem_own_window_10ppm'].quantile(q)) for q in (0.1, 0.5, 0.9)},
          '| PubChem candidates kept in the pool (median):', G['n_pubchem'].median(),
          '| views with no PubChem rows at all:', int((G['n_pubchem'] == 0).sum()))
    plt.figure(figsize=(7, 2.8)); plt.hist(np.log10(G['pubchem_own_window_10ppm'].to_numpy().clip(1)), bins=30, color='tab:green')
    plt.axvline(np.log10(300), color='tab:red', ls='--'); plt.text(np.log10(300), 1, ' ~300 kept', color='tab:red')
    plt.xlabel('log10(own-PubChem records within ±10 ppm of the truth)'); plt.ylabel('views'); plt.tight_layout(); plt.show()
'''))
    C.append(md(r'''
## 7. External structure sources: Codex release_v1 (recall ladder v1)
How often would an external release contain the true structure when it is not among our training structures? Proxy:
the train identities, read as if unseen, matched on the metric key.
'''))
    C.append(md(data_md('inputs', 'for `recall_ladder_v1.json`')))
    C.append(code(r'''
RL = json.loads((INP / 'recall_ladder_v1.json').read_text())
print('release pool metric keys:', RL['pool_metric_keys'])
pl.DataFrame([{'stratum': s, 'identities': v['identities'], **{f'{src}_recall': v[src]['recall'] for src in ('coconut', 'pubchem', 'union')}}
              for s, v in RL['strata'].items()])
'''))
    C.append(md(r'''
**Reading.**
* The 2.1 M-structure release (a legacy PubChem CID range plus COCONUT) contains 12.6% of all train identities.
* It contains only about 1.1% of the identities with timsTOF spectra in a test adduct (stratum T).
* A broad structure dump does not close the class-3 gap by itself. On high-resolution views (section 6.1) the class-3
  misses sit mostly in our own PubChem index already (reason G). The lever is therefore **selection within the
  window**, not more structures.
'''))
    C.append(md('## 8. Ranking losses: the truth is in the pool but not in the top 25'))
    C.append(md(data_md('inputs', 'for `v39ag_report_a5000_nofix.json` (OOF read of the V39ag top-100 GPU rerankers)')))
    C.append(code(r'''
rk = (J.filter(pl.col('in_pool')).group_by('cls').agg(pl.len().alias('in_pool_views'), (pl.col('truth_rank') > 25).sum().alias('beyond25'),
      ((pl.col('truth_rank') > 1) & (pl.col('truth_rank') <= 25)).sum().alias('rank2_25'), (pl.col('truth_rank') > 100).sum().alias('beyond100'))
      .sort('cls'))
print(rk)
R = json.loads((INP / 'v39ag_report_a5000_nofix.json').read_text())
cv = R['cv']
print('V39ag identity-CV MRR@25 (R3), incumbent order:', cv['incumbent'])
for name, v in cv.items():
    if isinstance(v, dict) and 'oof' in v:
        gaps = [x.get('gap_pct') for x in (v.get('folds') or []) if isinstance(x, dict)]
        print(f'  {name:10s} OOF', v['oof'], ' train/val gap % per fold:', gaps)
print('FRESHDEV:', {k: v for k, v in R['freshdev'].items() if isinstance(v, dict) and 'wcomp' in v})
'''))
    C.append(md('## 9. Alexander (node2 council): the review, processed'))
    C.append(md(data_md('inputs', 'for `alexander_review_20261208.json` and `case_evidence.json` (the 45 cases)')))
    C.append(md(ALEXANDER_MD))
    C.append(md('### 9.1 The recorded review: facts and corrections'))
    C.append(code(r'''
A = json.loads((INP / 'alexander_review_20261208.json').read_text())
print(json.dumps({k: A[k] for k in ('recorded_date', 'evidence_class', 'followup_experiment_status')}, indent=1))
print('verified case facts:', json.dumps(A['verified_case_facts'], indent=1)[:1500])
print('reviewer corrections:')
for c in A['reviewer_corrections']:
    print(' -', c)
'''))
    C.append(md(r'''
### 9.2 The 45 cases, recomputed from the receipt
Truth rank per scoring stage on the same prepared pool: mass only, E5, E0 (the stored baseline) and E1U (the stored
meta-ranker with the UltraMS U-head). The paired comparison E0 → E1U per class is checked against the review's
recorded counts.
'''))
    C.append(code(r'''
CE = json.loads((INP / 'case_evidence.json').read_text())
rows = []
for c in CE['cases']:
    st_ = c['stages']; acq = c['acquisition_summary']; res = acq.get('precursor_residuals_ppm') or []
    rows.append({'case': c['case'], 'class': c['class'], 'pool_raw': c['original_panel_candidates'], 'pool_prepared': c['replay_pool_candidates'],
                 'in_pool': c['replay_pool_hit'], 'rank_mass': st_['mass']['truth_rank'], 'rank_E5': st_['e5']['truth_rank'],
                 'rank_E0': st_['e0']['truth_rank'], 'rank_E1U': st_['e1u']['truth_rank'],
                 'median_precursor_ppm': float(np.median(res)) if res else None, 'acquisitions': len(res),
                 'adducts': '|'.join(sorted(acq.get('adduct_counts', {}))), 'instruments': '|'.join(sorted(acq.get('instrument_counts', {})))})
CASES = pl.DataFrame(rows, strict=False, infer_schema_length=None)
def rr(col):
    return pl.when(pl.col(col) <= 25).then(1.0 / pl.col(col)).otherwise(0.0).fill_null(0.0)
def top1(col):
    return (pl.col(col) == 1).fill_null(False)
PAIR = (CASES.group_by('class').agg(pl.len().alias('cases'), pl.col('in_pool').sum().alias('in_pool'),
        rr('rank_E0').mean().round(4).alias('MRR25_E0'), rr('rank_E1U').mean().round(4).alias('MRR25_E1U'),
        (rr('rank_E1U') > rr('rank_E0')).sum().alias('wins_rr25'), (rr('rank_E1U') == rr('rank_E0')).sum().alias('ties_rr25'),
        (rr('rank_E1U') < rr('rank_E0')).sum().alias('losses_rr25'),
        (top1('rank_E1U') & ~top1('rank_E0')).sum().alias('top1_gains'), (top1('rank_E0') & ~top1('rank_E1U')).sum().alias('top1_losses'))
        .sort('class'))
rec = A['verified_case_facts'].get('paired_changes_by_class', {})
for row in PAIR.iter_rows(named=True):
    want = rec.get(row['class'], {})
    diff = {k: (row[k], want[k]) for k in want if k in row and int(row[k]) != int(want[k])}
    print(row['class'], 'matches the review record' if not diff else f'differs from the review record: {diff}')
print(PAIR)
CASES
'''))
    C.append(md(r'''
### 9.3 Why four references were absent: the median precursor rule
The harness searches around the **median** neutral mass of the view (±30 ppm). The check below compares, for all 45
cases, the median precursor residual of the view's acquisitions with the pool outcome.
'''))
    C.append(code(r'''
T3 = CASES.with_columns((pl.col('median_precursor_ppm').abs() > 30).alias('median_off_30ppm'))
print(T3.group_by(['in_pool', 'median_off_30ppm']).len().sort(['in_pool', 'median_off_30ppm']))
print('largest |median residual| among present references:', round(float(T3.filter(pl.col('in_pool'))['median_precursor_ppm'].abs().max()), 2), 'ppm')
T3.filter(~pl.col('in_pool')).select('case', 'class', 'acquisitions', 'median_precursor_ppm', 'adducts', 'instruments')
'''))
    C.append(md('## 10. Route to 95%: what each lever is worth (computed over all views)'))
    C.append(code(r'''
base = ladder(J.group_by('cls')).sort('cls').select('cls', 'pool', 'at25')
gain = {c: dict(WHYT.filter(pl.col('cls') == c).select('why', 'share_of_views').iter_rows()) for c in ['class1', 'class2', 'class3']}
rows = []
for c, pool, at25 in base.iter_rows():
    cum = pool
    rows.append({'cls': c, 'lever': 'now', 'pool_recall': round(pool, 4)})
    for w in sorted(gain[c]):
        cum += gain[c][w]; rows.append({'cls': c, 'lever': '+ fix ' + w, 'pool_recall': round(cum, 4)})
print('pool recall per class after fixing each reason in turn (upper bound: assumes the fixed truths enter the pool):')
ROUTE = pl.DataFrame(rows)
ROUTE
'''))
    C.append(code(r'''
wpool = sum(W_CLASS[c] * p for c, p in base.select('cls', 'pool').iter_rows())
print(f'weighted pool recall now: {wpool:.4f}  (target 0.95)')
for w in sorted({w for g in gain.values() for w in g}):
    add = sum(W_CLASS[c] * gain[c].get(w, 0.0) for c in W_CLASS)
    wpool += add; print(f'  + fix {w:36s} +{add:.4f}  ->  {wpool:.4f}')
'''))
    C.append(md(r'''
**Reading the route** (the numbers above are the evidence; this is the plan they imply)
1. **Precursor mass, reason B.** On the timsTOF hidden test it should be small (section 6.1). In train it hides
   identities from the panels and so weakens the training signal. Fix: reject outlier spectra before the median, and
   re-hypothesise the adduct when the error exceeds 30 ppm.
2. **Classes 1 and 2 beyond the mass.** Section 6.3 checks catalogue coverage and key aliasing. Where those counts are
   zero, the pool already holds the truth on high-resolution views, and the remaining class 1/2 loss is ranking
   (sections 4.1 and 8).
3. **PubChem selection, reason G.** The class-3 lever:
   * log the truth's rank over the whole window, to get the K-curve;
   * then raise K adaptively, with a cheap first-stage scorer (fingerprint + formula from the MS/MS) that keeps
     K = 1–3k candidates, and compute the expensive features only on the survivors.
4. **Ranking, sections 4.1 and 8.** MRR@25 also needs the truth in the top 25 and near the top. The V39ag GPU
   rerankers move class 3 the most.
'''))
    C.append(md('## 11. Summary (computed)'))
    C.append(code(r'''
allv = ladder(J.group_by(pl.lit('all').alias('all'))).row(0, named=True)
print(f"{J.height} training views. Truth in the pool: {allv['pool']:.3f}; in the top 100: {allv['at100']:.3f}; "
      f"in the top 25: {allv['at25']:.3f}; at rank 1: {allv['at1']:.3f}; MRR@25 {allv['mrr25']:.4f}.")
for c in ['class1', 'class2', 'class3']:
    g = WHYT.filter(pl.col('cls') == c).sort('share_of_views', descending=True)
    h = WHY_HR.filter(pl.col('cls') == c).sort('share_of_views', descending=True)
    d = DEC.filter(pl.col('cls') == c).row(0, named=True)
    print(f"{c}: Rpool {d['Rpool']:.3f}, S25 {d['S25']:.3f}, C25 {d['C25']:.3f}; largest pool loss: "
          + (f"{g['why'][0]} ({g['share_of_views'][0]:.3f} of views)" if g.height else 'none')
          + "; on high-resolution views: " + (f"{h['why'][0]} ({h['share_of_views'][0]:.3f})" if h.height else 'no pool loss'))
print(f"Alexander's 45 cases: {int(T3.filter(~pl.col('in_pool'))['median_off_30ppm'].sum())} of {int((~T3['in_pool']).sum())} absent "
      f"references have a median precursor residual above 30 ppm; present references above it: {int(T3.filter(pl.col('in_pool'))['median_off_30ppm'].sum())}.")
'''))
    C.append(md('## 12. Provenance'))
    C.append(code(r'''
for name in DATASETS:
    regenerate(name); print()
print(json.dumps({'runtime_s': round(time.monotonic() - T0, 1), 'kaggle': ON_KAGGLE, 'colab': ON_COLAB, 'polars': pl.__version__,
                  'walkthrough_sha256': hashlib.sha256((INP / 'walkthrough_examples.json').read_bytes()).hexdigest()[:16],
                  'view_truths_v2_sha256': hashlib.sha256((INP / 'view_truths_v2.parquet').read_bytes()).hexdigest()[:16],
                  'case_evidence_sha256': hashlib.sha256((INP / 'case_evidence.json').read_bytes()).hexdigest()[:16]}))
'''))
    return C


def main():
    nb = {'cells': cells(), 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                                          'language_info': {'name': 'python'}, 'colab': {'provenance': []}},
          'nbformat': 4, 'nbformat_minor': 5}
    for i, c in enumerate(nb['cells']):
        c['id'] = f'c{i:03d}'
    for c in nb['cells']:   # every code cell must parse
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), '<cell>', 'exec')
    out = HERE / 'kaggle' / SLUG; out.mkdir(parents=True, exist_ok=True)
    b = (json.dumps(nb, indent=1) + '\n').encode(); (out / 'notebook.ipynb').write_bytes(b)
    meta = {'id': f'develuse/{SLUG}', 'title': 'CASMI26 spectrum to SMILES recall', 'code_file': 'notebook.ipynb', 'language': 'python',
            'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_internet': True,
            'dataset_sources': ['develuse/casmi26-e5full-foldsafe', 'develuse/casmi26-spectrum-to-smiles-inputs'],
            'competition_sources': [], 'kernel_sources': []}
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    print(json.dumps({'status': 'BUILT', 'cells': len(nb['cells']), 'code_cells': sum(c['cell_type'] == 'code' for c in nb['cells']),
                      'sha256': hashlib.sha256(b).hexdigest()}))


if __name__ == '__main__':
    main()
