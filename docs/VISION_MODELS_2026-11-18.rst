Vision models on Kaggle: availability and controlled testing
==========================================================

Kaggle's authenticated Models API confirmed official Qwen3-VL 2B/4B variants,
Qwen2.5-VL 3B, and Gemma3 4B vision variants. Qwen3-VL 2B Instruct version1 is
our first test: 2,127,532,032 parameters, Apache2.0. The official Kaggle artifact
reports8,526,206,868 uncompressed bytes; do not confuse artifact size with live
FP16 GPU allocation. The HF publisher revision is
89644892e4d85e24eaac8bacfd4f463576704203. Actual mounted Kaggle files are hashed
independently in model_manifest.json, rather than assumed equal to HF files.

Primary sources:

* https://www.kaggle.com/models/qwen-lm/qwen-3-vl
* https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct
* https://github.com/QwenLM/Qwen3-VL
* https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/rules

The competition permits reasonably accessible external models, subject to
host-specific prohibitions. Generic multimodal pretraining exposure to public
spectra/structures is not established. This branch is an exploratory test,
separate from the approved domain-specific MIST/GLACIER model lineage; there is
no claim that a host individually approved Qwen, or that it improves CASMI.

No weights or datasets were downloaded to the laptop. The official Kaggle model
is mounted directly. Small pinned Transformers/tokenizer/hub wheels were staged
in a CPU notebook for offline use. The T4 worker has no pandas package and no
internet, and exits before the notebook renders its report and example image.

Version1: successful CUDA, inadequate free-output contract
---------------------------------------------------------

The12-identity reused development probe completed on a TeslaT4 in128.91 worker
seconds, with5,007,578,624B peak Torch allocation. The model did process images.
Its requested JSON candidate order was valid for0/12 text and1/12 vision calls.
Therefore the unchanged MRR0.088889 mostly measures the original fallback,
not a successful vision identification channel. No accuracy gain is claimed.

Exact v1 sources and receipts are retained.9,568,256B remained allocated before
worker exit; the report does not describe live Torch allocation as zero.

Version2: direct candidate-label likelihood
-------------------------------------------

The fixed follow-up uses32 hash-selected reused development identities, no
answer-based selection, and no fresh/hidden test access. Instead of generated
JSON, obtain next-token logits for five single-token candidate letters. Average
the restricted probabilities across two fixed randomized display permutations.
Rank those five candidates and preserve original ranks6--25. Repeat a vision
fixture and require probability agreement within1e-4. No fitting is performed.

Both modes receive the same numerical top20-peak text and candidate SMILES.
The vision mode adds a plot of up to64 observed peaks, with no molecule names,
true formulae or answer structures. Consequently a future measured gain could
include the extra peak information; it would not isolate image representation
alone. A later matched64-peak-text control is required before that stronger
claim. Five-way letter probabilities are not calibrated whole-catalogue
correctness probabilities. Report MRR/top1, paired identity uncertainty,
numerical repeatability, runtime and actual GPU memory separately.

No production promotion follows this small reused development experiment.
Version2 completed on a real TeslaT4, with32/32 valid orders in each mode.
The worker took290.61seconds and peaked at4,814,961,152B. The repeated candidate
probability vector matched exactly. No pandas, fresh confirmation or hidden
test data were accessed. Results on the same32 identities:

======================= =========== ===========
Method                  MRR@25      Top1
======================= =========== ===========
Original baseline       0.226042    0.187500
Qwen2B text only        0.125521    0.031250
Qwen2B text plus image  0.139583    0.062500
======================= =========== ===========

Image minus text MRR is+0.014063, with paired95% interval[-0.010938,0.052083].
This does not establish a positive image benefit. Both LLM variants trail the
original baseline in this exploratory sample; neither is promoted. These are
not official scores.

The4B comparison also completed offline on a real TeslaT4. It has4,437,815,808
parameters, took275.40worker seconds and peaked at9,981,743,616B. Both modes
gave32/32 valid orders; repeat probability error was zero. On the same32 IDs,
text MRR was0.131771 and image+text MRR0.144792, both below baseline0.226042.
Image minus text was+0.013021, paired95% interval[-0.010938,0.042188]. There is
no reliable positive image gain established, and4B is not promoted either.

4B notebook: https://www.kaggle.com/code/develuse/casmi26-qwen3-vl-4b-vision-t4

Notebook: https://www.kaggle.com/code/develuse/casmi26-qwen3-vl-vision-t4
