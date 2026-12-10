# Unified CASMI26 notebook (M1-M9 + BIO lane)

`casmi26_unified_m1_m9.ipynb` is generated from `src/part1..5.py` by `python notebooks/unified_m1_m9/src/build.py` (60 cells, no stored outputs).

## Where to run
* **Colab:** [open in Colab](https://colab.research.google.com/github/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/ccr-64a96748-e3qtj3/notebooks/unified_m1_m9/casmi26_unified_m1_m9.ipynb) (private repo: allow Colab's GitHub access). Add a Colab secret `KAGGLE_API_TOKEN`; cell 2 installs the pinned packages and downloads the competition data plus the own datasets once to `/content/input`.
* **Own machine:** `CASMI_FETCH=1 KAGGLE_API_TOKEN=... jupyter nbconvert --execute --to notebook notebooks/unified_m1_m9/casmi26_unified_m1_m9.ipynb` (or `~/.kaggle` credentials). Inputs go to `./casmi_input`.
* **Kaggle:** attach the competition and the datasets listed in `OWN_DATASETS` (cell 2); nothing is downloaded there.

## Real data only
There is **no synthetic mode and no fallback**. Without the inputs, cell 5 stops with `FileNotFoundError ... there is no synthetic fallback`.
Required under `CASMI_INPUT` (default `/kaggle/input`; Colab/local: fetched by cell 2): `train.parquet` (columns `normalized_smiles, adduct, precursor_mz, ms2_mzs, ms2_normalized_intensities`),
`training_candidate_catalog.parquet` (`smiles, mass`), the V39 NP library (`kingdom_mask.npy` + `meta.parquet`) and, with `bio_flags=11100`,
`m2_enzyme_orthology.parquet` / `m3_molecule_alphafold.parquet`. Optional: a `*structure_cache*.parquet` (`smiles, metric_key, canonical_smiles`).
Env: `CASMI_PROFILE` (`own_only`|`trackb_public`), `CASMI_N_QUERIES` (dev queries, default 2000), `CASMI_WRITE_SUBMISSION=1` (rerun only, pinned RDKit 2026.03.3 required).

## Conventions taken from the private source repository
Ranking unit = query (`molecule_id`); identity = `metric_key` (RemoveStereochemistry -> canonical tautomer -> InChIKey[:14]); metric = **MRR@25**;
submission = `molecule_id` + up to 25 SMILES joined by `;`, unique per `metric_key`; molecule-split everywhere (held-out identities masked from the library, ridge, neighbours and rules).

## Debugging cell by cell
Every code cell from 3 on runs inside the harness of cell 2 (`with CELL(n, title):`, added by `src/build.py`; the cell body is only indented).
Per cell you get a header, structured intermediate output (`-> key=value`), the time and peak memory, and on failure the cell number, the error and the last good cell.
Earlier state stays intact, so in Jupyter/Colab you fix the cause and re-run only that cell. Every record also goes to `WORK/trace.jsonl`, `WORK/cell_trace.csv` and `audit.json`.

| switch | effect |
|---|---|
| `CASMI_DEBUG=1` | small sizes everywhere (120 queries, 2 folds, small QM/M7/M9 budgets) for a fast end-to-end pass |
| `CASMI_STOP_AFTER=N` | stop cleanly after cell N |
| `CASMI_SKIP_MISSING_OWN=1` | debug only: a cell whose own asset is missing is SKIPPED and recorded instead of stopping; such a run never writes a submission |

Headless runner (same cells, one namespace): `python src/run_cells.py --list`, `python -i src/run_cells.py --to 45 --debug` (then inspect the state),
`python src/run_cells.py --debug --skip-missing-own`, `--pdb` for a post-mortem in the failing cell.
Inspection helpers: `peek_query(qid)` (cell 9: spectrum, adduct, list, truth position by mass error), `m9_peek(qid)` (cell 45: formula ranking, channels,
truth rank in natural and score order, top of the list), `CELL.table()` (all cell records so far).

## M7: seven frameworks and the reduction funnel
Chemical, physical, quantum-mechanical, electronic-structure, stoichiometric, stability/energy, spectral consistency. Each concrete test has one rule ID in one framework; only applicable hard FAILs remove candidates; missing evidence is UNKNOWN or NOT_APPLICABLE. Cell 37 reports per population (retrieved lists and generated candidates, never mixed): N0, sequential Nj with conditional survival, union F = N0 - N7, unresolved U, R = 100(1 - N7/N0)% with the range [F/N0, (F+U)/N0], order dependence and 1/k (Shapley) attribution, plus truth retention. Written to `m7_funnel.json` and `audit.json`. No reduction percentage exists until that cell has run on real data.

## M8 and M9
* **M8 = SNAS** (confirmed by the owner, 8 Dec 2026): analogue support through spectral neighbours in the training library (monograph ch. 120 section 4). The decision layer (routing/abstention) is a separate policy, not M8.
* **M9 = top-100 candidate construction with energy-aware chemistry** (owner, 8 Dec 2026). Design and measurement plan: [`TOP100_KANDIDAATCONSTRUCTIE.md`](TOP100_KANDIDAATCONSTRUCTIE.md). Cells 43-45: MS2-only formula engine, channels A (catalogue), B (SNAS neighbours), C (predicted fingerprint), D (biosynthetic generation), E (de-novo, gated, empty until a licensed backend is attached), validity/SMILES gate, quota + listwise pre-ranker, energy/adduct features, and `m9_recall.json` (truth never forced; D1 catalogue as-is, D2 truth removed). Cell 60 adds an end-to-end dev MRR@25 on M9 lists and uses M9 lists for the hidden test.

## Status
* Verified in this repo without any data (`python notebooks/unified_m1_m9/src/test_unified.py` (with RDKit 2026.03.3)): 60 cells, all compile, no undefined names, fail-fast without inputs, metric-identity invariants (stereo/tautomer), descriptors, generator recovery of a methylation, status algebra, slot neutrality, profile gate.
* **Not run on real data**: everything that touches spectra (M1, M3-M5, M8, fusion, CV, ablation, audit). First real run happens on Kaggle; expect to fix schema details there. Scores are dev-CV on a sample of train identities, never leaderboard scores; the 0.70 target stays `NOT_PROVEN` until measured.
* Untested adapters/paths are listed in `audit.json -> untested` (DreaMS/UltraMS/FPNet, ICEBERG/GLACIER, Track B CSV, CUDA, hidden-test path). QM-1 uses GFN2-xTB via `tblite` (checked here on caffeine: gap 3.36 eV); on Kaggle the tblite wheel must be attached offline, otherwise QM-1 stays UNKNOWN.

## Profiles and provenance
`own_only` (default) raises on any third-party source. `trackb_public` admits Track B only as the ranked-list output of the verbatim public notebooks (never copied code); several of its components are CC BY-NC-SA 4.0 / NC. Track tags (`A`, `B`, `S`, `R`) follow datamodel v1; licences marked `verified=False` need owner confirmation.
