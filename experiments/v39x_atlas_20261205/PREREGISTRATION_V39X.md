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
* **LB window:** [0.375, 0.435], replaced on 05-12 (23:24 UTC) by [0.378, 0.405] (amendment below).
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

## Amendment, 5 December 2026, 23:24 UTC: main top-1 frozen

Written while the retrieval kernel `casmi26-atlas-fetch-20261205` was still running. No atlas similarity has been computed
on any molecule, and no atlas output has been opened.

**Why.** V39w (V39s plus the own engine-2 reranker, the same fixed RRF rule) scored 0.346, ΔLB −0.039 (ref 59405740). The
V39w dry-run output, the only data used here, shows:
* fusion changed the top-1 in 54 of 400 molecules;
* **all 54 were library-locked molecules** (`library_lock` in `molecule_detail.jsonl`: the driver's own top-1 is a library
  identity hit with direct match ≥ 0.7). That is 389 of 400 molecules in V39s; 0 of the 11 unlocked molecules flipped.

The atlas is another reranker of the same 25 candidates through the same fusion rule. The V39w loss therefore says to
protect the driver's top-1 before any atlas number exists.

**Rule change (`atlas_rerank.py`, function `reorder`).**
* The main top-1 is frozen for every molecule. Rank 0 is never a reorder slot, so it keeps engine rank 0. In the fusion it
  then has `r_main = r_atlas = 0`, which is the unique maximum `1/3 + 0.6/3`, so it stays first.
* The fused output is asserted. Any molecule whose top-1 moved raises, and the kernel fails.
* The rule is one rule for all 400 molecules, not split by lock state. The 11 unlocked molecules are too few to justify a
  second rule.
* Ranks 2–25: as before. Scored candidates are reordered within their own slots by (−score, main rank), and unscored ones
  keep their slot. Abstain if fewer than 2 candidates at ranks 2–25 are scored.
* The atlas score of the top-1 is still computed, but only as a descriptive count (`atlas_top1_differs`). It is never
  applied.
* Checked on the V39w dry-run bundle with an adversarial, fully reversed atlas order: the top-1 moved in 0 of 400
  molecules, and the order changed in 400.

**New LB window: [0.378, 0.405].**
* With the top-1 fixed, the probe can only move truths that sit at main ranks 2–25. At best a truth reaches rank 2
  (+1/2 − 1/r). At worst it falls within ranks 2–25.
* The old upper bound of 0.435 assumed top-1 changes and is no longer reachable in practice. A score outside the new window
  points to an execution error, not to the atlas.

**Unchanged:** the base (V39s 0.385, since V39w scored 0.346 < 0.389), the decision rule (±0.004), the execution check, the
retrieval, and the similarity definition.

## Slot rule, 6 december 2026, 00:02 UTC (owner 05-12: "als het hetzelfde resultaat geeft is het niet nuttig")

Written before the dry-run kernel `casmi26-v39x-atlas-dryrun` v1 has been read; its output has not been opened.
Compare V39x with V39s v1 (submission sha 38f8b8b2) on the dry-run's fused output:
* **No slot** if the fused submission is byte-identical to V39s;
* **no slot** if fewer than 40 of 400 molecules (10%) have any change in their 25-candidate order;
* otherwise the slot is used, after the execution check (a)+(b), a claim, 10 minutes and the canonical guard.

The top-1 is frozen, so these counts measure only moves at ranks 2–25. No threshold on how far candidates move, and
nothing that needs labels.

## Erratum to the 23:24 amendment, 6 December 2026, 00:43 UTC

The sentence "Written while the retrieval kernel `casmi26-atlas-fetch-20261205` was still running" is wrong. The kernel's
`atlas_receipt.json` (read 06-12 00:40 UTC, the first time any fetch output was opened) records `finished_utc`
2026-12-05T23:18:50Z, five minutes before the amendment. What was true at 23:24 UTC, and still is:
* no fetch output had been downloaded or opened (the log download had hit a Kaggle 429);
* no atlas similarity had been computed on any molecule; the first was computed by `casmi26-v39x-atlas-dryrun`, pushed 23:40 UTC.

The top-1 freeze is derived from the V39w dry-run output only. It does not depend on any atlas content, so the rule stands.

## Slot rule applied, 6 December 2026, 00:43 UTC

Dry-run `casmi26-v39x-atlas-dryrun` v1 (COMPLETE 00:16 UTC), read after the slot rule above was written:
* `submission.main.csv` sha256 `38f8b8b2…` = V39s v1: execution check (a) passes at dry-run level;
* fused `submission.csv` sha256 `672c79ce76a1f7bc5e2d83407c9954432a31fa6d584f5d0aed443c7b79461f96`, not byte-identical to V39s;
* 391 of 400 molecules have a changed 25-candidate order (threshold 40); 9 abstain (no served adduct); top-1 moved in 0;
  candidate sets identical; median 19 of 25 slots moved;
* atlas audit: 9,463 of 9,775 candidates scored (ICEBERG 9,463, GLACIER 9,451), `atlas_top1_differs` 159 (descriptive, frozen).

Result: **the slot is used**, after execution check (b) on the live kernel `casmi26-v39x-v39s-atlas-fusion` (fused sha must equal
`672c79ce…`), a claim, 10 minutes and the canonical guard.
