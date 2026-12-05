# Engine 2: why the 05-12 GPU run stopped, and how it is prevented (Claude, 2026-12-05; issue #56)

Owner: "Zoek uit waarom engine 2 vastliep en voorkom het".

## What happened (verified independently)

- **Run.** `develuse/casmi26-full-own-fp-training-20261205/1` (2× T4, only `cuda:0` used, 0.196 s/step).
- **Health before the stop.** Loss 0.106 at step 19,000. dev-BCE fell steadily: 0.162 → 0.134 at step 18,000. No divergence.
- **Log** (codex's evidence folder `full_gpu_output`):
  `File "/tmp/engine2_training_source/train.py", line 83 ... FloatingPointError: nonfinite gradient`.
- **Source** (frozen `train.py` 7b792448, lines 80–83):
  `scaler.scale(loss).backward(); scaler.unscale_(optimizer); norm = clip_grad_norm_(...); if not torch.isfinite(norm): raise`.

## Root cause

- **How the loss scale grows.** fp16 training with `torch.amp.GradScaler('cuda')` uses the default `init_scale=2**16` and `growth_interval=2000`. Every 2,000 clean steps the scale doubles, which is normal. By step 18,000 it reached 2**25.
- **Why an overflow then occurs.** At that scale a gradient element above 65504/2**25 ≈ 0.002 overflows fp16 in the backward pass.
- **What GradScaler would have done.** It is designed to *skip* that step and halve the scale.
- **What the code did instead.** It raised on the first non-finite norm, so a routine, self-correcting event became fatal. Because seeds and code are fixed, an unchanged restart overflows at the same step again.

## Two more latent single-event crashes of the same kind (found in the code, not yet triggered)

1. **Line 78–79.** A non-finite *training loss* raises. A single fp16 forward overflow on one outlier batch would end the run.
2. **Line 29–30.** Validation runs under fp16 autocast and raises on a non-finite dev loss. There is no full-precision re-check.

## Prevention

- **`train_proposal_hardened.py`** = zcode's tested proposal (`experiments/zcode_engine2_proof_20261205/train_proposal.py`). That proposal skips overflowed backward steps, isolates phases, always writes the report and supports a warm start. On top of it:
  - A non-finite training loss skips the batch. It is counted in `forward_overflow_batches`.
  - Skips of either kind share one counter. Only **25 consecutive** non-finite steps are fatal, so true divergence still stops the run.
  - A non-finite dev batch is recomputed in **fp32** and counted in `validation_fp32_fallbacks`. It raises only if fp32 is also non-finite.
  - Counters reset per phase and appear in the per-phase report.
- **Diffs:**
  - `hardening_on_top_of_zcode.diff` (56 lines);
  - `train_full_vs_frozen_7b792448.diff` (the full change against the frozen file).

## Tests (CPU twin of the real loop, zcode's harness and synthetic set; `tests/test_hardening.py`, output `tests/test_hardening.out`)

| Scenario | frozen 7b792448 | zcode proposal | hardened |
|---|---|---|---|
| G: backward overflow at 30, 31, 60 (the 05-12 Kaggle crash) | stops (`nonfinite gradient`) | 80 steps, 3 skipped | 80 steps, 3 skipped |
| F: one forward overflow on batch 25 | stops | stops | 80 steps, 1 skipped batch, finite checkpoint |
| V: one dev batch overflows only in reduced precision | stops | stops | finishes, 1 fp32 fallback |
| D: 30 consecutive forward overflows (true divergence) | stops | stops | stops: `... in 25 consecutive steps` |

## Before any relaunch (codex owns the run)

1. Apply the hardened `train.py`.
2. Make this CPU twin test a pre-launch gate.
3. Warm-start the single phase from the preserved checkpoint (`single.pt`, step 18,000, dev-BCE 0.1341, sha `75c37c92…`; zcode #1687). The input path (a private dataset with the checkpoint, or the failed version's output) is codex's or the owner's call.
4. Optionally, use both T4s.
