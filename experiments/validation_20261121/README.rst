Strict neural retraining branch
===============================

The first normalization job produces a provisional canonical identity manifest.
It does not evaluate predictions. strict_split.py expands the reserved identities
to ALL matching scaffolds, including previously consumed molecules sharing those
scaffolds, and removes them before neural training. Unmapped and quarantined
identities are discarded. The original spectrum row index is preserved.

fpnet_strict_train.py is a separate MLP/peak-transformer branch derived from
experiments/fpnet_20261119/fpnet_train.py. It verifies the manifest SHA and full
training-input SHA. Identity aliases are combined before split selection. Inner
validation is determined by a fixed hash of the remaining scaffolds. Neither
DEV_RESERVED nor CONFIRM_RESERVED contributes training or early-stopping labels.
Old checkpoint weights are not loaded. Training runs for at most 170 minutes
plus preprocessing, under a 12,000-second Kaggle execution limit on T4.

Twelve synthetic split checks passed on Kaggle CPU. They do not establish real
model accuracy or certify the completeness of the historical exposure ledger.
The GPU branch has not yet completed. Colab parity is not claimed.

launch_when_ready.py is a local control-plane process only. It waits at most
three hours for the canonical manifest and checks, records intent before a Kaggle
API mutation, and requests one private T4 training run. It never trains locally.
Its receipt is reports/anti_overfit_20261121/strict_launch/request.json. An
ambiguous request requires receipt inspection; rerunning does not blindly submit
a second job. The downstream GPU run does not submit to the leaderboard.

The historical exposure ledger remains provisional. Before opening a fresh
confirmation score, reconcile all previous experiments and pretrained-model
memberships. Do not call internal isomer MRR a full retrieval score: it conditions
on the correct formula and a candidate set containing the truth.
