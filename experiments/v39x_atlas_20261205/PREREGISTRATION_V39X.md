# V39x-V39s-AtlasFusion, pre-registered (Claude, 5 December 2026)

Written before any atlas score on any molecule exists. The sizing pilot (`develuse/casmi26-atlas-pilot-20261205`) measures only
file sizes, adduct coverage and how many candidates appear in the atlas. It opens no labels and computes no similarity.

## Owner decisions
* 05-12: "Gebruik de ICEBERG en GLACIER en ATLAS op kaggle".
* ICEBERG PubChem atlas: permitted provided the retrieval code is included (host ruling, relayed by the owner on 04-12).
* GLACIER atlas (beta, training data not stated): allowed on 05-12, on the owner's responsibility. The host ruling names
  ICEBERG only. This is recorded here and in the registry entry.
* Registry: a new `nist_status` value, `host_permitted_nist_trained_predictions` (PR #65). The atlas is never labelled
  `excluded_by_documented_lineage`. Authors' provenance: ICEBERG 2.1 trained on NIST'23; predictions for PubChem
  structures; licensed NIST candidate structures are excluded from the public download.

## Why the atlas and not the GPU models
ICEBERG and GLACIER with the allowlisted MassSpecGym weights already run on GPU, and have been scored:
* V35a: 0.381;
* V36e: 0.384;
* V39t v2: still queued.

The atlas carries predictions from NIST'23-trained weights, a far larger training library, and it runs on CPU.

## Retrieval (`atlas_lib.py`, `atlas_fetch.py`, retrieval kernel)
* Amended 05-12, before any similarity existed. The sizing pilot showed that per-formula `download_mgf` files are
  5–540 MB each (~250 GB for 670 pairs × 2 models), which is too heavy for the server and for storage.
* Retrieval therefore goes per structure: `/api/query_smiles?smiles&adduct&model`. This is the open-source webui's own
  lookup (rogerwwww/iceberg-atlas-webui, MIT, `webui/app.py`).
  * The server canonicalises via InChI and matches the InChIKey first block, so the lookup is stereo-agnostic.
  * It returns every collision energy, in eV.
  * A 403 means the structure is in the restricted NIST atlas; this is recorded and never requested further.
* Order: each structure's best main rank first (pilot: 1.8 s per request, so the full set of ~19k requests takes about 11 h on one
  connection). Whatever is not retrieved within the 11 h budget stays unscored and keeps its main slot.
* One connection, sequential, a fixed delay, a generic user agent, and at most 3 attempts on 429/5xx.
* Pairs: the molecular formulas of the V39s top-25 candidates, with each molecule's atlas adduct.
* Exact raw bytes are kept (gzip), with sha256, UTC, response headers and counts.
* Files over the byte budget or with errors are recorded as such and count as "no prediction". Nothing is substituted.

## Scoring (`atlas_rerank.py`; fixed before any similarity was computed)
* **Atlas adduct:**
  * the first view's adduct if it is `[M+H]+` or `[M-H]-`;
  * otherwise the first served adduct in file order;
  * no served adduct: abstain.
* **Query:** the views with that adduct, in file order, at most 4. Peaks above precursor m/z + 0.5 are dropped.
* **Prediction:**
  * the per-structure answer for the candidate SMILES, all collision energies;
  * each spectrum is normalised to max 1, then merged over collision energies by summing at m/z rounded to 4 decimals.

  No energy is selected. NCE and eV are not compared.
* **Similarity:**
  * greedy cosine with sqrt intensities, |Δm/z| ≤ 0.01 Da;
  * per model, the mean over the query views;
  * candidate score: the mean over the models that have a prediction.
* **Order:** scored candidates are reordered by (−score, main rank) within the positions they already hold. Unscored
  candidates keep their main slot, so PubChem membership never acts as a hidden prior. Fewer than 2 scored candidates:
  abstain.
* **Fusion:** fixed rule 7804457, `1/(3+r_main) + 0.6/(3+r_atlas)` (`fusion_cell.fuse_bundle`). The candidate set is
  unchanged.

## Probe
* **Base:** V39s (0.385, nb 0b50013f), unchanged. If V39w scores ≥ 0.389 before launch, V39w becomes the base and that
  is recorded at launch.
* **One change:** the atlas step after the driver.
* **LB window:** [0.375, 0.435].
* **Decision rule:**
  * ΔLB ≥ +0.004: keep;
  * ΔLB ≤ −0.004: drop;
  * otherwise a tie, and the simpler version wins.
* **No dev screen.** The NIST'23 training overlap with dev identities makes dev numbers uninformative, and dev → LB
  transfer failed three times this week.
* **Execution check** (as for V39w):
  * (a) the `submission.main.csv` sha equals the V39s v1 submission;
  * (b) the fused sha equals the atlas dry-run kernel's fused output.
* **Structural risk, stated now:**
  * The atlas files are keyed to the visible test's candidate formulas.
  * If the scored test differs from the visible one, molecules without files abstain, and the probe drifts toward a tie.
  * The atlas cannot rank a structure outside PubChem; such candidates keep their main slot.
