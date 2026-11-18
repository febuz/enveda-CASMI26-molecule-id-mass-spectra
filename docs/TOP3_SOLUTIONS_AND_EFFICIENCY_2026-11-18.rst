Top3 solution review and measured efficiency,18 November2026
==========================================================

Coverage and source confidence
------------------------------
Official MetaKaggle streamed on Kaggle CPU: 5261 deadline-window rows,227 with a verified final flag,173 with retrievable private ranks1..3 (517 teams). Window:2023-11-18 <= metadata DeadlineDate <2026-11-18.
All306 linked primary writeup bodies and all 91 linked historical final-submission notebook versions were retrieved and searched. Ten relevant notebook implementations were manually inspected beyond keyword hits. Automated tags do not demonstrate that a component caused a win.
This is all linked, retrievable material in this inventory, not a claim to read unavailable private source or every solution ever published.54 verified-flag competitions lack top3 rows; listed separately.740 other current notebooks by top3 authors are indexed but are not assumed final solutions.
Metadata deadlines can move. Three submitted notebook versions predate the rolling window (Nicht-MNIST2019 and two CAFA5 versions from August2023); keep that caveat when interpreting counts. Exact historical version numbers come from Submissions -> KernelVersions, not latest notebook code.
Provenance: reports/research/top3_solutions_2023_2026/*content_inventory.json and detailed_notebook_reviews.json. Full writeup prose and notebook outputs are not republished. No public notebook was executed locally.

Transferable active-code findings
---------------------------------
* LMSYS - Chatbot Arena Human Preference Predictions, final rank1: Active prepacked 8-bit-named Gemma asset, length ordering and two GPU workers. Notebook has stale 4-bit prose and an unused BitsAndBytesConfig. Writeup states GPTQ8bit and teacher/student distillation. Transfer: Distil a compatible CASMI ensemble; bucket variable spectra/formula graphs; verify quantized output rather than trusting headers. Limit: LLM token generation is not MIST GNN encoding; no CASMI quantization speed or MRR gain measured. Source: https://www.kaggle.com/code/sayoulala/v7-gemma-gptq?scriptVersionId=191029701

* BirdCLEF 2024, final rank3: Active ONNX loading and onnxruntime.InferenceSession calls. OpenVINO install is commented, not active runtime evidence. Transfer: Compare an exported compatible spectrum encoder with native PyTorch on the actual hardware. Limit: Do not describe this 2024 notebook as a measured OpenVINO solution. CPU/GPU provider and export operator coverage require own test. Source: https://www.kaggle.com/code/cpmpml/birdclef-2024-inf-ens-08?scriptVersionId=182640226

* BirdCLEF+ 2025, final rank3: Active ORT graph optimizations, intra/inter operation threads both1, parallel model calls via ThreadPoolExecutor, pre-exported ONNX model sidefiles. Transfer: Avoid nested CPU thread oversubscription; amortize model export outside inference. Limit: Not a measured speed multiplier on our Spark/MIST workload. Source: https://www.kaggle.com/code/leonshangguan/speedup-exp-of-bird2025-onnx-sub?scriptVersionId=243734023

* BirdCLEF+ 2025, final rank2: Active OpenVINO Core/read_model/compile_model on CPU; mounts pre-exported FP16 IR sidefiles; several complementary prediction channels. Transfer: Potential CPU export for fixed-shape spectrum encoders; neural GPU time can then be reserved for non-exportable branches. Limit: FP16 file storage is not proof of native CPU FP16 arithmetic or identical final rank. Pseudo-label controls need separate lineage. Source: https://www.kaggle.com/code/vladimirsydor/bird-clef-2025-ensemble-v2?scriptVersionId=243447401

* CZII - CryoET Object Identification, final rank2: Active TensorRT serialized .engine sidefiles are loaded through torch2trt; T4x2 patch inference and tiling. torch.compile alternatives are commented. Transfer: Prebuild compatible engines for fixed/bucketed shapes instead of compiling them during every scored run. Limit: Engine portability constrained by GPU/TensorRT/CUDA/shape; do not copy a CNN engine into MIST or use a Colab-built engine blindly. Source: https://www.kaggle.com/code/luoziqian/trt-sub-model-6tta-t4x2-patch-norm-v4?scriptVersionId=220902477

* NeurIPS - Open Polymer Prediction 2025, final rank1: RDKit physical/chemical descriptors with lru_cache/joblib Memory, plus tabular and pretrained molecular representation channels. Transfer: Precompute structure-only descriptors/embeddings keyed by the exact representation and official identity. Closest domain analogue among reviewed winners. Limit: Polymer property labels and 3D conformers are not MS/MS supervision; RDKit2025 dependency cannot replace competition metric2026.03.3. Source: https://www.kaggle.com/code/jsday96/polymers-tabular-bert-unimol?scriptVersionId=261947056

* Stanford RNA 3D Folding Part 2, final rank1: Five complementary RNA model/template paths, precomputed inputs, length-dependent work and overlapping chunks. Transfer: Use OOF-frozen ambiguity gates and per-query cost budgets. Keep spectra with all informative peaks unless a validated feature contract allows pruning. Limit: RNA best-of5 scoring differs from CASMI MRR@25; do not assume more diverse output improves rank1. Source: https://www.kaggle.com/code/naganohikaru/boltz2-tbm-rnapro-drfold2-protenix?scriptVersionId=300779853

* AI Mathematical Olympiad - Progress Prize 2, final rank1: Mounted TensorRT-LLM server sidefiles, bounded batch count, agreement-based early exit, per-problem time budget with carry-over. Transfer: Make expensive optional chemistry/forward scorers conditional on unresolved queries with a strict deadline reserve. Limit: Autoregressive reasoning/ReDrafter and L4-family FP8 reports do not establish T4 fingerprint encoder acceleration. Source: https://www.kaggle.com/code/darraghdog/nemo-skills-qwen2-5-14b-mix48-trtllm-redrafter?scriptVersionId=228756964

* Vesuvius Challenge - Surface Detection, final rank1: Per-case probability NPZ sidefiles are read then unlinked as cases complete; large ensemble is streamed. Transfer: Bound active working set; release intermediate candidate matrices between phases. Limit: Those probabilities are produced during inference, not a license to pre-store hidden CASMI answers. NPZ is not mmap-friendly. Source: https://www.kaggle.com/code/tonylica/nnunet-4-model-7-5-2-1-final-submit-so-long?scriptVersionId=300373304

* ROGII - Wellbore Geology Prediction, final rank3: An explicit feature-precompute script in mounted model artifacts, with controlled phase memory cleanup. Transfer: Package reusable preprocessing and dependency sidefiles with hashes and an input-generic fallback. Limit: Do not claim that a cached table tied to another test set generalizes to hidden spectra. Source: https://www.kaggle.com/code/tereka/rogii-exp417-gnll-five-groupkfold-submit?scriptVersionId=340176212

Measured tests, separate from winning writeups
--------------------------------------------
* Reused-development forum suite:947.15 ->56.86seconds (16.66x), with the same10624 rank lists/per-identity scores. Reuses an already audited baseline; not a full inference speedup.
* Seven storage formats on8192 real structures: packed4096-bit fingerprints4MiB vs dense FP32 128MiB (32x). Scores and32 top25 lists identical. ZSTD723979bytes, NPZ559487bytes. Warm reads only; NPZ is compact but not mmap-friendly.
* Packed CPU popcount scoring0.791s vs dense0.0805s in the original probe: compression alone can slow computation. Store compactly; unpack active batches for numerical kernels.
* 24 CPU deployment variants,7 warmed repeats: explicit dense single-thread reference0.07270s vs two-thread4096-row batching0.04864s (1.49x). All score bytes and top25 lists identical. Compact1024-row unpacking0.06923s at99.5MiB process RSS vs237.0MiB dense. These are compute microbenchmarks, not full prediction runs.
* 16 pretrained-MIST T4 configurations: FP32 batch320.4939s ->batch640.4122s (1.198x) on762 formula-feature rows from 32 reused development identities.32/32 MIST-only top25 orders equal; maximum probability error1.8e-07. Peak allocations346.7 ->402.3MiB. Does not include candidate scoring, installation or cold start.
* All 8 FP16-autocast configurations produced nonfinite probabilities and are rejected. Their rank outputs are invalid. No FP16 speed claim is accepted. Peak masses must also remain accurate: FP16 exceeded the fragment tolerance for91.05% of15034 measured m/z values; FP32 exceeded it for0%.
* 40 deployment configurations are not40 independently trained models. Kaggle passes do not imply Colab passes. No production configuration was silently changed.

Implications for a nine-hour notebook
-----------------------------------
Move stable structure normalization, exact Morgan bits, compatible model export and dependency wheels into versioned sidefiles. Include RDKit/feature/source hashes, bit order, shape, dtype and an input-generic cache-miss fallback. Never replace hidden-input inference with cached predictions for known IDs.
Prefer compact ZSTD/Parquet transport and mmap-compatible arrays when repeated access justifies decompression. Keep masses in accurate units. Measure native operations, host-device transfer, compilation and model loading separately; a faster kernel can lose once startup and packing are included.
Distillation and compatible-checkpoint averaging can reduce model count, but need an actual trained student and held-out MRR. Quantization, ONNX/TensorRT and confidence cascades remain separate research branches. TensorRT engines require matching GPU/CUDA/TensorRT/operator/shape contracts. L4 FP8 results are not T4 evidence.

Generalization result changes the model decision
-----------------------------------------------
The new Synapse/MIST-feature ranker improved reused332 development MRR from 0.28340 to 0.38736 (+36.68%) and top1 from72 to101 identities. It then FAILED the frozen128-identity confirmation: legacy0.67817 vs selected0.33491, delta-0.34326 (95% identity bootstrap[-0.41327,-0.27208]). It was rejected; no new official submission was requested.
The separate network reranker improved the same reused332 development MRR to 0.29550 (+4.27%), with5 more top1 identities. That branch has no new independent confirmation yet. Do not present either development gain as a confirmed public/private leaderboard improvement.
The previously locked128 confirmation identities have now been consumed once. They must not be reused as an untouched holdout after changing methods. The new augmentation pilot reserves a different128 real identities. Its foundation-model overlap remains unknown.
