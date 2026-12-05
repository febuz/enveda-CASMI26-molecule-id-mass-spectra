Explained Colab GPU demonstration -- 17 November 2026
======================================================

Existing shared notebook, preserved ID and permissions:
https://colab.research.google.com/drive/1qFsXLuBTQLX-5QSw6rxYFniqJbrZwfC3

The connected Drive identity is develusey@gmail.com. Permissions metadata
confirmed edwinhauwert@gmail.com as owner and both develusey@gmail.com and
ehhauwert@gmail.com as writers. The 31-cell source was uploaded in place and
raw-file readback matched SHA-256. The generator is
experiments/campaign_20261117/make_explained_colab.py. It uses the earlier
shared-notebook generator, then adds model explanations and live-status panels.

Live tests and historical evidence
-----------------------------------

The first tables explain frozen DreaMS, raw/hybrid spectrum transformers,
LightGBM/SynapseML, H2O Sparkling Water, soft specialists and fusion families.
Historical Kaggle measurements are explicitly labelled as such. They are not
inserted as fake executed Colab cell outputs.

Public DreaMS GPU/numerical tests need no private token. The optional private
Spark and trained-checkpoint phases use Colab Secrets. Without a token those
phases explicitly report NOT RUN; they are not relabelled passed. Spark and
H2O use host CPU inside a T4 runtime. The final live table reads only receipts
actually created in that runtime. Numerical/gradient fixtures are not chemical
accuracy evaluations. MIST/GLACIER remain outside the demonstrated live chain.

Initial access limitation
--------------------------

The Mac was inspected on 17 November: macOS 15.5, installed Codex.app displaying
ChatGPT, version 26.715.72359. Native window/menu automation works. The app
was waiting for its Google sign-in to finish, with a phone verification shown
for develusey@gmail.com. This user verification cannot be completed by the
agent. No saved passwords, cookies, MFA codes or protected macOS permission
databases were extracted or changed.

No browser was bound through the Browser tool at the check. Chrome extension
metadata checks in the relevant profiles found no matching official native
messaging host. This is a diagnostic finding, not proof about every possible
installation location. After sign-in, inspect Settings > Computer Use and
install/enable the official Chrome extension through the normal UI if needed.
Use the same signed-in Chrome profile; verify the actual active account.

Do not claim Colab execution, a selected T4, Run all completion or a working
Chrome binding from a file upload or an open tab. Those remain unverified
until the actual browser/runtime receipt is read. The initial limitation was
subsequently resolved for native Colab control, as recorded below.


Native Mac setup update
-------------------------

The official OpenAI extension hehggadaopoacecdllhhajmbjkdcmajg version
1.26.1102.11740 was installed through Chrome Web Store in Profile 3 (Edwin),
the profile containing the active Colab window. The store URL was followed
from the official OpenAI help page. Native macOS accessibility UI control
can operate that existing Chrome session; no cookies, tokens or MFA were
read from the profile. Chrome AXEnhancedUserInterface was enabled to expose
normal accessibility controls. This does not bypass macOS privacy permissions.

The desktop-app Google phone verification remains a separate pending sign-in.
The agent opened the updated Colab tab, observed the actual model explanations
and opened Runtime > Change runtime type using native UI. Actual T4 allocation
and Run all completion must be recorded separately after observing the result.

Observed Colab execution
-------------------------

Native macOS UI control subsequently started Run all in the existing T4 tab.
The active Colab identity at execution was ehhauwert@gmail.com, already a
verified writer of this file. This differs from the initial observed identity
edwinhauwert@gmail.com. Browser activity was concurrent; actions were guarded
against the exact notebook URL. An initial save conflict cleared; the Drive
file was read back with 14 genuinely executed code cells and saved outputs.
No uploaded historical scores were represented as live output.

Saved notebook: 106,074 bytes, SHA-256
063b1fabe0c366bec2b2389c31b03352167a8b5c41b33501de429e46fbdfe39f.
Small JSON receipts parsed from its HTML outputs are preserved under
reports/progress_20261117/colab_public_v1/. The raw executed notebook remains
in Drive; a local temporary copy is excluded from Git.

* DreaMS FP32: all eight batch sizes (1--128) passed on Tesla T4, 15,360 MiB,
  driver 580.82.07; complete GPU matrix 294.84 seconds.
* FP16: error at batch 1; larger batches stopped. BF16: numeric/stability
  failure at all attempted sizes. Neither reduced-precision mode is approved.
* Batch 32: 173.35 spectra/second, 1,848,003,072 bytes peak Torch allocation.
  Batch 128: 174.34 spectra/second, 5,956,293,632 bytes. The marginal speed
  gain is small; these are throughput fixtures, not novel chemical samples.
* Own transformer: raw, DreaMS-head and hybrid numeric/gradient fixtures passed
  in 3.75 seconds. This does not validate trained identification accuracy.
* SynapseML, H2O and frozen trained checkpoint: explicitly NOT RUN in this
  first execution because no Kaggle secret was available to the notebook.

The agent opened Colab Secrets to configure the already-authorized Kaggle
token using a masked field and cleared its temporary clipboard. Concurrent
Google sign-in displayed a native Touch ID prompt; successful secret storage
and notebook access were not verified. Do not claim that the private phases
are enabled. User completion/dismissal of that native authentication prompt
was requested before further secret input. No token was placed in source,
outputs or Git. The Chrome app binding remains separate from native UI control.

Subsequent private access and browser sign-out
----------------------------------------------

Later executed private cells failed SDK authentication (NameError on its
IPython exit path), then failed the token-format guard. These are genuine
failures; the actual saved secret was not verified. The user subsequently
reported a Google sign-out in another tab. Browser retries and profile switching
stopped. The real Kaggle control API still authenticates as develuse independently.

The source now gives explicit NOT RUN private receipts, handles secret aliases,
redacts bounded SDK child-process failures and serializes SDK status objects.
It has not been rerun in Colab. See docs/PRIVATE_ACCESS_REPAIR_2026-11-17.rst;
the public T4 results above remain the last verified Colab execution evidence.
