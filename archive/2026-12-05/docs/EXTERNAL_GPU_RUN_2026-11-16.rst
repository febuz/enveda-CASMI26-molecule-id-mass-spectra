External GPU run: notebook prepared, connection still required
============================================================

Request and scope
-----------------

Use Google Colab, Deepnote or another free notebook provider for GPU development
and compatibility tests. Keep Kaggle GPU quota for short competition-platform
checks and final inference. Nothing is trained or tested on the laptop.

Prepared artifact
-----------------

notebooks/casmi26_colab_deepnote_gpu_validation.ipynb is self-contained and can
run in Colab or a Deepnote project with an assigned NVIDIA GPU. It embeds the
reviewable gpu_provider_validation.py and the frozen DreaMS adapter source.
Model weights and the private fixture download onto the remote provider only.

The notebook verifies:

* A real CUDA device is present; no CPU fallback is labelled a GPU pass.
* Official model revision and SHA-256 match the previously host-approved model.
* The fixed private fixture matches the Kaggle CPU anchor by SHA-256.
* Embeddings are finite, normalized and stable across batch sizes.
* GPU/CPU maximum absolute normalized error is below .002 and cosine above
  .99999, and cross-provider CPU reference values agree within tolerance.
* Measured throughput, GPU name, peak allocated memory, versions, source hashes
  and elapsed time are saved in gpu_provider_report.json.

The benchmark repeats a small fixed fixture; that measures runtime only.
It is not an independent identification benchmark and produces no MRR claim.
No training, hidden-label usage or competition submission occurs in this test.

Kaggle CPU anchor
-----------------

https://www.kaggle.com/code/develuse/casmi26-gpu-provider-cpu-reference

The exact same validation script runs on Kaggle CPU and saves a tiny embedding
reference and receipt in its versioned output. It consumes no Kaggle GPU quota.
The external notebook reads that reference through the authenticated Kaggle API.
KAGGLE_API_TOKEN must come from provider Secrets/environment settings, not a
notebook literal or Git. Supplied account passwords are not copied into files.

The Kaggle CPU anchor passed on 16 November 2026 at 05:21 UTC: 3 supported
fixture spectra, PyTorch 2.11.0+cpu, 35.56 seconds total and 4.92 repeated-fixture
spectra/second. Its device is CPU and gpu_used is false. The receipt's legacy
cpu_gpu error/cosine field names describe CPU self-comparison in this anchor;
they are not evidence of a GPU run. External cross-provider parity remains
unexecuted until a real connected GPU runtime returns its own receipt.
Evidence: reports/gpu_provider/cpu_reference/gpu_provider_report.json.

Current access finding
----------------------

The Browser runtime returned no available browsers; browser discovery returned
an empty list. No Cloud desktop execution tool is exposed in this session.
A provider account/password alone does not provide a controllable browser or
an authenticated notebook-execution API.

Available integration discovery found Deepnote and TinyFish, both not installed
or connected at the time of inspection. Deepnote can manage and execute
notebooks directly. TinyFish can provide browser access for the Colab UI.
They were offered for connection. No claim of account login, allocated GPU,
external execution or dual-platform success is made until an actual connection
and execution receipt is available. Do not work around this by reading browser
cookies or using an unsupported browser-control mechanism.

Cost and provider choice
------------------------

Colab offers free GPUs subject to availability and variable limits:
https://research.google.com/colaboratory/faq.html

Deepnote's education FAQ says GPU machine use requires a payment method;
do not assume that its free notebook tier includes free GPU compute:
https://deepnote.com/docs/education-faqs

No paid machine, subscription or credit purchase was started. Prefer Colab's
free allocation; another provider is acceptable if it actually offers free GPU
access within the user's account and no purchase is required. Accounts are
not rotated to evade provider resource limits.

Run after connection
--------------------

1. Verify the active account; retain the intended private project visibility.
2. Import/open the prepared ipynb and select the provider's free GPU option.
3. Supply the existing Kaggle token through Secrets; never display its value.
4. Run all cells and read gpu_provider_report.json. A hardware selection alone
   is not a successful GPU test.
5. Commit only the small receipt/metrics. Set colab_tested or Deepnote-tested
   status only for a provider with a genuine execution record.
6. Then run the same selected method on Kaggle's short compatibility fixture;
   compare hashes/numeric tolerance before any model promotion.
