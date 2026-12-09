# CASMI26 read-only audit (09-12, about 04:45Z)

Nothing was changed. `K=/media/knight2/claude-data/knight1` on node2. Finalists audited: the submitted Safe v3 `db239bc9` and RiskOn v1 `81655c48` (logs in `~/Kaggle/CASMI/CASMI2026_wt_claude/reports/official_submission/finalist-*/v*_kernel_output/`). The v42 rebuilds were not audited.

## Goal 1: the "11" models
No source lists 11 models by name.
* #1876 defines the list as "five_atlases prereg arms + UltraMS". The prereg at `452afb5e` (05-12) already has 11 arms (A0–A10), so the list has **12** entries. The 11/12 mismatch is UNVERIFIED.
* `CLOSED_LEARNING_LOOP_PLAN_2026-12-06.rst:32` itself disputes the count of eleven.

In both finalists, Stage 9 joined only `l2tims_score`. `used_weights` has no UltraMS, atlas, DreaMS, JESTR or MIST term. Per #2217, only in-notebook stages survive the hidden rerun.

| Model | (a) Trained on our paths? | (b) Evidence / fold-safety | (c) In finalists? | (d) Gap |
|---|---|---|---|---|
| A0 JESTR | No. Frozen weights, Colab 04-12, NO-GO (#1618) | `K/mist_jestr_20261206`: environments only | No | DGL has no py3.13 build, so no Kaggle stage. Not feasible |
| A1 FraGNNet | **Yes**. Train set `9423f90e`, 200k identities, 0c1b5b28 exclusions; 10 epochs, last run 3.9 h | `K/fgn_ckpt_keep_20261207/`. R3DEV-safe: 0c1b5b28 holds all 1,800 R3 identities (`joint_matrix_inventory.json`) | No. Never read (`f_r3/` empty) | Inference too slow, 0.894 mol/s (unit UNVERIFIED). Not feasible |
| A2 DreaMS | No. Frozen plus kNN; the DrooMS fine-tune was never trained (`K/casmi26_drooms`) | E1SD add-over false (FRESHDEV −0.004); Codex R4 found a leak via d_knn | No | Not feasible |
| A3 ISDB/COCONUT | n/a (data) | ISDB has no host ruling | No | None |
| A4 FIORA | No. Frozen `fiora_OS_v1.0.0` | OFAT gate **passed** (non-MSG +0.020, lo90 +0.001; #1867). E1SA add-over false (FRESHDEV +0.006, not significant) (`K/joint_matrix_20261206/addover_E1SA.log`) | No | A5000 fine-tune, 4–8 h (UNVERIFIED). Marginal |
| A5 ICEBERG/GLACIER atlas | No. Frozen | V39x LB 0.385, no gain | Mounted, not scored | Not feasible |
| A6–A10 Asian (5 rows, same status) | n/a (data) | #1773: no new usable data | No | None |
| UltraMS | **Yes**. U-head v1 and the v2 fine-tune of the top 4 layers, both on `9423f90e` minus 0c1b5b28 | `K/casmi26_ultrams/runs/{uhead_v1,ft_v2}`. v2 fails: dev 0.764 against 0.7695 at epoch 0, FRESHDEV −0.015 against v1 +0.015. Search channel negative (#1899) | Mounted (`casmi26-ultrams-head-20261206`), **not scored** | The prereg forbids a second v2. Only option: run the v1 head on CPU in-notebook |

Outside the list:
* MIST: "not one of the 11".
* GLMR: no checkpoints.
* CAS9-30M: our own model, at `/home/knight2/casmi26/runs/cas9_30M_ep80/out/cas9.pt`.
* MassFormer: no evidence found.
* The **only active neural channel in either finalist is our L2_tims** (`ev_dual_neural` weight 0.26).

## Goal 2: AlphaFill
**Done**
* The registry rebuilds byte-identical: sha `bdc6f5f5`, 2,694 donor codes, 2,104 mass-eligible. Path: `K/alphafill_smiles_20261209/`.
* Codex's 455-case folder is on the **laptop**, not node2: `/Users/develuse/outputs/CASMI26/tmp/pdfs/alphafill_455_20261209/`.
* That folder records 0 new correct E0 keys and 0 recovered missing cases.
* BIO5 cache: 5,216 enzymes, 1,090 with a pocket.
* Rubric step 1 done: `K/casmi_data_production_20261208/rubric_gpu_v1/organism_rubric.parquet` (`1c318d4d`, 2,097,598 rows). Ligand matches: 1,610 full, 2,329 IK14.
* Step 2 (FIORA capacity) is **running** on the A5000 (pid 1687875). Steps 3–5 are pending.

**Missing**
* No Kaggle dataset: `kaggle datasets list -m -s alphafill/organism/rubric` returns nothing.
* No public reproduction notebook.
* On origin/main, AlphaFill appears only in documentation.

**Use in the finalists**
* AlphaFill ligands are **neither candidates nor features**.
* AlphaFold/AlphaFill pocket data enters only through the 24-11 BIO5 M3 prior (`bio5_11100=True`, w 0.28, m3_keys 5,246).

## Goal 3: GPU queue (04:42Z)
* `backlog_status.json` is stale (03:00Z): 8 jobs pending.
* GPU0 (A6000): 100%, 23.1 GB, 128 W. It holds the council llama-server (17.9 GB) and the fold-4 DDP.
* GPU1 (A5000): 0%, 4.8 GB. It is **not free**: the hung DDP rank 1 (pid 1329916) holds 4.5 GB, alongside the FIORA capacity run.
* The fold-4 DDP's last epoch-4 line was at 02:48:28Z (MRR 0.512). **It is still hung.** Waiting on it: f4_ft, evals f0–f4, OOF and rep_x1full.
* The auto-resume at about 06:39Z is #2255's claim, not verified.

## Filter for new work
* Runtime: Safe takes ≈8,000 s and RiskOn ≈9,000 s per 400 molecules, so 1,200 hidden molecules use ≈6.7–7.5 h of the 9 h limit.
* Only L2_tims has a ready in-notebook stage. Its fingerprints take 2,050 of 2,063 s, so each extra L2_tims model costs about 5 s.

## Top 3 fine-tune jobs
1. **L2_tims CV5, finish and ensemble.** Resume fold 4, then f4_ft, the evals and OOF. Both GPUs, ≈2–3 h, fold-safe by construction. Deploy all 5 fold models in Stage 8b and set the weight from OOF. **Feasible** once the owner decides on the hang.
2. **FIORA fine-tune.** Data `9423f90e` minus 0c1b5b28, A5000, 4–8 h (UNVERIFIED). Go only if the step-2 capacity number shows 1,200 molecules × top-25 fits in ≤1 h on a T4 and a read passes before 10-12 12:00Z. **Marginal.**
3. **JESTR [M+H]+ fine-tune.** A6000, 6–10 h (UNVERIFIED), fold-safe under 0c1b5b28 with the non-MSG stratum reported. **Probably infeasible:** there is no DGL build for Kaggle's py3.13. The better no-GPU alternative is the UltraMS v1 head on CPU in-notebook.
