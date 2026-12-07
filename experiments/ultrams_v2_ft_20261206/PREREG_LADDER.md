# UltraMS ladder L1–L4, pre-registered (Claude, 6 December 2026, 08:16 UTC)

**Source.** zcode's channel-drops audit (`docs/CHANNEL_DROPS_AUDIT_2026-12-06.md` on `zcode/engine2-proof-20261205`, bus #1823),
which relays the owner rule of 06-12: a channel may only be dropped once every definable leg has been measured (panel plus an
LB probe of the best panel configuration), or once there is a mechanism-based reason.

**Status when written.**
* V39z (frozen UltraMS, λ = 0.6, every query) is pending on the LB.
* No v2 number exists.
* No L3 number exists. The scan below has not been run on any panel.

## L1 (panel): fine-tune on competition data
* This is `PREREGISTRATION.md` in this directory: top 4 of 16 layers plus the head, on the A6000. One configuration.
* LoRA and full fine-tuning are not run unless L1 shows a gain over v1 under the v2-vs-v1 rule. That rule decides whether more
  fine-tune legs are worth GPU time.

## L2 (panel): search projection
* Only after a provenance check of the UltraMS Search/UltraAtlas checkpoint.
* v1 left it out because it is trained on labelled spectra and its training code is not released.
* If its training library includes NIST, or is not stated, L2 is recorded as blocked by the source rule. That counts as a
  mechanism-based reason, not as a drop.

## L3 (panel): λ-scan and per-stratum activation (v1 features; CPU; `src/ums_l3_scan.py`)
* **Data.** The v1 pool features (`runs/pool_v1/ums_pool_feats_{FRESHDEV,NP-DEV,BLIND}.npz`). The main ranking is RAW top-25, as in
  `ums_deploy_sim.py`.
* **Deployed form.** Top-1 frozen. Scored ranks 2–25 are reordered by U within their own slots. Then
  `1/(3 + r_main) + λ/(3 + r_U)`. The top-1 stays first for every λ > 0.
* **Grid** (15 configurations):
  * λ ∈ {0.3, 0.6, 1.0, 2.0, reorder only};
  * activation ∈ {all queries, the 50% of queries with the smallest RAW margin, the 25% with the smallest RAW margin}.
  * The RAW margin is the RAW top-1 score minus the top-2 score. The quantile is computed per panel, without labels.
* **Selection.** The configuration with the highest mean ΔMRR@25 over FRESHDEV and NP-DEV, against MAIN_RAW.
* **Confirmation.** BLIND (2,000 queries, untouched by the selection).
  * The selected configuration replaces V39z's (λ 0.6, all) only if two conditions hold:
    * its BLIND Δ is ≥ 0;
    * its BLIND Δ is not lower than V39z's configuration on BLIND by more than 0.002.
  * Otherwise λ 0.6 / all stays.
* **Uncertainty.** Paired query bootstrap, 90%, 4,000 draws, seed 20261206, per panel. With 15 configurations, the selected
  configuration's FRESHDEV and NP-DEV numbers are optimistic. Only BLIND is reported as confirmation.
* **The deployed-form gate** (`PREREGISTRATION.md`: ΔMRR ≥ +0.004 on at least 2 of 3 panels) applies to the configuration that
  goes to the LB.

## L4 (LB)
* One one-knob probe, run only after L1–L3, on the best base at that time.
* The probe uses the best configuration from L1 (v1 or v2 head) × L3 (λ, activation). It runs through the usual chain:
  * a free V39 letter from the bus;
  * the dry-run;
  * the slot rule;
  * the execution check (a)+(b);
  * a claim, 10 minutes, an independent review and the canonical guard.
* The channel counts as fully tested only if L4 and the panels are both negative.

## L3 result (run 08:17–08:18 UTC, `results/ums_l3_scan.json`)

**Main RAW MRR@25:** FRESHDEV 0.3083, NP-DEV 0.2872, BLIND 0.3702.

**ΔMRR on all queries** (lo90 in brackets):

| λ | FRESHDEV | NP-DEV | BLIND |
|---|---|---|---|
| 0.3 | +0.0017 (+0.0006) | +0.0034 (+0.0018) | +0.0068 (+0.0060) |
| 0.6 (V39z) | +0.0001 (−0.0028) | +0.0051 (+0.0013) | +0.0162 (+0.0143) |
| **1.0** | −0.0008 (−0.0057) | **+0.0093 (+0.0034)** | **+0.0239 (+0.0209)** |
| 2.0 | −0.0029 (−0.0118) | +0.0056 (−0.0032) | +0.0286 (+0.0244) |
| reorder only | −0.0117 (−0.0228) | +0.0011 (−0.0102) | +0.0257 (+0.0209) |

**Margin activation (q50, q25).** Not selected. Full table in the JSON.

**Decision under the rule.**
* Selected: **λ 1.0, all queries**, with a FRESHDEV and NP-DEV mean of +0.0042.
* BLIND +0.0239 ≥ 0, and higher than λ 0.6's +0.0162, so it is adopted as the deployed configuration.
* Deployed-form gate (≥ +0.004 on at least 2 of 3 panels): **passes**, on NP-DEV and BLIND.

**Caveat, stated as measured.**
* FRESHDEV, the panel with fresh identities that is closest in kind to the test, favours a small λ: 0.3 gives +0.0017 with
  lo90 > 0, and λ 1.0 gives −0.0008.
* The panels disagree in direction. V39z's LB result (λ 0.6) is the first real-test reading on this axis.

## L2 provenance check (6 December 2026, 08:39 UTC)
Sources read:
* HF `dsadd4/UltraMS-Search` (sha 669ac09d; Apache-2.0; files `model.pt`, README). The card names no training data.
* `docs/model-selection.md` (GitHub Dsadd4/UltraMS): "Spectrum-to-spectrum contrastive training for the UltraAtlas search model".
* Package README: "MSnLib, SpectraVerse, MassSpecGym and MoNA support downstream benchmarks, task-specific contrastive training and
  UltraAtlas reference spectra."

What follows:
* The Search projection is trained on labelled public libraries from that list. The exact training set and split are not stated,
  and the Search training code is not released.
* No NIST is named, but the lineage is not documented to the level `excluded_by_documented_lineage` requires.
* Contrastive training on MassSpecGym, MSnLib or MoNA identities would also expose labels of identities that may sit in our dev
  panels.

Result under the rule above: **L2 is blocked by the source rule** (a mechanism-based reason, not a drop), until one of two things
happens:
* the authors state the Search training set; or
* the owner grants an explicit exception with a retrieval code, as for the ICEBERG atlas.

The question to the authors is not sent without the owner's approval.

## L2 unblocked by an owner exception, pre-registered (6 December 2026, 08:46 UTC; no L2 number exists)
**Owner decision.** Verbatim: "you got an exception, but only for 1/2 final slots" (bus #1833).
* The Search checkpoint may be used for panels and LB probes.
* Of the two final selected submissions, at most one may contain it.
* Registry entries carry `owner_exception` + `retrieval_code`.

**Asset.** HF `dsadd4/UltraMS-Search`, revision `669ac09d77c10bc3971928f26b144bf2a2fbb024`, `model.pt` 836,531,103 B.
* sha256 `b5975a2431a0a29e01930de8cf9250aa50876ee1bc877ae9806c112cb91d0c5c`, equal to the HF LFS oid and verified on node2.
* Loaded with `weights_only`, fp32 model, TF32 matmul, as v1.

**Channel S (analog propagation in Search space).**
* **Library:** every CAS9 train row (`tr_idx`, fold-safe). No dev_sel, BLIND, FRESHDEV or NP-DEV identity is in the library, so
  a truth can never match itself; S is analog-only.
* **Embedding:** all train rows are embedded with Search (512-d, row-aligned, `src/ums_search_embed.py`).
* **Query vector:** the log1p(n_peaks)-weighted mean of the query's spectrum vectors, re-normalised (the same weights as U).
* **Neighbours:** the top k = 256 library spectra by cosine s_n, with their identities m_n.
* **Candidate score:** S(c) = Σ_n w_n · Tanimoto_r2(c, m_n), with w_n = softmax(s_n / 0.02) over the 256 neighbours. Morgan r2 4096
  bits; candidates via `build_pc_index.feats`, library identities via the CAS9 prefix `FP_R2_G`.
* **Swapped control:** S computed from the query with the nearest truth mass, as for U.
* **One configuration** (k = 256, τ = 0.02, r2). No grid.

**Harness.** `src/ums_pool_test_l2.py` is the v1/v2 pool test plus the arms LR_AS (RAW + S), LR_AS_SW, LR_AUS (RAW + U + S) and
LR_A3US.

**Gates.**
* **Primary,** for S as for U:
  * LR_AS − LR_A0 ≥ +0.005 with lo90 > 0 on at least 2 of 3 sets;
  * none below −0.005;
  * swapped share ≤ 0.5.
* **Added value over U** (decides whether S joins the deployed channel): LR_AUS − LR_AU ≥ +0.003 with lo90 > 0 on at least
  2 of 3 sets.
* **Deployed form:** the deployed-form gate applies to any configuration that goes to the LB.
* **Reported, not gating:** the zcode audit asks for S against binned cosine and against a fine-tuned DreaMS. That comparison is
  not run here; DreaMS is cancelled by the owner.

**GPU queue on node2.** The Search embedding runs when the UltraMS v2 DDP training has finished, split over both GPUs (two
row halves). The pool test follows on GPU 0.
