# Discussion scan 06-12: permitted external sources not yet in our plan

**Owner question (06-12):** do the latest discussion posts name permitted data or models that we have not yet built
into our plan?

**Method**
* The Kaggle discussion API returns 403 for our token, and the discussion list page renders empty. Each topic page was
  therefore rendered on its own (headless, read-only):
  * the known host-ruling threads: 741359, 742991, 745072, 745604, 745832, 748882, 750330, 751373, 756064, 756893,
    760376, 761460, 762314, 763616, 764288, 764460;
  * three team disclosures found in thread 750330: 765106, 765210, 765470;
  * the `/rules` page.
* The metadata of the 11 highest-scoring public notebooks (LB 0.522–0.524) was read via `kaggle kernels pull -m`.
* A source counts as **host-permitted** only if a host reply says so. A participant's paraphrase or a team disclosure
  does not count.

## A. Host-permitted and not in our pipeline: candidates for the plan
| Item | Host ruling | Our status | Possible use |
|---|---|---|---|
| **MIST** MassSpecGym checkpoints (Zenodo 23303289, MIT, training code public; Kaggle packaging `ahmedberatozer/casmi26-mist-msg-v1`) | 751373: "yes allowed"; 742991: MassSpecGym and permissively licensed models trained on it are "fair game" | Run functionally 16–17 Nov (`archive/.../campaign_20261117/competition_mist_gpu.py`); no chemical lift measured; not one of the 11 models | Fingerprint channel M (Tanimoto on the top-60), via a PREREG addendum before reading. A6000 after the current queue |
| **JESTR**, **GLMR** (spectrum–structure rankers) | 750330 (Marie Killian): public checkpoints are allowed "with documented original training code and permissible data" | JESTR appears only in the literature chapters | First check that public checkpoints trained on MassSpecGym/NPLIB1 exist. If they do, this answers the open question "which MassSpecGym ranker" |
| **ChEBI** and **LIPID MAPS LMSD** as candidate pool | 756064: "Yes those are fine" | LMSD is used only in the bio prior. ChEBI is not in the pool | Pool-coverage check on r3/FRESHDEV (how many answers are missing from the pool now and present in ChEBI/LMSD) |
| **PubChemLite** (CC BY 4.0) | 751373: "PubChem Lite is fine" | Not used. We use our own PubChem prior | At most an extra prior feature (AnnoTypeCount etc.); low priority |

## B. Host-permitted but excluded by our own policy: owner decision
| Item | Host ruling | Our policy |
|---|---|---|
| **GNPS-NIST14-MATCHES** | 745832 (David Healey): "allowed for library matching and training"; 760376 and 763616 (5 days ago): "You are not required to remove it" | Excluded since 28-11 ("NIST fully excluded"). This also weakens the basis for "UltraMS-Search in at most 1 of 2 finals": a GNPS pretraining corpus with these records is permitted |
| **sanpier/casmi-spectrum-model-v1** + scorer checkpoints (`ishankarnick/casmi-scorer-x1full`, `bgunshui/casmi26-scorer-v2-model`, kernel `popwenman/casmi26-scorer-train-v80`). All 11 top notebooks load these | 756893/750330: public weights may be used if the training code and permitted data are available, within a "reasonable delta". The question about exactly these files (762314 Q4) is still unanswered | Zero-trust, 21-11: "not in submissions" |

## C. Not yet ruled on: do not plan
| Item | Status |
|---|---|
| **ISDB v5.0.0** (CFM-ID 4 in-silico spectra of LOTUS) | Asked in 750330 two days ago, no host answer. The claim that "CFM-ID 4 stock models are fine" comes from a participant; no host reply saying so was found. A3 stays blocked |
| **TIMS-Bench** (Zenodo 20816379, CC BY 4.0, contains a NIST SRM spike-in file) | Asked in 750330, no answer |
| **GNPS timsTOF ion-mobility** and **REFRAME** libraries | Asked in 750330, no answer |
| **ChEMBL 35** (CC BY-SA 3.0) | Appears only in a team disclosure (765210); no host ruling |
| UltraMS with GNPS-NIST14-MATCHES in the pretraining corpus | Asked in 750330, no answer. 745832 implies it is allowed |

## D. Process
* **Disclosure:** the rules (§6 External Data, rendered 06-12) contain no obligation to disclose before a deadline.
  The welcome post 741359 has none either.
* Three teams nevertheless posted a "pre-Dec 7" disclosure in thread 750330 (765106, 765210, 765470). They call 07-12
  23:59 UTC a disclosure deadline; that is the entry and merger deadline.
* Advice: post ours before 07-12 23:59 UTC. First decide which items from A/B go in as "may use".
* **Correction to our disclosure draft:** it gave 760376/763616 as the basis for excluding GNPS-NIST14-MATCHES, but
  those rulings permit it. The draft now reads "excluded by our choice; permitted per 745832/763616".
* **Point to verify:** 762314 Q6 names `ishankarnick/casmi26-vt0` and `casmi26-vtlp` as "precomputed tables with no
  generator". We use them with `casmi26-vt-training-code`.
  * Under 756893 they are eligible only if that code actually regenerates them.
  * The upstream metadata we archived has no description.
  * Rebuilding the VT tables from that code is needed before the finals.
* The public frontier is 0.524 (rank ≈ 193); gold 0.538, leader 0.575 (alexchilton notebook, 05-12 22:00 UTC).
  The inputs of the 11 top notebooks are the same everywhere (16–23 datasets); the only new ones are the
  `jnliang/casmi26-scorer-v7…v11` checkpoints (forward-fragment, isomer-cross, cross-instrument), whose lineage has not
  been checked.

## E. Owner decision, 06-12 at about 20:00 UTC: "Ja riskeer het"
* Yes to the three questions:
  * GNPS-NIST14-MATCHES allowed;
  * MIST and JESTR as channels;
  * ChEBI/LMSD coverage measured.
* Not included: the sanpier stack and the zero-trust rule, which were not asked.
* Implementation is pre-registered in ``experiments/joint_matrix_20261206/PREREG_P1_P3.md``, addendum of 20:03 UTC.
* The disclosure draft now lists MIST, JESTR (MassSpecGym weights), PubChemLite, ChEBI/LMSD and GNPS-NIST14-MATCHES as
  used or under evaluation.
* JESTR check: github.com/HassounLab/JESTR (MIT) releases pretrained weights for NPLIB1 and MassSpecGym; the public code
  supports [M+H]+ only.
