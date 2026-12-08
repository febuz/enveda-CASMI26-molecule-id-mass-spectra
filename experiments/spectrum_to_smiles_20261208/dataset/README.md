# CASMI26 spectrum-to-SMILES inputs (develuse/casmi26-spectrum-to-smiles-inputs)

Small inputs for the notebook `develuse/casmi26-spectrum-to-smiles-recall`. It follows training spectra from spectrum to
candidate SMILES and measures where recall is lost. Built by Claude on 8 December 2026. No pandas anywhere.

| file | what | regenerate with |
|---|---|---|
| walkthrough_examples.json | 27 worked views (R3DEV/FRESHDEV; 2 per class × outcome, sha256 order). Each has its exact training spectra (train.parquet rows), the truth (SMILES, formula, mass) and the top-25 candidates by the panel `baseline` (+ the truth row). | `experiments/spectrum_to_smiles_20261208/make_s2s_inputs.py` (node2, CPU, ~5 s). Inputs: e5full panels (develuse/casmi26-e5full-foldsafe), the r3/s1v7 view-to-spectrum group files, competition train.parquet, develuse/casmi26-own-pubchem |
| view_truths.parquet | All 4,437 views. Pool facts (in pool, truth rank, channel counts), precursor errors of the view's spectra, truth SMILES/formula/mass, and whether the truth key is in the own pool or the own PubChem index, plus the PubChem window size. | `experiments/spectrum_to_smiles_20261208/make_s2s_view_truths.py` (node2, CPU) on the same inputs + own_pool_popularity.csv (develuse/casmi26-own-prior-fast) |
| view_truths_v2.parquet | view_truths.parquet plus the pipeline facts: the median neutral mass of the view's spectra computed with the harness's numeric_contract, its error against the truth, the truth's metric key, and whether the truth is in the engine catalogue (training_candidate_catalog + COCONUT) inside the ±30 ppm window. | `experiments/spectrum_to_smiles_20261208/augment_s2s_pipeline_facts.py` on view_truths.parquet (node2, CPU, ~100 s; numeric_contract sha256 48f93baf…, ensemble_assets) |
| recall_ladder_v1.json | recall(C) of Codex release_v1 (PubChem legacy CIDs + COCONUT, 2.1 M structures) on train identities | `experiments/nontb_l2tims_20261208/recall_ladder_v1.py` on node2 `casmi_data_production_20261208/release_v1` |
| alexander_review_20261208.json, ALEXANDER_REVIEW_20261208.md | Alexander (node2 council-27b) review of the 45 R3DEV cases, with Codex's verified facts and corrections | PR #145 (main 944ff79), `docs/paper_review_20261208/` |
| case_evidence.json | the 45-case receipt the review was given (sha256 63d4eddd…) | PR #143 (main 5978133), `docs/paper_review_20261208/collect_cases.py` |
| v39ag_report_a5000_nofix.json | V39ag identity-CV report (train/val MRR@25 per fold, OOF per class, FRESHDEV) | Kaggle notebook develuse/v39ag-fx-research (`experiments/v39ag_gpu_top100_20261208/build_fx_research.py`), node2 A5000 run |

The repository is febuz/enveda-CASMI26-molecule-id-mass-spectra (private until 13-12-2026). Its source registry treats
competition-derived files as `excluded_by_documented_lineage` (no NIST).
