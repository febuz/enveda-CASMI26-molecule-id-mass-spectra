Private access repair and Google session boundary
================================================

The Google browser session and the Kaggle API are separate authentication
systems. The user reported "Your Google Account was signed out on a different
tab". Browser retries and profile switching stopped. The agent cannot restore
that Google sign-in through a notebook change. No cookies, passwords or MFA
were extracted. A pending user sign-in must not be treated as completed.

The saved Colab run established public DreaMS FP32 and untrained-transformer
numerical passes on Tesla T4. Private SynapseML, H2O and frozen-checkpoint
validation remain NOT RUN. Saved private attempts first failed SDK
authentication (its IPython failure path raised NameError), then rejected the
Colab secret format. The actual saved secret was not verified; a stale
environment value is only a hypothesis. See the redacted failure receipt in
reports/progress_20261117/colab_public_v1/private_auth_failure.json.

Changes in the GitHub notebook source
-------------------------------------

``experiments/campaign_20261117/private_kaggle_access.py`` is embedded by the
explained-notebook generator. It accepts raw tokens, quoted tokens and a single
KAGGLE_API_TOKEN assignment. It checks both supported Colab secret names before
falling back to the environment. Invalid values do not cause a traceback; the
optional private phases receive an explicit NOT RUN receipt.

Private calls run in bounded SDK 2.2.5 child processes with one attempt per
operation, a verified Kaggle username and redacted errors. Missing required
artifacts also prevent private phases from being enabled. No token appears in
the code, process arguments, receipt or Git. The credential remains only in the
runtime environment where the SDK expects it.

Live API inspection found another interface bug: kernels_status returns an SDK
response object. Serializing it with default=str produces a string, not a
dictionary. The adapter now explicitly returns its status field as a dictionary
so the trained-checkpoint cell can see COMPLETE.

Validation scope
-----------------

The private Kaggle CPU notebook
https://www.kaggle.com/code/develuse/casmi26-private-access-interface-smoke
uses synthetic credential strings and an offline SDK stub. Its small receipt
tests parsing, alias fallback, SDK object serialization, controlled auth
failures, account mismatch and nonfatal missing/invalid credentials. This is
an interface test, not live Colab authentication or chemical accuracy evidence.
Read its receipt and VERSIONS entry for the actual completion status.

Version 1 completed on Kaggle CPU: all 20 fixtures passed in 0.4741 seconds.
The receipt is reports/progress_20261117/private_access_smoke_v1/
private_access_smoke_report.json. Its source SHA-256 matches the embedded
private-access helper. No GPU quota was used by this test.

Separately, the real local control API authenticated as develuse on 17 November.
Both official submission references 58383900 and 58385027 remained COMPLETE,
with empty public/private score fields. No new submission or model training was
performed by the repair. No MRR/RMSE improvement or medal likelihood is inferred.

The updated source notebook has no executed outputs and has not been rerun in
Colab. This GitHub update does not overwrite the saved shared Drive notebook.
When normal Google access is restored, update that existing file while
preserving its ID and genuine public execution evidence, then validate the
private phases in the actual T4 runtime.
