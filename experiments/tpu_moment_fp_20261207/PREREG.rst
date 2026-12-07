TPU Moment FP: distinct bounded training and finetuning pilot
==========================================================

Owner 2026-12-07 explicitly requests Colab TPU training/finetuning. #61/#78.
Submission TB-Codex-MassGuard retains priority and consumes at most one slot.
This experiment does not change it, replay GPU checkpoints or use test labels.

New from-scratch JAX MLP: fixed binned m/z and precursor-minus-product m/z,
intensity-weighted moments through order four, entropy and predefined moment
interactions -> 4096 radius-2 Morgan bits. Existing owned chemical preparation
functions are imported unchanged, with source hashes. Not a DreaMS/UltraMS,
L2/L3 or own pairwise checkpoint replay. Original isomeric source strings remain
in a provenance table; the training identity uses the pinned official metric.

Only official SHA-pinned raw train.parquet is allowed. Bounded first 65536 rows,
at most four spectra per canonical identity; this is a throughput/learning pilot,
not comprehensive training. Exclude all identities from enveda-np-examples and
enveda-180 anywhere in the raw metadata, all registered FRESHDEV/NPDEV/blind
groups, and their canonical aliases present in the official file. Existing owned
identity split salt own-fp-canonical-20261204-v1 is unchanged: TRAIN role only
for updates, DEV role only for diagnostic evaluation, ranker/holdout unopened.
All canonical aliases within the available raw metadata inherit exclusions;
unobserved aliases and undisclosed external pretraining are not certified here.
No scaffold-disjoint or independent confirmation claim. No taxonomy inferred
as factual source organism from a chemical-class output.

Recipe fixed before data/outcome inspection: 512,256 hidden units, GELU,
float32 parameters/Adam states, bfloat16 matmuls, batch256, seed61207,
BCE + 0.1 soft-Tanimoto loss, AdamW decay0.0001, clip-norm1.
From-scratch phase: 1000 updates at lr0.001. Finetuning phase: 500 updates
at lr0.0001 from this experiment's phase-one checkpoint. Maximum600seconds
training wall time. Every250 steps checkpoint optimizer and model to remote
storage; transfer final artifacts off ephemeral Colab to node2. DEV before,
phase-one and final diagnostics only, no selection/search on DEV. Finite-step
and actual backend checks required. No MRR or competition improvement claim.

Retain raw/source/split/array/checkpoint hashes, actual hardware and software,
training and finetuning step counts, BCE/Tanimoto diagnostics, train/dev identity
counts and overlap assertions, time and failure status. Synthetic TPU proof is
separate. Finetuning runs only after successful full phase one; partial progress
is resumable and never recorded as completion. No automatic promotion/submission.

Technical preparation amendment before any real-data training/outcome: full
canonicalization of 183192 excluded source SMILES was interrupted after about
ten CPU minutes with no output/checkpoint. Restrict expensive exclusion
canonicalization to source structures whose element-count multiset for heavy
atoms occurs among possible pilot inputs. H/isotopes/charge are ignored in this
prefilter, so it only skips impossible canonical matches; retained identities
still use the exact same owned canonicalizer. No input cohort, exclusion rule,
label, split, loss or hyperparameter changes. Cache canonical exclusion results
against raw/common/panel/composition hashes, and print progress. The original
attempt is retained as interrupted operational evidence, not a quality result.

Before any real-data training outcome, also fix one diagnostic comparator:
constant fingerprint probabilities estimated from TRAIN rows only (clipped
1e-5..1-1e-5), scored on the same first1024 DEV rows. Compare BCE and soft
Tanimoto with the fixed final model. This checks whether learning sparse bit
frequencies alone explains a lower loss. It never selects or retunes a model.
