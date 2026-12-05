# Issue #11 validation record

The remote kernel `develuse/casmi26-timstof-manifest-verify-20261205` completed
on Kaggle CPU. Its output was downloaded and checked against the pinned values
before this record was staged.

The kernel resolved all 414 manifest rows exactly against the mounted official
train snapshot (`9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98`,
2,539,608 rows), found `instrument_type=timsTOF` on all 414 rows, and retained
the frozen manifest hash. The raw-key exposure check found 19,592 train rows
under 162 of the 164 union keys. This confirms exposure, rather than proving
independence.

The worker's `pandas_imported=true` field describes the Kaggle notebook
environment. The worker source itself imports `pyarrow` and does not import,
construct or call pandas. This is recorded rather than hidden.

The source readback matched the staged worker byte-for-byte. The kernel is a
metadata-only check: no model inference, GPU run, ranker audit or competition
submission was performed.
