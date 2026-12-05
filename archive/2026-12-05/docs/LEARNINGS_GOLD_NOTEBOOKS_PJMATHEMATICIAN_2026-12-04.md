# Lessons from pjmathematician's gold notebooks: GPU notebook engineering (2026-12-04)

Owner: "Leer van de gouden notebooks van https://www.kaggle.com/pjmathematician/code". Mission 0.45. Issue #15.

**Scope.**
- pjmathematician (Notebooks Master) has **no** CASMI26 notebooks. This was checked with the Kaggle API (competition filter and search) and on the rendered profile.
- The lessons therefore come from his most-voted notebooks: rsna-knee-d4-blend (265 votes, 0.946, Oct 2026), rsna-knee-d4-lite, Foursquare RAPIDS XGB + Spatial KDTree, and PII Mistral-7B inference.
- Only the source code was read, via `kernels pull`. No data or weights were used.

## What the gold notebooks do, and what that means for us

| # | Technique (source) | Our situation | Action |
|---|---|---|---|
| L1 | **Both T4 GPUs.** The notebook probes every CUDA device with a small conv and uses `cuda:0` and `cuda:1` in parallel. It refuses to run as a partial single-GPU job (rsna-knee-d4-blend). | Kaggle's T4 accelerator is **2× T4**. Our DreaMS D1, the V39p ICEBERG/GLACIER block and the FPNet scoring use **only `cuda:0`**, so half the GPU sits idle. | DreaMS test/library embedding and ICEBERG pairs: split the batches over two devices (two model replicas, one thread per device). That halves the wall time. |
| L2 | **Shared frozen prefix.** "Twenty member-specific tails share the verified frozen DINO prefix". The frozen part runs once, every ensemble member only runs its head, and the prefix is sha256-checked (`_shared_prefix_state_sha256`). | DreaMS (C6) and possible DreaMS heads: the backbone is frozen. | Compute the DreaMS embedding once per spectrum (D1) and let every consumer (analog kNN, possible heads, JESTR-like fusion) reuse it. Pin the hash of the shared part. |
| L3 | **Overlap CPU preparation with the GPU pass.** A ThreadPoolExecutor prefetch: "host preparation stays bounded and overlaps the active GPU pass". | `dreams_embed.py` prepares each batch serially in Python and then waits for the GPU. The driver's RDKit candidate work and GPU scoring are serial too. | Prefetch with 1–2 threads: batch k+1 is prepared while the GPU runs batch k. Bounded queue, so memory stays flat. |
| L4 | **Run budget as a hard guard.** `rsna_deadline()` raises once `TIME_BUDGET` is exceeded: "no incomplete output may be submitted". | Our driver can degrade quietly (`degraded`, `full_limit` counters exist). | Keep a deadline per block with an explicit abort, instead of partial output. That fits our "first time right" rule. |
| L5 | **Large temporary arrays in a scratch memmap.** Below a RAM threshold the array stays in RAM; above it, a memmap goes in `/kaggle/temp` or `/tmp` and is unlinked after use. | C10 makes the library 2.5× larger (LT 1.45 GB). DreaMS emb256 is 1.3 GB. | Load library/embedding stores as `np.load(mmap_mode='r')` or a memmap, not as full copies. This matters for the CPU notebook RAM and for combining C10 with C6. |
| L6 | **Precision per stage.** TF32 is on (`allow_tf32`), fp16 autocast runs on T4, `non_blocking` transfers, `channels_last`, and `inference_mode` everywhere. | Our fp16 DreaMS run produced non-finite rows. | Use fp16 only where the maths allows it, and check the parity against fp32 on 256 samples as a gate (as in D2 stage 0). TF32 is safe for the matmuls. Keep fp32 where differences of sums matter, such as the graphormer bias. |
| L7 | **Fallback accounting.** Every fallback is logged and counted, and the submission is only written after schema, order, finiteness, hashes, model counts and fallback counts have been checked ("model failures remain fatal"). | The guard checks the output (29 checks), but fallbacks inside blocks are only partly counted. | Add a `fallbacks` counter per block to the driver audit. |
| L8 | **Rank-averaged ensembles.** The probabilities of 4 readers are averaged 25% each, converted to ranks, then blended. | Our fusion is `0.25·rrf(base) + 0.75·rrf(rk)`. | This confirms the rank-based blend. C6 D3 and C10 stay inside it (see the C6 pre-registration). |
| L9 | **Candidate generation by kNN, then a GPU ranker.** Spatial KDTree with k = 5/55 adaptive to the cohort size, then XGBoost on RAPIDS (Foursquare). | Same pattern: a library/mass window gives candidates, then the LightGBM rankers. | kNN on the DreaMS embeddings (C6) is the same step on spectra. Use an adaptive k (more neighbours for larger libraries, as after C10). |

## Immediate application

1. **D3 / test-time DreaMS embedding:** dual-T4 (L1), prefetch (L3), fp32 or TF32 (L6), a memmap store (L5).
2. **V39r runs on CPU:** if the run time with the 2.5× library becomes critical, there is a GPU variant through the existing `gpu_kernels.GpuLibrary` (sparse cosine on CUDA), plus L1.
3. **Every new GPU kernel:** a device probe for both T4s and a deadline guard (L4) as standard opening cells.

## For the 0.45 mission, a more direct source

- The top of the public CASMI26 leaderboard is **0.521**. Examples: alexchilton, "What Moved the Board: 78 Arms", with 106 votes; kozykappa, "Isomer Fusion AS355".
- alexchilton's 78-arm ablation shows which components actually moved the LB. Reading it as **knowledge** (code and text, no datasets) is the next learning source.
- Every component taken from it goes through our own due diligence and the replicability rule.

## Addendum (same day): the CASMI26 0.521 line as a source of knowledge

**Sources.** Read as code and text only, with no datasets used:
- alexchilton, "What Moved the Board: 78 Arms" (217 scored submissions, 0.333 → 0.521);
- obstacledeveloper, "V1.1 Metric Audit and Safe Tail".

**Board on 03-12.** Leader 0.573; gold line 0.535; 0.521 is rank 151 of 6,697.

| Lesson | Evidence there | Our situation | Action |
|---|---|---|---|
| **The biggest early steps came from fusing independent engines** | 0.333 → 0.378 → 0.385 came from fusing their own v53 list with a public FPNet engine list (+0.029, +0.007). Engine 2 joins through weighted RRF 1/(3+r_main) + 0.6/(3+r_engine2) (obstacledeveloper). | We have **one** engine. That is V33a at 0.385, the same level they reached on 01-10. | Fuse codex's own engine (#56, own FP weights, prvsiyan-style) with V33a through exactly this RRF, as one LB probe, once that engine runs. This is the largest structural lever for 0.45. |
| ICEBERG/GLACIER only re-ranks within the same formula, guarded so rank 1 cannot change | +0.010 (union), +0.008 ([M+H]+ only), +0.002 to +0.003 later | V39p is pending. Earlier for us, ICE+GL gave 0 on the LB. | GLACIER on [M+H]+ only (+0.006 there) is a one-knob check on V39p. |
| Safe tail: deduplicate by metric key after ranking, fill to 25 | V1 0.425 → 0.433 | `casmi_final.py` lines 284–290 already do this | None (verified). |
| A popularity prior in the pool re-rank gave +0.010 there | z(rank) + 0.15·(log SID + log PMID) | For us knownness/popularity was **−0.031** (V39e/f) | Do not port it. Our pool and test distribution differ, so it goes to the LB only as a one-knob probe, if at all. |
| One-knob tuning rarely helps | Of 78 arms, 5 gained more than +0.002 (max +0.006); 42 lost (max −0.047) | Matches our V39 series (±0.005) | Put effort into new signals (C10, C6, JESTR, engine 2), not into knobs. |
| A verbatim copy is not a verbatim score | A notebook that skips stages based on wall-clock time scored 0.497 instead of 0.515 | Our guard plus deadline lesson L4 | Never let stages switch off silently by time. Abort explicitly instead. |
