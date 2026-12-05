# Engine 2: ranker, inference and fusion probe, pre-registered (Claude, 5 December 2026, issue #56)

Written before any engine-2 ranker or inference number exists. The owner asked on 05-12 for #56 to be finished
("Maak ook dit issue klaar, los het op"). The training kernel `develuse/casmi26-full-own-fp-training-20261205` v2 is codex's
(queued, hardened, from scratch). This file covers what comes after it: `ranker.py`, `inference.py`, `build_ranker.py`.

## Ranker (`ranker.py`)

* **Features.** The six frozen features come from `runtime_contract.engine2_candidate_features`, in contract order, with
  feature-schema hash `sha256(json(FEATURE_NAMES))`.
* **Query.** A query is one view group: identity, adduct, instrument and mode.
  * The single model gets the first row.
  * The merged model gets `engine2_merge_peaks` over the first four rows or fewer.
  * Query mass is the neutral mass from precursor m/z and adduct, using the production `numeric_contract` formula
    (parity test). It is never the true identity mass.
* **Pool.** Same-role identities within max(10 ppm, 0.003 Da); at most 128, nearest first, ties broken by a fixed key hash.
  Natural recall and conditional MRR are reported separately.
* **Learning.**
  * Learns on 6,000 ranker-role queries; dev (1,000) selects only the boosting round; holdout (1,000) is scored once,
    after `ranker.txt` is written.
  * LightGBM LambdaRank, fixed parameters: 15 leaves, lr 0.05, min_data_in_leaf 20, at most 400 rounds, early stopping
    on dev NDCG@25 with patience 30, seed 20261205, deterministic.
* **Controls on dev**, all on the same pools:
  * mass only (|ppm|);
  * unlearned `tanimoto_single`;
  * spectrum shuffle (derangement over dev queries, scored by the frozen ranker);
  * random expectation.
* **Reports:** MRR@25 for ranker, dev and holdout; the train/dev gap %; and the paired bootstrap 90% interval of learned
  minus each control.

## Gate for a fusion LB probe (decided before the numbers)

All four must hold:

1. `beats_all_controls`: the 90% lower bound of learned minus control is above 0 for every control on dev.
2. Holdout conditional MRR@25 ≥ dev − 0.03 (no collapse on unseen identities).
3. Train/dev gap ≤ 25%. A larger gap is reported, and the probe still needs 1 and 2.
4. Inference passes on the real test file: no error, every molecule present, and `key_mismatch_vs_main` ≤ 1% of candidates.

If any of these fails, the outcome is NO_GO_ENGINE2, recorded in #56 with the report. Nothing is tuned afterwards.

## Inference (`inference.py`)

* **Reads the current test parquet** at run time, so it is safe for a hidden rerun. Engine 2 reranks the main driver's own
  top-60 panel (`molecule_detail.jsonl`: `smiles60`/`keys60`). That is the permitted catalogue/PubChem candidates of the
  same run, with fingerprints recomputed via `own_structure` and the prepared `fp_bits`.
  * Consequence, stated before results: engine-2-only slots in the fusion come from the main panel's ranks 26–60, not
    from new sources.
* **Abstention.** Engine 2 does not vote on:
  * library-locked molecules (the main class-1 lock);
  * molecules without a usable spectrum;
  * molecules without a query mass (unknown adduct).

  In those cases its list is the main top 25, so fusion leaves the order unchanged.
* **Output and audit.**
  * The output keeps up to 40 unique metric keys, with ties broken by main rank.
  * The audit records hashes for every model, ranker, mask and prior file, plus the main detail and sources.
  * It also records the counts per abstention reason, view groups not merged, unparsed candidates and key mismatches.

## Fusion probe (filed under #61, not #56)

* **Rule.** Fixed rule 7804457: `1/(3+r_main) + 0.6/(3+r_eng2)` on guard metric keys (`fusion_cell.fuse_bundle`).
* **Base and change.** The base is the best scored version at launch (V39s 0.385 unless a better score lands first). One
  change: engine-2 fusion.
* **Decision rule.**
  * ΔLB ≥ +0.004: keep;
  * ΔLB ≤ −0.004: drop;
  * otherwise a tie, and the simpler version (without engine 2) wins.
* **Process.** The usual route: claim, 10 minutes, dry-run on `casmi26-guard`, independent GO, live.
