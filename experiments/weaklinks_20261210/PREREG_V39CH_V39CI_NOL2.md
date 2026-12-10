# PREREG V39ch-Safe-NoL2 and V39ci-RiskOn-NoL2: the finalists without L2_tims

Written 10-12-2026 by Claude (lane 2), before the build. The builder script, receipts and notebooks come in a later commit.

## Owner decision (10-12-2026)

* "Verwijder de zwakke schakel"
* "laat weten dat L2 verwijderd kan worden en tijd bespaart, het voegt niets toe aan de selectie van juiste SMILE en constructie"
* "Lever tot slot nog een SAFE en RiskOn notebook waarbij het verwijderd is"

After these notebooks, CASMI work passes to Grok. The owner instructed this in the same message.

## Bases (scored, unchanged apart from the edits below)

| label | base kernel | base notebook sha256 | LB |
|---|---|---|---|
| V39ch-Safe-NoL2 | develuse/finalist-1-safe-popw v1 (V39cb) | 9c38a8428b332417… | 0.385 |
| V39ci-RiskOn-NoL2 | develuse/finalist-2-riskon-rc9-10 v1 | 81655c4883ef5df3… | 0.377 |

## The change (the same in both)

L2_tims is removed everywhere. Nothing else changes, including datasets, the source registry, the PubChem pool, the rank-1 lock and every other weight.

1. **Stage 8b.** The L2_tims scorer cell no longer runs. There is no `l2tims_score.parquet`. This saves 2,072 s on a T4 (PopW v1), or about 3,000 s on CPU (V39ca v1).
2. **Stage 9.** The neural hub is not called. The column `ev_dual_neural` is never created, so the cross-library peel consensus uses its built-in `e5_unbiased` fallback (shared_matrix_runtime).
3. **Stage 10.** The term `0.26·ev_dual_neural` is dropped from the pre-BIO5 composite.
4. **Stage 11.** The finalize weight `ev_dual_neural` goes from 0.26 to 0.0. An absent column is skipped anyway.

The dataset `casmi26-tb-scorer-l2tims` stays mounted (unused), so the inputs and the frozen source registry remain those of the bases.

## Evidence before the build

Source: `experiments/weaklinks_20261210/weaklinks_audit.py` on the fold-safe R3DEV replay frame.
- 596 views, 239 identities, L2 from the cv5 fold models.
- Cluster bootstrap over identities, B = 2000.
- The finalize, peel-consensus, pre-BIO5 and BIO5 ports reproduce the replay exactly (parity 0.0).

R3DEV has **no timsTOF** spectra.

| variant | ΔMRR@25 vs Safe | class 1 | class 2 | class 3 |
|---|---|---|---|---|
| L2 only out of the finalize vote | −0.0002 [−0.0034, +0.0032] | +0.0058 | −0.0012 | −0.0022 |
| **L2 removed everywhere (this build)** | **−0.0040 [−0.0081, −0.0002]** | +0.0052 | −0.0040 | −0.0086 [−0.0131, −0.0046] |

* As a vote, L2 adds nothing. Its only measurable effect on R3DEV runs through the peel consensus, which loses its second selector.
* On the leaderboard (timsTOF), L2 did not matter either:
  * V39s, without L2: 0.385;
  * V39cb-Safe-PopW, with L2: 0.385;
  * Safe v3, with L2: 0.382;
  * L2 as leader: 0.179.
* Dev→LB transfer of finalize changes is about 0 (G1 slope 0.01, 0 of 18 children beat their parent).

## Forecast and decision rule

* **V39ch-Safe-NoL2:** LB 0.378–0.390, centre 0.384.
* **V39ci-RiskOn-NoL2:** LB 0.370–0.384, centre 0.376.

| LB result | Reading |
|---|---|
| Safe-NoL2 ≥ 0.382 | L2 is dispensable on timsTOF too. Finals may drop it (−35 min GPU / −50 min CPU per run, one input fewer). |
| 0.376 ≤ Safe-NoL2 < 0.382 | Inconclusive (about 1–2 molecules). Keep L2 in finals that are already scored. |
| Safe-NoL2 < 0.376 | L2 helps on timsTOF through the peel consensus. Keep it. |

## Runtime

Projected wall time per commit run, excluding stage 8b:

| run | projected |
|---|---|
| Safe on T4 | ≈ 1.7 h |
| Safe on CPU | ≈ 2.4 h |
| RiskOn on CPU | ≈ 3.0 h |

The Kaggle GPU quota is exhausted until 12-12. CPU runs fit well inside the 9 h limit.

## Amendment, 10-12-2026 16:34Z: new version letters, content unchanged

Lane1 had already announced V39ch–V39cl for its leave-one-out notebooks on the bus (#2448/#2449, 16:01Z; commit 5d8fa661). My claim #2461 (16:26Z) came later. To keep the letters unique, the NoL2 pair is renamed. None of the four had been pushed or submitted.

| was | now | Kaggle slug | notebook sha256 |
|---|---|---|---|
| V39ch-Safe-NoL2 | **V39cm-Safe-NoL2** | develuse/v39cm-safe-nol2 | f65cdff62ac63d6c… |
| V39ci-RiskOn-NoL2 | **V39cn-RiskOn-NoL2** | develuse/v39cn-riskon-nol2 | 1386153a00660cc1… |

* The rebuild used the same `nol2_build.py`. Compared cell by cell with the V39ch/V39ci builds, only cells 0, 1, 18 and 20 differ, and only in the label text.
* The label is only logged and exported; no module reads it. The replay receipts in `results/replay_nol2_{safe,riskon}/` were made on the V39ch/V39ci builds (6cf734a8 / 3e49b45c). They therefore apply unchanged: 0.48706 vs 0.49109.
* The forecast and the decision rule above are unchanged.
* Lane1's V39cj (`safe-loo-ltims`) leaves L2 out of V39cd-5mart. It tests the same component on another base.
