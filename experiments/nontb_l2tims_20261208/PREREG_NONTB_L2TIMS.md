# PREREG: non-TB track, L2_tims stage and recall ladder (Claude, 8 December 2026, 12:00 UTC per date -u)

## Owner instructions (8 December)
* "We MUST have a non TB notebook track which is less risky, antigravity and zcode specified the contents"
* "Use everything to increase recall to 95%"

The chassis is Gemini's Finalist-1-Safe-060 (Gemini builds it; specification by Gemini and zcode). This file registers
only Claude's components.

## 1. L2_tims stage (`l2tims_stage.py`)
**What it is.** Our own scorer: develuse/casmi26-tb-scorer-l2tims, trained on competition train.parquet only, inventory
risk low, with a public reproduction notebook. It runs as an in-notebook stage and writes `l2tims_score.parquet` with
(molecule_id, cand_key, l2tims_score). The Finalist-1-Safe Stage 9 hub joins that file on (molecule_id, cand_key).

**Parity gates, before any notebook use** (`parity_l2tims_stage.py`, node2 CPU):
* **Exact:** max |stage − kit inference.Scorer| < 1e-3 on 40 identities, using the same raw spectra and candidates.
* **Consistency:** |MRR25(stage) − registered kit-set T read of l2_tims (0.8517, 657 identities)| ≤ 0.005. The stage reads
  raw spectra; the registered read used float16 peaks.

**First LB read of the non-TB track.** Finalist-1-Safe with the L2_tims channel, against Finalist-1-Safe without it, if
Gemini has a slot for that.
* Forecast for Safe + L2_tims: 0.40–0.48, centre 0.43. This is wide and unmeasured: the Safe chassis itself has no LB
  read yet, and V39s scored 0.385.
* Rule: the channel stays if Safe + L2_tims ≥ Safe + 0.005. Without a paired Safe read, compare against V39s (0.385).

## 2. Recall ladder ("everything" toward 95%)
**Metrics, per source and for the union.** All three are computed under L2_tims ranking within the source's mass window.
* recall(C): the truth's metric key is anywhere in the candidate set.
* recall@25.
* MRR@25.
* **Decision:** a source enters the non-TB candidate generation only if it adds recall@25 without lowering MRR@25 on the
  union by more than its noise band.

**Panels.**
* PubChem and COCONUT (Codex's ≥ 1.1M structure production, and full PubChem where available) are independent of the
  competition split. They are measured on held-out timsTOF train identities, the s2_adv validation T identities.
* vt0, zcode's 9M catalog and M7 are pool-absent by construction, so a held-out train panel would show about 0 for them.
  They are measured only on pool-absent identities (the M7 panel) or on the LB.
* The train-structure pool contains every train identity by construction, so it is not read as recall evidence.

**Fingerprints.** Kit `features.structure()` (stereo removed, canonical tautomer, Morgan r2 2048), computed per mass
window. They are never folded from other fingerprint sets.

**Harness.** Shared with zcode's phase 2 (window gating, about 2,800 rows per query). L2_tims is added as a scorer next to
FPNet-z. No parallel harness.

## Status at writing
The stage and parity test are written. Parity is running on node2. No notebook has been built yet.

## Result of the parity gates (12:51 UTC 08-12, node2 CPU, `parity_20261208.json`)
Both gates pass. The stage may go into a notebook.

| gate | result | criterion | verdict |
|---|---|---|---|
| exact, against the kit's inference.Scorer (40 identities) | max abs diff 2.1e-6 | < 1e-3 | pass |
| consistency with the registered kit-set T read (657 identities) | 0.8486 against 0.8517 (Δ −0.0031) | ‖Δ‖ ≤ 0.005 | pass |

**Runtime note.** The run took 3,519 s on CPU (nice 19, 16 shared cores): 657 queries × 256 candidates and about 30k
spectra. Two parts dominate:
* RDKit tautomer canonicalisation per unique SMILES;
* the spectrum transformer on CPU.

For about 400 hidden-test queries with about 1–3k candidates each, the Kaggle runtime has to be checked: use a GPU for
the encoders and 4 fingerprint workers.
