# Reproducibility audit of the V39e/V39f notebook inputs (Claude, 3 December 2026)

**Question (owner, 3 December):** can everything the notebook uses be reproduced?

**Scope:** V39e/V39f = V33a + the knownness term. It has 14 Kaggle inputs plus the competition data. The full Kaggle dependency tree was crawled through the API (kernel metadata, input lists, and URLs and checksum handling in the kernel code). Each step was checked for whether its code is in git or on Kaggle.

**Host standard** (Marie Killian, discussion 750330, 11 days ago): *"you remain responsible for ensuring that the training code and permitted data are available and that the model and final solution are reproducible, with reasonable allowance for variability due to random seeds."*

## Conclusion

Most inputs can be reproduced: their code is on Kaggle or in git, and their data come from the competition or from primary sources by link. There are **three gaps**, one of them critical, and **one documentation error**:

| # | Gap | Impact | Fix |
|---|---|---|---|
| 1 | **The FPNet v7 training script (`experiments/v24_colab_proofs_20261126/worker_node2_a5000_fpnet_v7.py`, sha256 39fa96df) is not in git.** It exists only uncommitted in the main checkout (gemini's folder), and on node2. | **Critical.** These are the fingerprint weights V39e/V39f use. Data, exclusion list, seeds and architecture are documented in `run_manifest.json`, but without the script the weights cannot be retrained. | gemini commits the folder. A retrain (A5000, about 1.8 h) can then be repeated on Kaggle GPU or Colab. |
| 2 | **`casmi26-canonical-structure-cache` is built from a third-party dataset**, `rishavae/casmi-2026-candidate-database` (PubChem shards). | Small. The cache only memoizes SMILES → (metric key, canonical SMILES); it has no candidates, query keys or predictions. Every file is sha256-checked, but only 32 rows are recomputed with RDKit. Still, this conflicts with our zero-trust rule. | Rebuild the cache from our own PubChem (`casmi26-own-pubchem`), or drop it (runtime 1.7 h against a 9 h budget). Check that the submission.csv stays byte-identical. |
| 3 | **Upstream sources without a pinned snapshot.** NPAtlas (`static/downloads`), Rhea (FTP, rolling), AlphaFill/AlphaFold API, PubChem Extras (own-pubchem, own-prior-fast). | Medium. A rerun today gives slightly different files. The outputs are fixed by hash in the driver, so runtime integrity is assured; exact rebuilding is not. Only knownness-syn-gen asserts its checksums (NCBI md5); its node2 parity showed 337 of 258,459 keys drifting. | Record the release and checksum of each downloaded file in every generator manifest (as knownness-syn-gen does). The drift is "reasonable variability"; report it. |
| D | **The source registry is incomplete.** It gives canonical-structure-cache as "competition + coconut" and leaves out rishavae. `casmi26-fresh-np-manifest` uses `pool_popularity.csv` from `dmitriigluzdov/casmi26-pubchem-popularity-prior` to select the FRESHDEV/CONFIRM cohorts. | That prior decided which 1,200 identities were held out of training (FPNet exclusion list 3,110). It is not training content, but it is a third-party dataset in the lineage, and one of the four we questioned publicly. | Record it truthfully in the registry and ASSET_PROVENANCE. Re-deriving the cohorts would change the exclusion lists and therefore the models, which is not feasible before 11-12. |

## Per input

| Input | Type | Reproducibility | Notes |
|---|---|---|---|
| competition data | host | ✅ | host data |
| casmi26-ensemble-assets | own upload (15-11) | ✅ | `project_source.zip` with code; COCONUT by URL + sha256 (`coconut_provenance.json`); training via Kaggle kernels |
| casmi26-fpnet-v7-node2-a5000-20261128 | own upload (node2 A5000) | ⚠️ gap 1 | `run_manifest.json`: trainset sha 9423f90e, exclusions 0c1b5b28, seeds 20261128/20261129, epochs 12/10; **training script not in git** |
| casmi26-knownness-syn-gen | Kaggle generator | ✅ | NCBI md5 asserted; drift measured (337 keys) |
| casmi26-own-pubchem, casmi26-own-prior-fast | Kaggle, internet | ✅/⚠️ gap 3 | PubChem FTP; checksums recorded but not asserted |
| casmi26-quantized-np-library | Kaggle, internet | ✅/⚠️ gap 3 | LOTUS from Zenodo record 19360665 (immutable); NPAtlas unversioned and **no checksum at all** |
| casmi26-bio5-m234-evidence | Kaggle, internet | ✅/⚠️ gap 3 | Rhea FTP, AlphaFold API v6, AlphaFill API; outputs pinned (m2 a898a78c, m3 76b8e632) |
| casmi26-canonical-structure-cache | Kaggle | ⚠️ gap 2 | reads `rishavae/casmi-2026-candidate-database` |
| casmi26-library-asset, -fragment-ablation-and-audit, -np-expansion-full, -audit-v4-analysis | Kaggle, internet off | ✅ | from competition data + ensemble-assets |
| casmi26-h2e-rkfix, casmi26-h2g-regularized-ranker | Kaggle (ranker training) | ✅ | kernel chains of competition data and own panels (t2u/h1 panels, audit-v4) |
| upstream: casmi26-fresh-np-manifest | Kaggle | ⚠️ D | uses `dmitriigluzdov/casmi26-pubchem-popularity-prior` for cohort selection |

## Method

The Kaggle API was crawled recursively from the 14 inputs: kernel metadata, `dataset_sources`, `kernel_sources`, `enable_internet`, and URLs and hash asserts in the kernel code. Git was checked for the build scripts named in the registry. The driver's use of the structure cache was read in `polars_catalogue_inference.load_structure_cache`. Owner's question in the forum: discussion 764288 (no reply yet, checked 3 December).
