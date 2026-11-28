# Reproduceerbaarheidsmanifest V26g (28-11-2026)

Opgesteld door Claude op verzoek van de eigenaar. Aanleiding: het antwoord van de host over prijsrecht ("you remain responsible for providing the original training code and permitted data necessary to reproduce them … within a reasonable delta"). Dit is de volledige invoerafsluiting van V26g (ref 59069202), afgeleid uit de bronregistratie in het notebook.

**Kolommen:**

- *generator*: het notebook of script in deze repo dat de bron maakt;
- *invoer*: de afhankelijkheden volgens de registratie;
- *bewijs*: run- of assetmanifest met hashes.

Alle bronnen zijn NIST-vrij volgens de vastgelegde herkomst. De trainingsdata is de wedstrijdset (`train.parquet`, sha256 9423f90e…) min de 3.110 fold-safe uitsluitingen, aangevuld met publieke bronnen: COCONUT (CC0) en PubChem (publiek domein).

| Bron | Type | Generator (code in repo) | Invoer | Bewijs |
|---|---|---|---|---|
| `casmi26-audit-v4-analysis` | Kaggle kernel | `experiments/audit_20261119/kaggle/casmi26-audit-v4-analysis/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, source:coconut | Documented own build from official competition data and recorded open sources; docs/ASSET_PROVENANCE.md |
| `casmi26-audit-v4-np-train` | Kaggle kernel | `experiments/audit_20261119/kaggle/casmi26-audit-v4-np-train/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, ensemble-assets, fragment-ablation-and-audit, canonical-structure-cache | Own harness v4 NP TRAIN panels; experiments/audit_20261119/kaggle/casmi26-audit-v4-np-train |
| `casmi26-canonical-structure-cache` | Kaggle kernel | `experiments/campaign_20261117/kaggle/casmi26-canonical-structure-cache/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, source:coconut | Documented own build from official competition data and recorded open sources; docs/ASSET_PROVENANCE.md |
| `casmi26-ensemble-assets` | local packer | `package_assets.py (+ project_source.zip inside the asset)` | competition:enveda-CASMI26-molecule-id-mass-spectra, source:coconut | assets/manifest.json (120k reference spectra, 275,810 train keys, COCONUT catalogue; independent_of_test=True) |
| `casmi26-fpnet-foldsafe-v5` | Kaggle kernel | `experiments/fpnet_20261119/kaggle/casmi26-fpnet-foldsafe-v5/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, ensemble-assets, v4-identity-list, fresh-np-manifest | Own FPNet MLP, fold-safe: 3,110 identities excluded (v4 list + fresh 1,200); experiments/fpnet_20261119/make_fpnet_jobs.py target v5; pinned in experi |
| `casmi26-fpnet-foldsafe-v5-tf` | Kaggle kernel | `experiments/fpnet_20261119/kaggle/casmi26-fpnet-foldsafe-v5-tf/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, ensemble-assets, v4-identity-list, fresh-np-manifest | Own FPNet PeakTransformer, fold-safe: 3,110 identities excluded (v4 list + fresh 1,200); experiments/fpnet_20261119/make_fpnet_jobs.py target v5-tf; p |
| `casmi26-fpnet-v7-node2-a5000-20261128` | node2 worker | `experiments/v24_colab_proofs_20261126/worker_node2_a5000_fpnet_v7.py` | competition:enveda-CASMI26-molecule-id-mass-spectra, fpnet-foldsafe-v5, fpnet-foldsafe-v5-tf | reports/fpnet_v7_node2_20261127/run_manifest.json (worker sha 39fa96df verified; train sha 9423f90e; 3,110 exclusions) |
| `casmi26-fragment-ablation-and-audit` | Kaggle kernel | `kaggle/casmi26-fragment-ablation-and-audit/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra | Documented own build from official competition data and recorded open sources; docs/ASSET_PROVENANCE.md |
| `casmi26-fresh-np-manifest` | Kaggle kernel | `experiments/fresh_np_manifest/kaggle/casmi26-fresh-np-manifest/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, ensemble-assets, source:coconut, v4-identity-list, audit-v4-np-train | Metadata-only fresh NP selection (DEV-1000 + CONFIRM-200 keys); experiments/fresh_np_manifest/select.py reads train, test adducts, coconut_catalog, v4 |
| `casmi26-h1b-nplike-llr` | Kaggle kernel | `experiments/breakthrough_20261123/kaggle/casmi26-h1b-nplike-llr/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, source:coconut, source:pubchem, own-pubchem, ensemble-assets | Own H1b Bernoulli LLR base rates + Ertl-style NP-likeness weights (own COCONUT+LOTUS+NPAtlas CC-BY-4.0 vs own PubChem); reports/h1b_nplike_llr_2026112 |
| `casmi26-h2e-rkfix` | Kaggle kernel | `experiments/audit_20261119/kaggle/casmi26-h2e-rkfix/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, audit-v4-analysis, own-prior-fast, fragment-ablation-and-audit | Own H2e ranker retrained with fix_rk (truth-row COCONUT leak removed from rk/fusion); E_spec drops coconut/rk/fusion entirely; Claude #285 verified re |
| `casmi26-h2g-regularized-ranker` | Kaggle kernel | `experiments/taxonomy_strategy_20261124/kaggle/casmi26-h2g-regularized-ranker/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, audit-v4-analysis, h2e-rkfix, own-prior-fast, fragment-ablation-and-audit, quantized-np-library | Own regularized H2g ranker (5-fold TRAIN OOF CV winner R4_extratrees: oof_wmrr=0.53403 vs R0=0.52368, Owner Rule #341 H1 overfit gap cut from +48.99%  |
| `casmi26-library-asset` | Kaggle kernel | `experiments/final_notebook/kaggle/casmi26-library-asset/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra | Documented own build from official competition data and recorded open sources; docs/ASSET_PROVENANCE.md |
| `casmi26-np-expansion-full` | Kaggle kernel | `experiments/audit_20261119/kaggle/casmi26-np-expansion-full/notebook.ipynb` | source:coconut | Own reaction enumeration; experiments/candidate_expansion/build_np_expansion.py |
| `casmi26-own-prior-fast` | Kaggle kernel | `experiments/own_assets/kaggle/casmi26-own-prior-fast/notebook.ipynb` | source:pubchem, ensemble-assets | Own PubChem rebuild; source and manifest in experiments/own_assets |
| `casmi26-own-pubchem` | Kaggle kernel | `experiments/own_assets/kaggle/casmi26-own-pubchem/notebook.ipynb` | source:pubchem | Own PubChem rebuild; source and manifest in experiments/own_assets |
| `casmi26-pad57-trimodal-node2-20261128` | node2 worker + asset packer | `experiments/pad57_a100_worldmodel_20261126/worker_node2_home_pad57.py; experiments/pad57_v26e_trimodal_20261128/prepare_asset.py` | competition:enveda-CASMI26-molecule-id-mass-spectra, v24-fpnet-v6-highres-gpu | pad57_asset_manifest.json (worker sha 682e1e27 verified; train sha 9423f90e; 3,110 exclusions) |
| `casmi26-quantized-np-library` | Kaggle kernel | `experiments/taxonomy_strategy_20261124/kaggle/casmi26-quantized-np-library/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, source:coconut, ensemble-assets, h1b-nplike-llr, own-prior-fast | Own 1-bit bit-packed multi-kingdom NP library (478,914 molecules from primary LOTUS CC-BY-4.0 + NPAtlas CC-BY-4.0 + COCONUT CC0); reports/quantized_np |
| `casmi26-v24-fpnet-v6-highres-gpu` | Kaggle kernel | `experiments/v24_kaggle_gpu_full_20261126/kaggle/casmi26-v24-fpnet-v6-highres-gpu/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, fpnet-foldsafe-v5, fpnet-foldsafe-v5-tf | Owner's high-resolution FPNet V6 asset used as the baseline model during Pad57 training; worker/source manifest and output are in reports/v24_fpnet_v6 |
| `casmi26-v4-identity-list` | Kaggle kernel | `experiments/audit_20261119/kaggle/casmi26-v4-identity-list/notebook.ipynb` | competition:enveda-CASMI26-molecule-id-mass-spectra, ensemble-assets | InChIKey14 list of harness v4 identities (exclusion keys only); experiments/audit_20261119/kaggle/casmi26-v4-identity-list |

## Status per eis

| Eis van de host | Stand |
|---|---|
| Trainings- en bouwcode beschikbaar | **20 van 20** bronnen hebben een generator in de repo |
| Toegestane data | wedstrijdset, plus COCONUT (CC0) en PubChem (publiek domein). Geen NIST of andere propriëtaire data (vastgelegde herkomst per bron). |
| Reproduceerbaar binnen een redelijke marge | **nog niet nagerekend**. Hashes van de gewichten liggen vast; een herberekening per model is de volgende stap. |
| Openbaar toegankelijk ("free and openly accessible") | **nog niet**: alle `develuse/`-bronnen zijn privé. Ze moeten vóór de einddatum openbaar zijn, met code. Controleer of de regels een eerdere datum voor externe data noemen. |

## Volgende stappen

1. **Herberekening van de gewichten**, de eis waar de host het over heeft: FPNet v5, v5-tf en v6, FPNet v7, Pad57, de rangschikkers h2e en h2g, de ranker in ensemble-assets en h1b. Per model één nieuwe trainingsrun (Kaggle- of node2-GPU) en een vergelijking met de vastgelegde metingen (bijvoorbeeld isomeer-MRR of bit-RMSE binnen ±0,005).
2. **Registratie verrijken:** de evidence-velden van de bronregistratie in nieuwe builds laten verwijzen naar de generator uit deze tabel. Voor h2e-rkfix staat er nu nog niets.
3. **Publicatiepakket:** elke bron als publieke Kaggle-dataset, met de generator als publiek notebook en een README met hashes. Plannen ruim vóór de einddatum (zie de controle hierboven).
