# 5mart v2: V39cd-Safe-5mart and V39ce-RiskOn-5mart (Claude, 10-12-2026)

Kernel folders, ready to push (not pushed, not claimed, not submitted):

| Profile | Folder | Kernel id | Notebook |
|---|---|---|---|
| Safe | `kaggle_safe_v2/` | `develuse/v39cd-safe-5mart` | `v39cd-safe-5mart.ipynb` |
| RiskOn | `kaggle_riskon_v2/` | `develuse/v39ce-riskon-5mart` | `v39ce-riskon-5mart.ipynb` |

Both are CPU kernels (`enable_gpu` false, no `machine_shape`). Notebook sha256s, cell receipts and checks are in
`build_receipt_v2.json`.

## What changed against the E6 5mart build (commit 27e6e0c1)
* **E6 removed.** The Stage 5b cell, the CFG keys `e6_alpha` / `e6_model_sha256`, the `feature_factory_500.py` module and the
  E6 dataset are gone (PREREG_5MART amendment 1, bus #2170 leak).
* **E1U not included.** The main session ruled it out on 10-12: `pop_e1` (leak family) is its second-largest gain feature, it
  was evaluated as a whole-list reranker rather than a rank-1 gate, and it carries the E1S-type mismatches (bit prior, pool size).
* **Kept unchanged from the E6 build.** catalog-fp channel (K 1700), PubChem K1500 with the window sidecar, `ltims` with shared
  fingerprints in Stage 8b, and the ltims hub channel.
* **Stage 10b (new, 5 cells, right before Stage 11).** V39ag clean top-100 reranker, scores only, spec-driven:
  * `spec.json` is found among the mounted datasets by its keys (exactly one must match).
  * Everything is read from that spec: base features, exclude list, interaction base, `fx_names`, `keep_idx`, `kept`, ensemble
    members, `nfold`, `k` and `rrf_w`.
  * Fold models are loaded by the V39ag file pattern `{member}_f{k}.{json|cbm|txt}`.
  * `fx.py` must match `spec['fx_sha256']`. The sha256 of every loaded file goes into the audit.
* **Stage 11, right after `finalize_cascade_and_late_dedup`.** The last ranking step, `tail_compose`, runs on the final
  production order:
  1. **Library shield.** `lib_max` is the largest e5_dump `dmax` over the rows of the production rank-1 `cand_key`. `dmax` is
     the max library spectral similarity, the quantity behind the driver's `library_lock`. If `lib_max ≥
     CFG['lib_shield_tau']` (0.80), the production list stays as it is.
  2. Otherwise the production rank 1 stays locked.
  3. Ranks 2–25 follow the V39ag order over its window (top-100 by `baseline`, plus the dump-`prod` rank-1 row). With
     `rrf_w` None this is model order, the pre-registered fused variant.
  4. Candidates outside the window follow in production order.
  5. **`grok28` hook,** off by default. When `CFG['grok28_on']` is set, it reads `grok28_score` per candidate from
     `*grok28*score*.parquet` and fuses it into ranks 2+ by RRF (weight `grok28_w`).
  * **Logging.** Per molecule, `tail_compose_per_molecule.jsonl` records `lib_max`, `shielded`, `n_reordered_2_25` and the
    shadow counts. The stage JSON and `submission_audit.json["finalize"]["tail_compose"]` carry the totals: `n_shielded`,
    `shadow_*` and `shield_blocked_*`.
* **Time guard.**
  * The first code cell records `NB_T0` and sets a 30,600 s budget.
  * Stage 8b is skipped, with the JSON `{"stage", "skipped": "time_budget", "elapsed_s", ...}`, when elapsed time plus
    `0.0065 s × candidate rows + 300 s` exceeds the budget. On a skip, the hub's strict fail-fast is relaxed.
  * Stage 10b is skipped when elapsed time plus 900 s exceeds the budget. Finalize and export always run.
* **Stage 2.** The embedded registry and the in-notebook `validate_sources` list gain the two tail datasets.
* **Labels.** CFG candidate `V39cd-Safe-5mart` / `V39ce-RiskOn-5mart`, plus `tail_arms`, `lib_shield_tau`, `grok28_on`,
  `grok28_w` and `grok28_glob`.

## Datasets (both new; create them private before the push)
* **`develuse/casmi26-v39ag-nopope1-20261210`** from `datasets/casmi26-v39ag-nopope1-20261210/`. This is the shipping V39ag
  variant (main session 10-12).
  * It is the nofix research run with EXCLUDE += `pop_e1`, `coconut`: 63 base features and 175 kept columns.
  * Spec `20886800…`; research notebook `87e55378…`.
  * FRESHDEV fused vs incumbent **+0.0178 [0.0129, 0.0230]**, against +0.0249 for the original.
  * The folder holds `spec.json`, `fx.py`, `report.json`, the 15 fold models, a README with the lineage and gap table, a
    MANIFEST, and `dataset-metadata.json` with `"isPrivate": true`.
* **`develuse/casmi26-v39ag-runtime-20261210`** from `datasets/casmi26-v39ag-runtime-20261210/`.
  * It holds the PyPI `xgboost-cpu` 3.0.0 wheel, the version that saved the V39ag xgb models.
  * The notebook installs it offline into `/tmp/casmi_final/xgboost300`, so Kaggle's own xgboost is not touched.
  * `"isPrivate": true`.
* `develuse/casmi26-v39ag-models` (the original nofix models, spec `d9713067`) is **no longer mounted**. Only one V39ag
  spec may be mounted, and the notebook asserts that.
* `datasets/.gitignore` (`*`) keeps the staged wheel and models out of Git.

## Swapping in another V39ag variant
The shipped folders already use the nopope1 variant (the default in `v39ag_port.py` and `prepare_5mart_push.sh`). The V39ag
cells read everything from the mounted spec. Choose one of two routes:
* **New version of `develuse/casmi26-v39ag-models`.** Upload the variant's `spec.json`, `fx.py` and fold models with the same
  layout. This is a pure data change; nothing in the folder changes.
* **New dataset slug.** Rebuild with `build_5mart.py ... --v39ag-dataset SLUG --v39ag-evidence TEXT` and
  `make_5mart_kernel.py ... --v39ag-dataset SLUG --v39ag-evidence TEXT`. Only the registry entries and the metadata change; the
  V39ag code cells stay byte-identical.

## Deviations from the pre-registered definitions
0. **Model variant.** The shipped models are **nopope1** (spec `20886800…`, 63 base features, 175 kept columns), not the
   pre-registered nofix spec `d9713067`.
   * The main session chose it on 10-12 after a second FRESHDEV read. FRESHDEV is therefore no longer an untouched holdout
     for this choice, and +0.0178 [0.0129, 0.0230] is a selected number.
   * Gate 3 still holds on nopope1's own numbers: FRESHDEV +0.0178 with lo95 0.0129 > −0.005, and the OOF ensemble (0.558) is
     above the incumbent (0.508).
1. **CPU inference.** The kernel is CPU because the GPU quota is exhausted, but the V39ag prereg says "GPU only". Inference
   only, on the trained models; this needs owner sign-off.
   * xgb CPU vs CUDA: max abs diff 0.0 on 40,000 rows, all 5 folds.
   * That parity was measured on the **nofix** models only (smoke A), not on nopope1.
2. **CatBoost runs in a child Python** (main session: accepted).
   * catboost 1.2.8 imports pandas unconditionally in `_catboost.pyx`, so it cannot be imported under the notebook's
     zero-pandas guard.
   * The child process reads the feature chunks from `.npy` files and writes its predictions back as `.npy`.
   * pandas is loaded only inside that child, by catboost itself. The notebook process never imports catboost or pandas, and
     `assert _audit["pandas_imported"] is False` stays.
   * If the child exits non-zero, the ensemble falls back to xgb + lgb, and `V39AG['degraded']` is logged.
3. **xgboost 3.0.0** comes from the shipped wheel, not from the Kaggle image.
4. **One row per key.** The 5mart driver keeps isomer rows (dedup by key + SMILES). Before the cut, the dump is collapsed to one
   row per `(molecule_id, cand_key)` by keeping the lowest `ci`. That is the row the V39s driver and the e5full panels keep.
5. **Lock.** The locked rank 1 is the 5mart production rank 1, not the V39s dump `prod` rank 1. The dump `prod` rank-1 row is
   still added to the window, as in the V39ag notebook.
6. **The library shield** (owner request) is not part of the V39ag prereg.
7. **Pools.** The 5mart pools (K1500 + catalog-fp 1700 + isomer rows; about 1.0–1.2M candidates) differ from the panels behind
   FRESHDEV +0.025. Pool-size-dependent features shift; the cut quantiles against the panel frame are in the receipt.
8. **RiskOn tail diversity.** Ranks 2–25 of unshielded molecules no longer use RiskOn's tail-diversity slots 15–25.
9. **Prediction is chunked** by whole molecule groups. This is exact, because every expansion block and z-score is group-wise.

## Smoke on node2 (label-free; input = a Safe-Max Kaggle output on the visible test, 400 molecules, 382,981 dump rows)
The tail cells and Stage 11 code in the shipped notebooks are byte-identical to the smoked build (`1741bdf7…`). Only the
Stage 2 registry and the 10b markdown differ.

| Run | Models | Shielded | V39ag applied | Lists changed vs Max | Positions 2–25 changed | Shadow (no shield) | Rank 1 kept | 10b s | Compose s |
|---|---|---|---|---|---|---|---|---|---|
| A | nofix `d9713067` | 388 | 12 | 12 | 257 | 400 lists / 8,288 positions | 400/400 | 1,285 (node2 under load) | 0.66 |
| F | nofix (+ fallback tests) | 388 | 12 | 12 | 257 | 400 / 8,288 | 400/400 | 62.8 | 0.10 |
| B | **nopope1 `20886800`** (+ fallback tests) | 388 | 12 | 12 | 252 | 400 / 8,093 | 400/400 | **34.2** (C2 19.6, C3 2.0, C4 12.5) | **0.21** |

* **Why only 12 lists change.** The visible test is library self-matches: `lib_max` is 1.0 at q10, q50 and q90. So the shield
  holds 388 lists, and the shadow counts show that V39ag would reorder all 400. Zero changes would have meant a wiring bug.
* **Other checks.**
  * 25 unique, non-empty keys per molecule.
  * pandas is never imported in the notebook process.
  * xgb CPU vs CUDA predictions: max abs diff 0.0 on 40,000 rows, all 5 folds.
  * 6,796 isomer rows collapsed; 0 dump-`prod` top-1 rows outside the top 100; no constant or low-finite base feature.
* **Fallback tests (F and B), all passed.**
  * V39ag off: the result equals production.
  * CatBoost unavailable: degraded flag, ensemble xgb+lgb.
  * CatBoost child exits 1: degraded flag, ensemble xgb+lgb, no exception.
  * Rerun with a failing guarded cell: V39AG_OK goes False without raising, and the result equals production.
  * Rerun with an exception in the composition: production is kept and the error is logged.
  * Time-guard budget 0: the skip JSON is printed and `V39AG['skipped']` is set.
* **Timings.** Run A ran at node2 load 137–168. The import probe there measured xgboost 159 s, lightgbm 322 s, the guard 49 s,
  and about 5 min for the catboost probe. F and B ran at lower load. On Kaggle, C2 (imports) is constant, C3 grows with the
  dump (about 3× for 5mart pools), and C4 is fixed at about 40k rows. The 900 s guard estimate has a wide margin.

## Coverage limit: the commit run is the integration test
The smoke exercised only the tail cells, on a Safe-Max dump (K300, no catalog-fp). No dump from the 5mart driver exists yet,
so the commit run is the first execution of:
* Stage 5 with catalog-fp 1700 and K1500;
* Stage 8b with ltims and the shared fingerprints;
* the ltims hub channel;
* Stage 10b C3 on a dump of about 1.1M rows.

That is the main runtime and memory risk. Stage 11 composition took 0.21 s in the smoke; finalize itself did not run there
(the Safe-Max audit puts it at about 1.8 s).

## Check after the commit run, before any submission
A missing or failing CatBoost does not raise; it only sets a flag. The 5mart kernels also pin an older docker image than the
one the V39ag notebook ran on. So read these fields first:
* `submission_audit.json["v39ag"]`: `applied`, `degraded` (must be null), `catboost_child_ok`, `catboost_child`, `versions`,
  `ensemble_used` (must list all three members) and `loaded_sha256`.
* `submission_audit.json["time_guard"]["skipped"]`: must be empty.
* `submission_audit.json["finalize"]["tail_compose"]`: `top1_changed` must be 0; also read `n_shielded`, `v39ag_applied`,
  `lists_changed` and `shadow_*`.
* `/kaggle/working/tail_compose_per_molecule.jsonl`: one line per molecule.

## Files
* `build_5mart.py`: notebook builder (exact-once edits, receipts).
* `v39ag_port.py`: Stage 10b cells, composition, time guard, registry entries.
* `make_5mart_kernel.py`: kernel folder.
* `prepare_5mart_push.sh`: the v2 chain (build, kernel folders, both policy checks).
  * It makes no Kaggle API calls: no upload, push or claim.
  * The old E6 upload chain is gone.
* `smoke_tail_v39ag.py`: node2 smoke of the tail on a Safe-Max Kaggle output.
  * `--fallback-tests` runs each degraded branch once: V39ag off, CatBoost unavailable, CatBoost child failing, rerun
    fallbacks and the time-guard skip.
* `make_receipt_v2.py`: assembles `build_receipt_v2.json`.
