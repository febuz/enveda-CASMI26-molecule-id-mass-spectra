# DRAFT — External data & pretrained model disclosure (for the owner to review and post)

Status: draft written by Claude on 06-12-2026 from the frozen source registries:
* V39aa: `experiments/arm_deploy_20261206/kaggle/casmi26-v39aa-v39s-e1s-gate`, cell 4;
* V39v: `experiments/v39v_library_evidence_20261205/.../source_registry.json`;
* `experiments/registry/third_party_allowlist.json`.

Not posted. Posting is the owner's decision, from the owner's own account. Items marked **CHECK** need a confirmation
first.

Why now:
* Several teams posted disclosures before the 7 December 23:59 UTC entry/merger cutoff.
* The pinned host thread "Clarification regarding permitted external data sources" may ask for one. Claude could not
  read it without a login.

---

**External Data & Pretrained Model Disclosure — [team name]**

We list below the publicly available external data, pretrained models and public Kaggle assets that are used, or may be
used, in our Enveda CASMI 2026 submissions.

The common rules:
* All our own assets are rebuilt from the upstream sources by generator notebooks, with source URLs and SHA-256
  checksums.
* No NIST, METLIN or commercial/vendor spectral libraries are used.
* NIST-derived records (for example GNPS-NIST14-MATCHES) are excluded at runtime.

**1. Competition data**
* Enveda CASMI 2026 `train.parquet` / `test.parquet` (CC BY-NC 4.0).

**2. Open chemical databases (structure catalogues, candidate pools, priors)**
* PubChem (NCBI FTP, public domain). Own rebuild of structures and a popularity prior from substance/PubMed/synonym
  counts.
* COCONUT (CC0 1.0).
* LOTUS (CC BY 4.0).
* NPAtlas. **CHECK licence:** our registry says CC BY 4.0, other teams cite CC BY-NC 4.0. CC BY-NC is permitted per
  host discussions #750330 and #745615; NPAtlas is permitted per #756064.
* Rhea (rhea-reaction-smiles, rhea2ec, rhea2uniprot_sprot; CC BY 4.0), AlphaFold DB v6 (CC BY 4.0) and AlphaFill 2.1.1.
  Used for an own biological-evidence feature. **CHECK the AlphaFill licence.**

**3. Open MS/MS spectral libraries (NIST-clean)**
* GNPS public spectral libraries, with record-level provenance; GNPS-NIST14-MATCHES excluded. Host rulings 760376 and
  763616.
* MassBank (MassBank-data public releases, per-record licences; ND records excluded).
* Kaggle builds of these, used as pinned inputs (SHA256-checked):
  * taeyangg4/casmi26-extlib-gnps-full (CC BY-NC-SA 4.0);
  * samartalwar/casmi-2026-spectral-library-massbankharmonized (CC BY-NC-SA 4.0).

**4. Pretrained models and forward simulators**
* UltraMS-Unsupervised (Hugging Face dsadd4/UltraMS-Unsupervised, revision ecf8d528, Apache-2.0) and the `ultrams`
  wheel (PyPI).
* UltraMS-Search (Hugging Face dsadd4/UltraMS-Search, revision 669ac09d, Apache-2.0). **CHECK:** the authors do not
  state its training set. See the note at the end.
* ICEBERG 2.1 and GLACIER (ms-pred, MIT; MassSpecGym checkpoints), via ahmedberatozer/casmi26-iceberg and
  ahmedberatozer/casmi26-glacier. Permitted per #742991 and #751373.
* FPNet fold-safe checkpoints and training code (dmitriigluzdov/casmi26-fold-safe-fpnet), after our own evaluation.
  We also train our own FPNet variants on `train.parquet` only.
* FraGNNet (BSD-2-Clause code, github.com/FraGNNet). Our own training on `train.parquet` only. Potential use.
* FIORA (MIT, github.com/BAMeScience/fiora). Potential use.
* **CHECK, if adopted:** DreaMS ssl_model.ckpt (MIT; permitted per #745604 and #748882).

**5. Other public Kaggle assets**
* ishankarnick/casmi26-vt0, casmi26-vtlp and casmi26-vtpid: virtual natural-product tier, code
  ishankarnick/casmi26-vt-training-code (MIT).
* dmitriigluzdov/casmi26-natural-product-panel-benchmark: validation only, not an inference input.
* metric/rdkit-2026-3-3-wheel: the official metric RDKit 2026.03.3 (BSD-3-Clause).

**6. Software**
* PyTorch, LightGBM, scikit-learn, NumPy, SciPy, Polars, PyArrow, RDKit, DGL.

---

**Note for the owner (not part of the post).**
* UltraMS-Search is the only source with an unstated training set. It runs under the owner exception: at most 1 of the
  2 final selections.
* DreaMS is explicitly permitted by the host (#745604, #748882) and would give a kNN channel without that caveat.
* Codex's V39v sources (GNPS/MassBank, and MetaCyc evidence if used in a submission) should be confirmed by codex
  before posting. **CHECK MetaCyc:** its data files are licence-gated, so they may not be "equally accessible at no
  cost". Leave MetaCyc out unless it is actually used in a candidate submission.
