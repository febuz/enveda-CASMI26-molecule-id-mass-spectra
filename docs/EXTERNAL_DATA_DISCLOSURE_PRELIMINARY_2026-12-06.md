**External Data & Pretrained Model Disclosure (preliminary) — [team name]**

This is a preliminary list of the publicly available external data, pretrained models and public Kaggle assets that we
use, or may use, in our Enveda CASMI 2026 submissions. We will update this post if anything is added or dropped.

General:
* No NIST, METLIN or commercial/vendor spectral libraries, and no models trained on them. The public GNPS library
  GNPS-NIST14-MATCHES is used, or may be used, for library matching and training, as the hosts permit (#745832, #763616).
* Our own models are trained on the competition `train.parquet` only, with fold-safe exclusions.
* Our own derived datasets are rebuilt from the upstream sources below by generator notebooks (source URLs + SHA-256),
  and will be made public together with our code after the competition.

**1. Competition data**
* Enveda CASMI 2026 `train.parquet` / `test.parquet` (CC BY-NC 4.0).

**2. Open chemical databases (candidate pools, priors, evidence features)**
* PubChem (NCBI FTP, public domain): structures and a popularity prior from substance / PubMed / synonym counts.
* PubChemLite (CC BY 4.0), permitted per host discussion #751373: candidate source and annotation prior (under evaluation).
* COCONUT (CC0 1.0) and LOTUS (CC BY 4.0). COCONUT is permitted per host discussion #756064.
* NPAtlas, permitted per host discussion #756064.
* ChEBI (CC BY 4.0) and the LIPID MAPS Structure Database (CC BY 4.0), permitted per #756064: candidate pool (under
  evaluation); LMSD also feeds our biological-evidence feature.
* Rhea (rhea-reaction-smiles, rhea2ec, rhea2uniprot_sprot; CC BY 4.0), AlphaFold DB v6 (CC BY 4.0) and AlphaFill 2.1.1,
  for a biological-evidence feature.

**3. Open MS/MS spectral libraries (NIST-clean)**
* GNPS public spectral libraries, with record-level provenance, including GNPS-NIST14-MATCHES (permitted per #745832,
  #760376, #763616). CC BY-NC-SA builds are permitted for prize-eligible solutions per host rulings #750330 and #760376.
* MassBank public releases (per-record licences; ND records excluded).
* MSnLib (Zenodo record 21105617), used only to define an evaluation stratum, not as an inference input.
* Public Kaggle builds of these, pinned by SHA-256:
  * taeyangg4/casmi26-extlib-gnps-full (CC BY-NC-SA 4.0);
  * samartalwar/casmi-2026-spectral-library-massbankharmonized (CC BY-NC-SA 4.0).

**4. Pretrained models and forward simulators**
* UltraMS-Unsupervised (Hugging Face dsadd4/UltraMS-Unsupervised, revision ecf8d528, Apache-2.0) and the `ultrams`
  wheel (PyPI). We train our own heads on `train.parquet`.
* UltraMS-Search (Hugging Face dsadd4/UltraMS-Search, revision 669ac09d, Apache-2.0).
* DreaMS (Hugging Face roman-bushuiev/DreaMS, revision c81a6276, TorchScript embedding model; MIT). Permitted per host
  discussions #745604 and #748882.
* ICEBERG 2.1 and GLACIER (ms-pred, MIT; MassSpecGym checkpoints), via ahmedberatozer/casmi26-iceberg and
  ahmedberatozer/casmi26-glacier. Permitted per #742991 and #751373.
* FPNet fold-safe checkpoints and training code (dmitriigluzdov/casmi26-fold-safe-fpnet). We also train our own FPNet
  variants on `train.parquet` only.
* FraGNNet (github.com/FraGNNet, BSD-2-Clause code), trained by us on `train.parquet` only.
* FIORA (github.com/BAMeScience/fiora, MIT), under evaluation.
* MIST MassSpecGym checkpoints (Zenodo record 23303289, MIT, training code github.com/samgoldman97/mist), permitted per
  #751373 and #742991; under evaluation.
* JESTR (github.com/HassounLab/JESTR, MIT) with its released MassSpecGym-trained weights, permitted per #750330
  (public checkpoint, training code and permissible data); under evaluation.

**5. Other public Kaggle assets**
* ishankarnick/casmi26-vt0, casmi26-vtlp and casmi26-vtpid (virtual natural-product tier), with the code
  ishankarnick/casmi26-vt-training-code (MIT).
* dmitriigluzdov/casmi26-natural-product-panel-benchmark (validation only, not an inference input).
* metric/rdkit-2026-3-3-wheel (the official metric RDKit 2026.03.3, BSD-3-Clause).

**6. Software**
* PyTorch, DGL, LightGBM, H2O-3 (XGBoost), XGBoost, scikit-learn, NumPy, SciPy, Polars, PyArrow, RDKit.
