# PREREG_ZOO_20261211, addendum Z3: the Z2 design on the production-pool frame

Claude, session 0440f7, 11 December 2026. Written before any Z3 run. The main preregistration is `PREREG_ZOO_20261211.md`
(sha16 c308df4bbc42a104). Reason: lineage action H2 in `docs/LINEAGE_E5_69_20261211.md`.

## Why

Z2 trains and evaluates on the e5full frame. That frame caps PubChem stage 2 at rank 300 (`h1_pcp300`), drops T2 rows whose
parent is present after computing `st_*`, and uses a 25,000-SMILES CSI prior.

The Safe Stage 5 that a reranker would follow in production differs on all three points:
- it keeps PubChem up to `pubchem_k2` 1500;
- it keeps the T2 rows;
- its prior covers every library SMILES.

In a median view this means 603 training candidates against 824 in production. About 19 % of the rows that production
feeds a Z2 model were never seen in training.

## What changes

1. **Frame.** `e5full_prodpool` is built by `prepare_e5_prodpool.py`. It differs from `prepare_e5_full.py` in exactly the
   three points above; everything else is unchanged and the ranker hashes are asserted. It covers only the 750 R3DEV clean
   views, and builds replay inputs with `prepare_inputs_prodpool.py --e5`.
2. **Categories.** `categories_f766385f.py` (pinned sha f766385f) labels the new candidate SMILES, using the same labeller as
   `cat27_handoff`.
3. **Code.** `zoo_ranker_h2.py` is `zoo_ranker.py` (95b228a5) plus `--inputs` and `--cats`, with no other change.

## What stays the same

The following are fixed exactly as in Z2:
- arms `A2,A4`, window 0 (all candidates), XGBoost parameters, 3 seeds;
- 5-fold cross-fit over `views.fold`, identity bootstrap, leak regex and R3TRAIN leak screen (old frame);
- `--device cpu --nthread 32`;
- MLflow experiment `casmi26/zoo-xgb`, run `Z3-w0`.

## Gate and decision

- **Gate.** Identical to Z2, on the population `primary_cls23`: d ≥ +0.030 against A0 (E5 order on the same frame), the
  lower bound of the 95 % CI > 0, and no class < −0.005.
- **Z3 PASS.** The Z3 final-refit boosters, not those of Z2, are the packaging candidate for WS5, because they were trained
  on the pool that production delivers.
- **Z3 NOPASS while Z2 PASS.** Nothing is packaged: the gain does not survive on the production pool.
- **Both NOPASS.** No reranker in Track A.
- **Comparing Z2 and Z3.** The comparison is descriptive only, because the two frames have different pools and
  truth-in-pool. Each arm is measured against its own A0.

## Not changed

- The definitions of `analog` (cap-3 neighbours in production) and of the library query features are not changed. They are
  still unmeasured (H3).
- The label-dependent new-truth corrections stay as they were (H4 is the gate before packaging).
