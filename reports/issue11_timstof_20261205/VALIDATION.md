# Issue #11 validation record

The remote kernel `develuse/casmi26-timstof-manifest-verify-20261205/3`
completed on Kaggle CPU. Its output was downloaded and checked against the
pinned values before this record was staged. The v1 run is retained as the
row-only predecessor; v2 was rejected before evidence collection because its
embedded freeze source had an indentation error.

The kernel resolved all 414 manifest rows exactly against the mounted official
train snapshot (`9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98`,
2,539,608 rows), found `instrument_type=timsTOF` on all 414 rows, and retained
the frozen manifest hash. The raw-key exposure check found 19,592 train rows
under 162 of the 164 union keys. This confirms exposure, rather than proving
independence.

The worker's `pandas_imported=true` field describes the Kaggle notebook
environment. The worker source itself imports `pyarrow` and does not import,
construct or call pandas. This is recorded rather than hidden.

The v3 freeze passed all assertions: 414 rows, 156 identities, disjoint DEV /
HOLDOUT groups with the expected 46/34 NP and 39/37 synthetic split, and a
164-key union of the 156 metric and 156 raw keys. Eight identities have a
different metric key; the exclusion JSON is pinned by SHA-256
`2c497af479d02b7ec075d9d27f56b71b5043cf59c2d2c0135920ce5d61f9f570`.

The source readback matched the staged worker byte-for-byte. The kernel is a
metadata-only check: no model inference, GPU run, ranker audit or competition
submission was performed. The exposure count is a reason to retrain, not an
independent holdout result.
