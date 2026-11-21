Natural-product validation progress, 21 November 2026
===================================================

Official baseline remains public MRR@25 0.263, submission 58563078.
No new official submission was made for this work.

Development result
------------------
The Kaggle patterns-development job completed on 208,380 candidate rows and
214 training identities. No challenger passed its exploratory robustness gate;
V4 remained the reference. R+repeat clean minimum mixture-proxy delta was
-0.0107076 and perturbed delta -0.0182818. These are domain-mismatched legacy
DEV proxies, not NP confirmation or leaderboard measurements. CONFIRM was
not scored by the updated analysis.

Exposure inventory
------------------
Kaggle notebook develuse/casmi26-np-validation-inventory version 1 completed.
Of 275,810 raw training identities, 26,111 overlap COCONUT. The GNPS/RIKEN/
MoNA/MassBank subset has 22,794 unique identities, of which 253 are explicitly
excluded from the current FPNet. The other 22,541 were potentially available
for its training or monitored validation; this is not proof each was used for
a gradient update. Exclusion alone also does not prove that the 253 are fresh.
These are raw-key joins, not an alias-normalized independence certificate.

Next running computation
------------------------
develuse/casmi26-np-identity-manifest version 1 normalizes unique training
SMILES with pinned RDKit 2026.03.3, groups canonical aliases and scaffolds, and
writes provisional deterministic reservations. It does not evaluate spectra or
predictions. All data processing is remote; only small reports are downloaded.

Before new neural training, reserved identity exclusions must be expanded to
all reserved scaffolds for the strict scaffold-transfer test, including older
consumed identities sharing those scaffolds. Unparseable or inconsistent
structures are quarantined. Reconcile the provisional consumed-identity list
with all other historical experiments. Existing FPNet is not eligible for an
unseen-molecule claim on the new reservations. Retraining is required.

Artifacts
---------
* experiments/validation_20261121/inventory.py
* experiments/validation_20261121/build_identity_manifest.py
* experiments/validation_20261121/kaggle (private CPU inventory notebook)
* experiments/validation_20261121/canonical_job (private CPU normalization)
* reports/anti_overfit_20261121/np_inventory/np_inventory_report.json

No improvement in out-of-sample accuracy is claimed from this inventory.
