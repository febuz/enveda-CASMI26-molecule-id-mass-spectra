# Pre-Registration: 5-Arm Independent Marginal-Value Benchmark (OFAT) — Atlases & Forward Models

**Date:** 2026-12-04  
**Owner Mandate (16:50 CET):** *"We moeten alle 5 afzonderlijk testen op toegevoegde voorspellingswaarde."*  
**GPU-Budget Rule (`#1552`):** Exactly **one** clean Colab GPU/CPU evaluation run per arm on the frozen evaluation panel; **zero** duplicate runs and **zero** Kaggle submission slots until an arm clears the pre-registered `non-MSG` gate.

---

## 1. Frozen Evaluation Harness & Anti-Shortcut Rules

- **Panel:** `FRESHDEV` Top-60 (`v35_base.parquet`, sha256 `fee11bf7...`, 600 groups / 300 identities, `class2` + `class3`).
- **Base scores:**
  - `B0 = P1` (`V26e + BIO5 M2+M3`, exact `proxy_screen.py` formula).
  - `B1 = P1 + ICE + GL` (from `bio_ice_interaction.json`, to test **incremental** value above `ICEBERG + GLACIER`!).
- **Mandatory Stratum Split (Lesson from Codex `#1565`):**
  - Every arm MUST report **both** `all-strata` AND **`non-MSG` (strictly excluding any identity overlapping MassSpecGym / training libraries)**!
  - Only the **`non-MSG` stratum** is eligible for promotion (prevents false positives from MassSpecGym or training-library overlap).
- **Metric:** `RR@25` per group (ties by `cand_key`), mean per `(key, cls)`, `W_COMP = {class1: 0.25, class2: 0.20, class3: 0.55}`, paired identity bootstrap (`4,000` draws, `SEED=20261124`) reporting `d_wcomp`, `lo90`, `hi90`, `d_class2`, `d_class3`.
- **Fusion:** Same-formula within-group `z(base) + w * z(arm)` (`w ∈ {0.25, 0.50}` pre-registered) and consensus-preserving uniform-weight RRF (`k=30, w ∈ {0.25, 0.50}`).

---

## 2. The 5 Independent Arms (Tested One-by-One)

| Arm | Model / Atlas | Licence & Provenance Gate | Target Signal | Test Order |
|---:|---|---|---|---|
| **A0** | **`JESTR`** *(Bioinformatics 2025, `HassounLab/JESTR1`)* | **MIT**, public `train.py` + **`MassSpecGym` & `NPLIB1` pretrained weights** (0 NIST, explicitly cleared by host Marie Killian!) | Joint Embedding Space spectrum↔molecule ranker (vs `B0` and incremental vs `B1 = ICE+GL`) | **0th (IMMEDIATE!)** |
| **A1** | **`FraGNNet`** *(MassSpecGym MIT)* | MIT, host `#742991` *"fair game"* (0 NIST) | Forward probabilistic fragmentation-graph MS/MS cosine (vs `B0` and incremental vs `B1 = ICE+GL`) | **1st** (cleanest, fastest) |
| **A2** | **`DreaMS` + `DreaMS Atlas`** *(Pluskal Lab)* | MIT, self-supervised on unlabelled GNPS/MassIVE (0 NIST) | Spectral-embedding neighbor similarity against `train.parquet` (analog/family signal) | **2nd** (0 NIST) |
| **A3** | **`ISDB-LOTUS` / `COCONUT 2.0`** *(Zenodo)* | CC0 / CC-BY (0 NIST) | Offline CFM-ID 4.0 in-silico cosine + NP candidate recall coverage | **3rd** (0 NIST) |
| **A4** | **`FIORA`** *(2025 GNN)* | Open-source — **mandatory pre-check** for MassSpecGym-only vs NIST weights before scoring | Fast CE-dependent forward MS/MS cosine (+/− mode) | **4th** (after weight audit) |
| **A5** | **`ICEBERG PubChem Atlas` & `MARINA-DB`** *(Zenodo `23467495`)* | MIT Atlas permitted (retrieval code required) / `CC BY-NC 4.0` — **flag NIST23 provenance** | Pre-computed ICEBERG (+/−) atlas cosine (speed + coverage vs live MassSpecGym ICEBERG) | **5th** (with provenance audit) |

### 2b. The 5 Asian Natural-Product & MS/MS Variants (Tested One-by-One under Identical `non-MSG` Gate)

| Arm | Country & Resource | Institution / Year | Licence & Provenance Gate | Target Signal |
|---:|---|---|---|---|
| **A6** | **China:** `TCM-MS2Link` (`MS2-MLReady`) + `MassKG` / `MetDNA3` | Zhu Lab / Chinese NP groups (2024–2026) | Open-access academic — verify per-file licence & 0 NIST before allowlist | TCM phytochemical MS/MS library + metabolic reaction network (MRN) analog propagation |
| **A7** | **Japan:** `RIKEN ReSpect` / `PlaSMA` + `MS-FINDER` + `KNApSAcK` | RIKEN (Tsugawa Lab) & NAIST (Kanaya Lab) | Open-access (CC-BY / academic, 0 NIST) | Authentic plant MS/MS library + rule-based fragmentation trees (orthogonal to neural ICEBERG/GLACIER) + species–metabolite NP pool |
| **A8** | **South Korea:** `SNU Legacy Chemical Library` (Sam Sik Kang) + `KMAP` | Seoul National University (Shim Lab) & KMAP | Public via GNPS / academic open-access (0 NIST) | High-res ESI(+/−) East-Asian phytochemical MS/MS spectra (ginsenosides, terpenoids, flavonoids) |
| **A9** | **Indonesia:** `HerbalDB` / `Jamu-KNApSAcK` / `Jamoetics` | IPB University & Univ. of Indonesia (2024–2025) | Open academic NP databases (0 NIST) | Underrepresented Southeast-Asian tropical plant NP candidate pool (Class-3 recall expansion) |
| **A10** | **India:** `IMPPAT 3.0` & `IMPPAT-KG` | IMSc Chennai (Samal Lab, 2026) | FAIR open-access (CC BY-NC / academic, 0 NIST) | 18,300+ curated Indian medicinal plant phytochemicals + knowledge graph (NP candidate pool + biological prior alongside BIO5) |

---

## 3. Pre-Registered Promotion Gate (Per Arm)

- **PROMOTE (into `V39q+` / `V40` GPU stack):**
  - On **`non-MSG` stratum**: `d_wcomp >= +0.004` AND `lo90 > 0.0` (strictly positive 90% CI) against `B0`, AND non-negative (`d_wcomp >= +0.002`) incrementally against `B1 (P1 + ICE + GL)`, AND clean licence/provenance check.
- **DROP (do NOT integrate):**
  - `non-MSG` `d_wcomp <= 0.0` or `lo90 <= -0.003`, OR licence/NIST23 block without host clearance.
