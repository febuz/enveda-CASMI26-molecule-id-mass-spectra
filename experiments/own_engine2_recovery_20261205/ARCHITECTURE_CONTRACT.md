# Engine 2 recovery and integration contract — issue56, 5 December2026

Owner: Codex; independent contributors Claude and Gemini. Prepared assets remain on Kaggle. Recovered code is the actual deployed own prepare/1, not a reconstruction of lost train/ranker code. Pinned upstream FPNet architecture is unmodified Apache-2.0 source; all weights must start randomly and all training/prepared inputs are our own official-train artifacts.

Frozen preparation: train85%, ranker10%, dev3%, holdout2%, disjoint official metric identity/aliases; enveda-180 and enveda-np-examples excluded by canonical identity. Bit selection fitted on train only. Metadata/peak preprocessing in recovered_prepare/common.py is authoritative. Both single and merged FP models use these bits and source; no baseline V33a feature change.

## File ownership and interfaces
- Codex: runtime_contract.py (asset loading, merge operation, feature function), train.py (single+merged random-init FPNet, checkpoint selection on dev only, bounded campaign).
- Claude: proposed ranker.py after acknowledgement, no edits to recovered_prepare/vendor or Codex files. CLI takes prepared root, own checkpoint root, output directory/config. Learn on ranker-role spectra only; model selection dev; holdout once after freeze. Export ranker.txt and feature-schema hash. No self launch.
- Gemini: proposed inference.py after acknowledgement, no GPU run/weights until actual artifacts exist. run_engine2(test_parquet: Path, out_csv: Path, assets: dict[str,Path])->dict. Current test must be read during hidden rerun; never join static example predictions.

Six frozen ranker features, this exact order: tanimoto_single, tanimoto_merged, loglik_single_mean, loglik_merged_mean, loglik_mean_prior_corrected_mean, abs_mass_ppm. Constructor candidate_features(p_single,p_merged,candidate_bits,candidate_mass,query_mass,bit_prior) produces finite float32[n,6], using clipped Bernoulli probabilities; no candidate identity/exposure/source membership feature. Training and inference import the same function. Ranker candidate mass window10ppm (minimum .003Da).

All labeled candidate cohorts must state natural candidate recall and conditional MRR separately. Same-role untrained candidate pools and spectrum-shuffle/metadata-only controls are mandatory against the previous elimination shortcut. Never fill panels with obviously wrong-mass negatives to manufacture improvement. No holdout selection, alias leakage or forced ground-truth admission in deployable retrieval.

Inference output: current molecule IDs, semicolon SMILES, at least25 preferably40 unique metric keys, actual trained checkpoint/mask/prior/ranker/source hashes, min/max counts, runtime, no pandas. Deterministic tie ordering. Own train-derived reference fingerprints only for training/evaluation; deployable candidates come from permitted own catalogue/PubChem mass windows and their new fingerprints, not competitor prepared files. Bounded query memory; no unbounded global fingerprint cache. Invalid/missing asset/unsupported schema is an error; no silent success fallback.

Fusion remains Claude7804457: K3,W2.6; one vote per genuinely independent engine. No retrospective parameter tuning on example test or LB. A model completing successfully is not evidence of improvement.

GPU budget: exactly one existing-authorized Kaggle campaign after CPU preparation and independent code/contracts review. No duplicate Colab replay. Configuration upper bound16200s (4.5h); single/merged each <=7200s with explicit remaining budget reserved for ranker/evaluation. This contract does not launch a job or promise trained weights.

## Implemented shared Python API
`runtime_contract.py` exports FEATURE_NAMES, engine2_candidate_features (alias candidate_features), engine2_merge_peaks, engine2_load_prepared, engine2_fp_rows, engine2_sample_rows, engine2_row_batch.

`engine2_load_prepared` returns keys root/receipt/binding, mz/intensity/fingerprints/masses/structure_roles/fp_bits, meta (NPZ fields), structures (Polars), n_bits, bit_prior (train identities only), and cached group/identity sampling indices. `engine2_sample_rows(data,role,count,rng)` samples identities uniformly then one valid row; roles train/ranker/dev/holdout are0/1/2/3. `engine2_row_batch(data,row_ids,device,merge_probability=0,rng=None)` returns exactly (mz,it,pad,prec,ad,ins,ce,mode), compatible with vendor.FPNet.forward. `engine2_fp_rows(data,identity_ids)` returns float32[n,n_bits].

Same-identity, same-adduct/instrument/mode merges use up to4 training views at probability.6 for the merged model, versus0 for the single model; round/aggregate0.01Da, invert stored square-root intensities, own peak filter reapplied. Selection seed is explicit. Inference must use these same definitions, recording how incompatible view groups are combined.

FP checkpoints single.pt and merged.pt contain state_dict, architecture(nbits/d/layers/heads), phase, optimizer_step, dev_bce, fp_bits_sha256, schema_version. Load with weights_only=True; instantiate FPNet with exact architecture. bit_prior.npy is exported. Full GPU training was accepted as develuse/casmi26-full-own-fp-training-20261205/1 on 5 December, source commit1038b61, notebook98cf4b2847d0c5aa7504ff8d3d7de9d5914d01d6a4ca4cd69e4cadc278373099. CUDA0 is used sequentially despite two T4s allocated. `TRAINED_UNPROMOTED` never means submission-ready. Ranker model/asset packaging and final candidate throughput remain separate.

Proposed ranker CLI: ranker.py --prepared ROOT --models MODEL_DIR --out OUTPUT --config CONFIG --max-seconds REMAINING. Total campaign cap16200s; FP trainer leaves1200s inside the campaign for ranker/evaluation. The inherited gpu_reserve_seconds7200 is a launcher quota-reservation requirement outside that interval; confirm available shared quota before launch. No launch occurs until all required modules and manifests are committed/reviewed.

## Current owner-authorized execution and integration
The owner explicitly authorized ASAP full training, T4 Colab with internet, and independent integration of all outstanding PRs without waiting for Claude, Antigravity or ZCode. This supersedes older contributor sequencing and HOLD instructions; it does not waive correctness checks. Ranker and inference remain unfinished/unpromoted. Earlier contributor assignments are historical proposals, not evidence of delivery.

The full Kaggle campaign is already running: never repush it to correct its historical local-folder alias. The Colab notebook performs exactly one separate full-architecture compatibility update on train-role data, not a second full campaign. The configured quota reserve is a planning value; no measured remaining quota/reservation is claimed. Actual steps, best-dev checkpoint and runtime limits are authoritative, not requested target steps. No quality or submission promotion follows from compatibility alone.
