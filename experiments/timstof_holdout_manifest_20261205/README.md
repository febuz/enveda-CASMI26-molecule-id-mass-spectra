# Issue #11 — timsTOF cohort freeze and train-row verification

This directory records the completed first gate for issue #11. It is a metadata
and provenance check only: it does not train FPNet, train a ranker, generate
candidate panels, or inspect the sealed HOLDOUT labels.

## Remote result

The exact source was executed on Kaggle CPU as
`develuse/casmi26-timstof-manifest-verify-20261205/3` (complete). The readback
is retained in `reports/issue11_timstof_20261205/`.

| Check | Result |
|---|---:|
| Validation-manifest SHA-256 | `178ac4383d636dafc1b63ae2b16cab66bceed3b5fb456d884ef6a30202917798` |
| Manifest rows resolved against train | 414 / 414, exact fields and precursor mass |
| Manifest identities | 156 |
| Instrument column | `instrument_type` |
| Manifest rows labelled `timsTOF` | 414 / 414 |
| Official train rows | 2,539,608 |
| Official train SHA-256 | `9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98` |
| Raw exclusion keys present in train | 19,592 rows / 162 distinct keys |
| pandas imported | `true` in the Kaggle worker environment; the worker itself imports only Arrow |

The v3 freeze also passed every group assertion: 414 rows, 156 identities,
46 NP-DEV, 34 NP-HOLDOUT, 39 synthetic-DEV and 37 synthetic-HOLDOUT. DEV and
HOLDOUT groups are disjoint, and the metric/raw key mapping is one-to-one. The
union contains 164 keys (156 metric keys and 156 raw keys; eight identities
have a different metric key), with exclusion file SHA-256
`2c497af479d02b7ec075d9d27f56b71b5043cf59c2d2c0135920ce5d61f9f570`.

The 19,592-row exposure result is the reason the current checkpoints cannot be
used as an independent holdout. The verification proves the cohort and train
snapshot; it does not repair that exposure.

## Frozen-manifest builder

`freeze_manifest.py` performs the local, small-manifest checks and writes:

- one row per metric identity in `group_manifest.csv`;
- the union of metric and raw InChIKey14 values in `exclusion_keys.json`;
- `freeze_checks.json` with the split, identity, row and key-alias assertions.

The source is designed to run against the private 28 kB validation manifest,
not against a copied competition train file. The train-row verification remains
remote because the train file is approximately 3 GB.

## What remains open

The following acceptance gates are still unmet and therefore issue #11 must
remain open:

1. train a new FPNet with all 156 metric and raw identity keys excluded;
2. audit and exclude the same identities from ranker training and OOF features;
3. freeze the model, candidate pool and decision rule, then generate DEV panels;
4. evaluate DEV and sealed HOLDOUT with coverage, MRR@25, top-k, source/cohort/
   instrument strata, paired intervals, hashes and runtimes.

The open FP-training work is tracked in issue #56. No GPU job or official
submission was started by this gate.
