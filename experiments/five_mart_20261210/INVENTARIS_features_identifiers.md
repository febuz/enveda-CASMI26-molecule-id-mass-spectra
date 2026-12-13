# Inventaris: features en identifiers per dataset (5mart fase 1, 10-12-2026)

Bron: de Kaggle CPU-probe `develuse/casmi26-5mart-inventory-probe`. Die mount precies de inputs van Safe v3 en de 15 nieuwe datasets, de runtimeweergave.
Kolomniveau: `inventory_columns.csv`, 23759 rijen. De sleutelniveaus volgen DATAMODEL_V1 §1. Joins tussen niveaus lopen altijd via de structurenbrug, nooit via de aanname ik14_std = metric_key: die verschillen in 4,93% van de PubChem-laag.

| dataset | rol | inhoud | in Safe v3 / laatste 6 | bestanden | tabellen | rijen (tabellen) | GB | identifiers per sleutelniveau | featurekolommen |
|---|---|---|---|---|---|---|---|---|---|
| casmi26-atlas-fetch-20261205 | feature (forward spectra) | ICEBERG/GLACIER per structure | ja | 18867 | 0 | 0 | 0.17 | - | 0 |
| casmi26-audit-v4-analysis | model (rankers) | final_config.json, winner R+fp | ja | 23 | 0 | 0 | 0.02 | - | 0 |
| casmi26-bio5-m234-evidence | feature (BIO5) | enzyme orthology, AlphaFold | ja | 14 | 8 | 111,383 | 0.02 | ik14_std: ik14 | 70 |
| casmi26-canonical-structure-cache | identity (T1) | canonical structure cache | ja | 541 | 532 | 3,122,851 | 0.08 | mass: mass; metric_key: metric_key; smiles (not a key): canonical_smiles, smiles | 1 |
| casmi26-e5full-foldsafe | training panels | E5/E6 training; never at inference | ja | 12 | 10 | 3,504,473 | 0.51 | evaluation-only: label; mass: mass; metric_key: cand_key, key; query_id: _group, mid | 91 |
| casmi26-ensemble-assets | candidate source + library | references.parquet, coconut_catalog, RDKit wheels, validation manifest | ja | 33 | 8 | 908,060 | 0.20 | evaluation-only: label; formula: formula, molecular_formula; ik14_std: inchikey14; ion: adduct, ionization_mode; mass: mass, precursor_mz; metric_key: key; query_id: molecule_id; smiles (not a key): normalized_smiles, smiles; spectrum_row_id: row_id | 26 |
| casmi26-fpnet-v7-node2-a5000-20261128 | model (FPNet) | query fingerprint probabilities | ja | 9 | 0 | 0 | 0.19 | - | 0 |
| casmi26-fragment-ablation-and-audit | model (E5 PROD) | experimental_ranker.txt | ja | 1305 | 22 | 60,451 | 0.15 | evaluation-only: label; formula: molecular_formula; ik14_std: inchikey14; ion: adduct, ionization_mode; mass: mass, precursor_mz; metric_key: key; query_id: molecule_id; smiles (not a key): "Smiles", SMILES, normalized_smiles; spectrum_row_id: row_id | 206 |
| casmi26-h2e-rkfix | model (E5 H2e) | E_bal / E_spec rankers | ja | 18 | 0 | 0 | 0.01 | - | 0 |
| casmi26-h2g-regularized-ranker | model (E5 R4) | extra-trees rankers | ja | 45 | 0 | 0 | 0.01 | - | 0 |
| casmi26-library-asset | library features | cap-3 library for analog/CSI | ja | 8 | 1 | 1,024,873 | 0.75 | ik14_std: inchikey14; ion: ionization_mode; smiles (not a key): normalized_smiles; spectrum_row_id: row_id | 1 |
| casmi26-library-asset-all | library features | all 2.54M reference spectra (direct match) | ja | 13 | 1 | 2,539,608 | 1.86 | ik14_std: inchikey14; ion: ionization_mode; smiles (not a key): normalized_smiles; spectrum_row_id: row_id | 1 |
| casmi26-np-expansion-full | candidate source | one-step biotransformation expansion | ja | 26 | 20 | 2,764,724 | 0.07 | formula: formula; mass: mass; smiles (not a key): smiles | 3 |
| casmi26-own-prior-fast | feature (prior) | own pool popularity | ja | 8 | 2 | 754,296 | 0.08 | cid: pubchem_cid; ik14_std: inchikey14, std_ik14; metric_key: metric_key; smiles (not a key): smiles | 11 |
| casmi26-own-pubchem | candidate source (T1) | own PubChem layer 102.8M + popularity | ja | 47 | 41 | 103,535,016 | 2.99 | cid: cid, pubchem_cid; ik14_std: ik14, inchikey14, std_ik14; mass: mono_mass; metric_key: metric_key; smiles (not a key): smiles | 13 |
| casmi26-quantized-np-library | feature (BIO5) | NP library + kingdom mask | ja | 19 | 1 | 478,914 | 0.30 | ik14_std: ik14; smiles (not a key): smiles | 0 |
| casmi26-tb-scorer-l2tims | model (neural channel) | L2_tims two-tower scorer | ja | 5 | 0 | 0 | 0.11 | - | 0 |
| casmi26-ultrams-head-20261206 | model (UltraMS, S-tag) | U-head | ja | 5 | 0 | 0 | 0.11 | - | 0 |
| casmi26-ultrams-unsup-fetch | feature (UltraMS) | unsupervised fetch | ja | 7 | 0 | 0 | 0.83 | - | 0 |
| casmi26-v40a-panel-weights | model (panel) | kept_features, lgb_p2, xgb_p2 | ja | 4 | 0 | 0 | 0.00 | - | 0 |
| competition | host data | T2 spectra, T5 labels (train), test fixture | ja | 3 | 3 | 2,540,821 | 3.04 | formula: molecular_formula; ik14_std: inchikey14; ion: adduct, adduct_orig, ionization_mode; mass: precursor_mz; query_id: molecule_id; smiles (not a key): normalized_smiles, smiles; spectrum_row_id: spectrum_id; structure_key (27): inchikey | 10 |
| casmi26-arm-e1s-20261206 | model (E1S gate) | V39aa arm | **nee** | 6 | 0 | 0 | 0.00 | - | 0 |
| casmi26-c104-ranking-fixture | evaluation fixture | c104 ranking fixture | **nee** | 8 | 6 | 11,235 | 0.00 | metric_key: cand_key; query_id: _group | 27 |
| casmi26-catalog-fp-20261207 | candidate source (vt0-derived) | 9.02M single-step derivatives + Morgan-4096 (not in last 6) | **nee** | 4 | 1 | 9,021,886 | 4.86 | mass: exact_mass; smiles (not a key): smiles | 2 |
| casmi26-control-stereo-production-20261208 | provenance | source registry, artifacts, evidence assertions (not in last 6) | **nee** | 907 | 903 | 11,118,323 | 0.86 | cid: cid, pubchem_cid; ik14_std: ik14; mass: mono_mass; smiles (not a key): legacy_smiles, smiles, source_smiles | 66 |
| casmi26-fgn-env-p-20261206 | environment | FraGNNet env | **nee** | 7 | 0 | 0 | 3.25 | - | 0 |
| casmi26-m2-stereo-production-20261208 | identity (T1, stereo) | M2 chemical structures (not in last 6) | **nee** | 452 | 449 | 4,239,933 | 0.44 | formula: formula; metric_key: metric_key; query_id: molecule_id; smiles (not a key): cxsmiles, isomeric_smiles, source_smiles; structure_key (27): full_inchikey | 21 |
| casmi26-m3-stereo-production-20261208 | feature (fingerprints) | M3 paired fingerprints (not in last 6) | **nee** | 227 | 224 | 4,195,196 | 0.26 | - | 7 |
| casmi26-m4-stereo-production-20261208 | feature (taxonomy) | M4 source chemical taxonomy (not in last 6) | **nee** | 228 | 225 | 3,642,993 | 0.33 | - | 15 |
| casmi26-mass-factory-stereo-pilot | pilot | T1-T4 sample | **nee** | 49 | 42 | 10,042 | 0.00 | formula: formula; ion: adduct; mass: exact_mass, precursor_mz; metric_key: metric_key; query_id: query_id; representation_key: representation_key; smiles (not a key): isomeric_smiles, source_smiles; spectrum_row_id: source_row_id; structure_key (27): structure_key | 20 |
| casmi26-search-library-20261206 | feature (UltraMS Search, S-tag) | kNN library | **nee** | 7 | 0 | 0 | 1.05 | - | 0 |
| casmi26-tb-scorer-ltims | model (neural channel) | Ltims scorer (not in last 6) | **nee** | 5 | 0 | 0 | 0.05 | - | 0 |
| casmi26-ultrams-evidence-20261206 | provenance | evidence chain | **nee** | 4 | 0 | 0 | 0.00 | - | 0 |
| casmi26-v30-rich-readiness | evaluation fixture | readiness TRAIN | **nee** | 8 | 4 | 35,212 | 0.00 | evaluation-only: label; formula: formula, molecular_formula; ik14_std: inchikey14; ion: adduct, adduct_orig, ionization_mode; mass: mass, precursor_mz; metric_key: cand_key, key; query_id: gid, mid; smiles (not a key): cand_smiles, normalized_smiles, source_smiles; spectrum_row_id: spectrum_row_id; structure_key (27): inchikey | 84 |

## Sleutelniveaus per dataset (voor de datapreparatie)

* **cid**: casmi26-control-stereo-production-20261208, casmi26-own-prior-fast, casmi26-own-pubchem
* **ik14_std**: casmi26-bio5-m234-evidence, casmi26-control-stereo-production-20261208, casmi26-ensemble-assets, casmi26-fragment-ablation-and-audit, casmi26-library-asset, casmi26-library-asset-all, casmi26-own-prior-fast, casmi26-own-pubchem, casmi26-quantized-np-library, casmi26-v30-rich-readiness, competition
* **metric_key**: casmi26-c104-ranking-fixture, casmi26-canonical-structure-cache, casmi26-e5full-foldsafe, casmi26-ensemble-assets, casmi26-fragment-ablation-and-audit, casmi26-m2-stereo-production-20261208, casmi26-mass-factory-stereo-pilot, casmi26-own-prior-fast, casmi26-own-pubchem, casmi26-v30-rich-readiness
* **query_id**: casmi26-c104-ranking-fixture, casmi26-e5full-foldsafe, casmi26-ensemble-assets, casmi26-fragment-ablation-and-audit, casmi26-m2-stereo-production-20261208, casmi26-mass-factory-stereo-pilot, casmi26-v30-rich-readiness, competition
* **representation_key**: casmi26-mass-factory-stereo-pilot
* **spectrum_row_id**: casmi26-ensemble-assets, casmi26-fragment-ablation-and-audit, casmi26-library-asset, casmi26-library-asset-all, casmi26-mass-factory-stereo-pilot, casmi26-v30-rich-readiness, competition
* **structure_key (27)**: casmi26-m2-stereo-production-20261208, casmi26-mass-factory-stereo-pilot, casmi26-v30-rich-readiness, competition

Controle tegen de schemas van Codex: 15 datasets, met dezelfde bestandsnamen waar overlap is.
