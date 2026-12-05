# Replication map for the V33a / V39m / V39n / V39o line (2026-12-04)

Owner rule, 04-12: "each work needs to be replicatable in the final submission … All notebooks that replicate them need to be referenced along the cells that utilize the sets." Issue #15.

**Method.**
- The direct inputs come from the V39n notebook (`experiments/v39n_pubchem_filter_20261204/kaggle/casmi26-v39n-v39m-pubchem-fp-filter`). V33a, V39m and V39o have the same input set.
- The upstream lineage was crawled recursively over the `kernel_sources` of every input kernel: 29 kernels in total.
- Machine-readable output: `reports/replication_map_20261204/lineage.json`.

## Direct inputs, the cells that use them, and how each is rebuilt

| Input | Used in cell (variable) | Rebuilt by | Source in git? | Upstream third-party input | Status |
|---|---|---|---|---|---|
| competition `enveda-CASMI26-molecule-id-mass-spectra` | cell 2 (`TEST`) | host | – | – | ok |
| `develuse/casmi26-ensemble-assets` (dataset) | cell 3 (`PINNED` RDKit wheel; `ASSETS` catalogue/references) | `project_source/` inside the dataset (`prepare_full.py`, `src/precompute.py`, …) | partly | COCONUT CC0 (provenance json) | ok; link the build scripts in git |
| `develuse/casmi26-fpnet-v7-node2-a5000-20261128` (dataset) | cell 3 (`FPNET_V7`); casmi_final `fp_probabilities` | `worker_node2_a5000_fpnet_v7.py` (sha 39fa96df), node2 | **no** (untracked in the shared checkout under `experiments/v24_colab_proofs_20261126/`) | – | **GAP G1** |
| `develuse/casmi26-canonical-structure-cache` | cell 3 (`CACHE`); `load_structure_cache` | Kaggle kernel of the same name | yes (`experiments/campaign_20261117/kaggle/…`) | **`rishavae/casmi-2026-candidate-database`** | **GAP G2** |
| `develuse/casmi26-library-asset` | cell 3 (`LIB`) | Kaggle kernel | no | – | G5 |
| `develuse/casmi26-fragment-ablation-and-audit` | cell 3 (`MODEL`, frozen fragment ranker e82e3775) | Kaggle kernel | yes (`kaggle/casmi26-fragment-ablation-and-audit`) | – | ok |
| `develuse/casmi26-audit-v4-analysis` | cell 3 (`RANKER`, final_config + R+fp rankers) | Kaggle kernel (+ audit-v4 np-eval/np-train/fpscore) | no | – | G5 |
| `develuse/casmi26-h2e-rkfix` | cell 3 (`H2E`) | Kaggle kernel; `experiments/hybrid_campaign_20261123/h2e_rkfix.py` | script yes, notebook no | via the panels lineage, see below | G5 |
| `develuse/casmi26-h2g-regularized-ranker` | cell 3 (`E5R4`) | Kaggle kernel | no | via the panels lineage | G5 |
| `develuse/casmi26-own-prior-fast` | cell 3 (`OWN_POPF`, `PPF`) | Kaggle kernel; `experiments/own_assets/build_own_prior*.py` | script yes | via canonical-structure-cache → **rishavae** | G2 |
| `develuse/casmi26-own-pubchem` | cell 3 (`PCLD`, X7 PubChem layer) | Kaggle kernel (NCBI FTP) | script yes (`experiments/own_assets`) | – | ok |
| `develuse/casmi26-np-expansion-full` | cell 3 (`EXPS`) | Kaggle kernel; `experiments/candidate_expansion/build_np_expansion.py` | script yes | – | ok |
| `develuse/casmi26-quantized-np-library` | cell 3 (`BIO5_NP`) | Kaggle kernel | no | via `casmi26-fresh-np-manifest` → **`dmitriigluzdov/casmi26-pubchem-popularity-prior`** | **GAP G3** |
| `develuse/casmi26-bio5-m234-evidence` | cell 3 (`BIO5_M234`, sha-asserted) | Kaggle kernel (Rhea, Swiss-Prot, AlphaFold DB, AlphaFill) | no | via quantized-np-library → G3 | G3/G5 |

Every variable in cell 3 is passed to the driver in cell 5 (the `args` list). Cell 4 is the frozen source registry.

## Gaps (to close before the final selection, 11-12)

- **G1 (critical).** The FPNet v7 training script is not in git.
  - The file exists, untracked, with the correct sha 39fa96df. Its author is gemini (#1424), who was asked again on 04-12.
  - Fix: commit it as-is, and reference it in the cells above.
- **G2.** The third-party dataset `rishavae/casmi-2026-candidate-database` sits in the lineage of `canonical-structure-cache`, and through it in `own-prior-fast`. It is **not on the allowlist**.
  - It is a memoisation only (SMILES → metric key), so outputs should be byte-identical without it.
  - Fix: rebuild the cache from our own catalogue and PubChem, or drop it. Then prove a byte-identical submission on the same inputs.
- **G3.** The third-party dataset `dmitriigluzdov/casmi26-pubchem-popularity-prior` sits in the lineage of `casmi26-fresh-np-manifest`, and through it in quantized-np-library and BIO5.
  - It was used to *select* evaluation/exclusion identities, not as training content.
  - It is **not on the allowlist**: only `dmitriigluzdov/casmi26-fold-safe-fpnet` and `-natural-product-panel-benchmark` are.
  - Owner decision needed: either allowlist it as provenance-only, with a build path, or re-derive the selection with our own NCBI prior.
- **G4.** Our guard (`no_third_party_dataset`) only checks the notebook's direct `dataset_sources`. G2 and G3 reach submissions through `kernel_sources` and are not seen.
  - Proposal: a lineage check, this crawl, as an extra guard input. That is a canonical-guard change, so it needs review and the owner.
- **G5.** Nine input kernels have their notebook only on Kaggle, not in git.
  - For the final: export every lineage notebook (29 in total) to git at the version used, and reference them per cell (this map).

## FRESHDEV alias leak (related, from the 04-12 leak audit)

12 of the 300 FRESHDEV identities appear in train under a different InChIKey14 that is not excluded. The next exclusion manifest must use the metric key and include aliases (AUDIT 7f25a9a).
