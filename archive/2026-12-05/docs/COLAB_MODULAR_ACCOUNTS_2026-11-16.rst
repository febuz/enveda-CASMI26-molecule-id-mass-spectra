Colab modular test handoff -- 16 November 2026
=============================================

Start with the shared notebook index:
https://colab.research.google.com/drive/1tx7k84YnvCSltcm1jRaKVpjyBpv1gNm1.
The integrated notebook retains the user's existing shared file ID:
https://colab.research.google.com/drive/1qFsXLuBTQLX-5QSw6rxYFniqJbrZwfC3.

The connected Drive identity was read back as develusey@gmail.com. Ten separate
module files were uploaded to folder 1f95wrItslOZ34E42zmeHi9Y-tGnaOSfE. Every
module's raw bytes, the index and the integrated notebook were downloaded again
and compared by SHA-256 with their local generated sources. This establishes
file integrity, not successful execution or login to the other accounts.

Assignment
-----------

* 01 ehhauwert@gmail.com: actual CUDA tensor arithmetic and hardware.
* 02 edwinhauwert@gmail.com: RDKit identities, tautomers and production adduct parser.
* 03 develusex@gmail.com: Polars, Arrow and Parquet round-trip/schema checks.
* 04 develusey@gmail.com: spectral retrieval tolerance and invariance contracts.
* 05 vandemoniahw@gmail.com: pinned DreaMS CPU/GPU numerical parity.
* 06 tradehdej@gmail.com: raw, DreaMS-head and hybrid transformer numerical checks.
* 07 develuser@gmail.com: Spark/SynapseML fit and native-model parity.
* 08 develusen@gmail.com: Sparkling Water/H2O AutoML and MOJO parity.
* 09 develusey@gmail.com: GFN2-xTB feasibility/invariance.
* 10 develusey@gmail.com: GPU ensemble, MRR and ranking contracts.

The user explicitly reassigned 09 and 10 to develusey@gmail.com. The original
work-email shares were blocked by the receiving organisation's external-share
policy (ehmac.nl), or required an invitation to a non-Google account (deslag.eu).
No domain policy or notification settings were changed. The index has confirmed
reader-share responses for the other seven Gmail accounts; the per-module
writer-share responses are preserved in the manifest. Recipient login and
runtime-quota ownership have not been verified.

Execution status and scope
---------------------------

Colab execution is NOT RUN. There is no connected Colab runtime controller in
this session. Opening a notebook, changing its accelerator metadata or passing
local AST/source checks is not a Colab pass. Each notebook requests a T4 and
requires an allocated NVIDIA device before continuing. The CPU libraries in
02/03/04/07/08/09 remain CPU computations inside that T4 runtime; no TPU port or
GPU-accelerated xTB/Spark fit is claimed. Per-account OAuth is interactive and
checks the returned API email against the assignment, without logging secrets.

Workers run in separate processes and exit to release model/GPU contexts.
Polars/Arrow/native Parquet paths avoid pandas DataFrame conversions. Spark,
RDKit and xTB workers use isolated environments without pandas. GPU fixtures
test numerical contracts; they do not establish higher chemical MRR. MIST and
GLACIER remain explicitly not run by the module-05 implementation.

The notebooks do not automatically log in, rotate accounts or pool free quotas.
They support normal independently selected interactive runtimes. Model/data
assets stay on the provider; only small receipts return locally. A failed worker
preserves its log and is not relabelled passed. There is no automatic model
promotion or official submission.

Reproduction and evidence
--------------------------

``experiments/campaign_20261116/make_account_modules.py`` builds the ten modules.
``make_account_index.py`` builds the index from the verified Drive manifest.
``make_shared_colab.py`` builds the integrated notebook, including frozen
checkpoint recovery version 2 and the module-index link. The index generator
needs the tracked small Drive manifest; it does not need a dataset or model.

``reports/campaign_20261116/account_notebooks_drive.json`` records exact IDs,
URLs, assignments, share outcomes and per-file SHA-256 values.
``account_index_verified.json`` and ``colab_verified_update.json`` record the
final raw-file readbacks. Signed temporary download URLs are not stored.

Next action: run the assigned module interactively on a T4 and return its
receipt ZIP. Check test scope, actual device, dependency versions and failures
before setting colab_tested=true. Run the same fixtures on Kaggle to establish
dual-platform validation. Previously executed Kaggle experiments have their own
versioned evidence and do not establish that these new Colab files have run.
