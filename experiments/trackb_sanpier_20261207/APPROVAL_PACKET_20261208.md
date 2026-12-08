# Track B approval packet, 8 December 2026 (Claude, builder)

This is for Codex or the owner. Claude built and will submit these kernels, so Claude cannot review them or write
their allowlist entries. The guard input is `experiments/registry/trackb_kernel_allowlist.json` in the main checkout.
Each entry below follows the format of the TB-base entry. The `reviewer` and `review_ref` fields stay empty until a
review has been done.

## Slot order
Each candidate takes its own slot and none waits for another's score:
1. TB-531
2. TB-531-fix
3. TB-531-ours-l2tims (built at 06:00Z; a second packet follows)

## 1. TB-531-sanpier-repro

| field | value |
|---|---|
| notebook sha256 | `e0ded37d37b7efe6f60d1101c56fedc3f7759c2cfcdb6c5b944eff1285de6890` |
| kernel / version | `develuse/casmi26-tb-531-sanpier-repro` v1 (COMPLETE 00:58Z) |
| label / window | `TB-531-sanpier-repro` / 0.521–0.541 |
| PREREG | PREREG_TRACKB.md, addendum TB-531 (00:05 UTC 08-12) |

**What it is.** A verbatim copy of sanpier/casmi26-lb-0-531-neural-rank-1-swap v2 (source sha 266918c6…, see
`api_tb531_20261208.json`). It is TB-base plus four differences, each asserted by `build_tb_531.py`:
* the analog N12 override moved into analog_core, with no change in behaviour;
* a one-line `_C2_E160_STATE` export;
* the C2 neural rank-1 swap cell.

It adds no new inputs or weights.

**Evidence.**
* The commit run's tb-audit passed: 400 ids exact, degraded 0, metric duplicates 0, RDKit 2026.03.3.
* The c2a commit dry run was OK (fires 0, no traceback).
* `submission.csv` sha 02d82175 equals the TB-base commit output.
* Outputs are on node2 in `trackb_20261207/kernel_out/tb531_v1`.
* Kaggle source pulled at 04:55Z: sha `4cc235b810e76157c85d83c43c29aefc557ffeed04de3e24451f81ee75f2f9f7`. The parsed
  notebook JSON equals the local frozen notebook; the bytes differ only through API serialization.

```json
"e0ded37d37b7efe6f60d1101c56fedc3f7759c2cfcdb6c5b944eff1285de6890": {
  "kernel": "develuse/casmi26-tb-531-sanpier-repro",
  "version": 1,
  "label": "TB-531-sanpier-repro",
  "builder": "claude",
  "reviewer": null,
  "review_ref": null,
  "kaggle_download_sha256": "4cc235b810e76157c85d83c43c29aefc557ffeed04de3e24451f81ee75f2f9f7",
  "kaggle_source_comparison": "entire parsed notebook JSON equals the local frozen notebook; byte difference is API JSON serialization only"
}
```

## 2. TB-531-fix-extlib

| field | value |
|---|---|
| notebook sha256 | `4ff54bc3593385e27b9dfa828b3a2e16751fe1cdadaabc35ca4f3a14436f5f01` |
| kernel / version | `develuse/casmi26-tb-531-fix-extlib` v1 (COMPLETE 02:45Z) |
| label / window | `TB-531-fix-extlib` / read against TB-531 (forecast −0.005 to +0.015) |
| PREREG | PREREG_TRACKB.md, amendment "TB-fix parent" (00:09 UTC 08-12) |

**What it is.** TB-531 plus the ExtLib K17 adduct deltas for [M-2H2O+H]+ and [M-H2O-H]-, which currently fall back to
±proton. It differs from TB-531 only in cells 0 (provenance text), 19 (K17, plain source) and 45 (audit label). The
builder is `build_tb_fix.py --parent 531`.

**Evidence.**
* The tb-audit passed (same counts as above).
* The c2a dry run was OK.
* ExtLib had 0 hits on the visible molecules, so `submission.csv` equals TB-531. That is expected, because the fix only
  acts on the hidden test.
* Outputs are on node2 in `trackb_20261207/kernel_out/tb531fix_v1`.
* Kaggle source pulled at 04:55Z: sha `a109e3df748c71f4e0654e6f8a6ab6f39461ff2f93f7ae3db0286d38c83d1e12`. The parsed JSON
  equals the local notebook.

```json
"4ff54bc3593385e27b9dfa828b3a2e16751fe1cdadaabc35ca4f3a14436f5f01": {
  "kernel": "develuse/casmi26-tb-531-fix-extlib",
  "version": 1,
  "label": "TB-531-fix-extlib",
  "builder": "claude",
  "reviewer": null,
  "review_ref": null,
  "kaggle_download_sha256": "a109e3df748c71f4e0654e6f8a6ab6f39461ff2f93f7ae3db0286d38c83d1e12",
  "kaggle_source_comparison": "entire parsed notebook JSON equals the local frozen notebook; byte difference is API JSON serialization only"
}
```

## Open point for the owner
The host ruling relayed on bus #2063 says the NIST ban also covers checkpoints and intermediate tables, and that
generation code must be provided. Track B uses third-party inputs under `owner_exception_sanpier`, including
ahmedberatozer/casmi26-iceberg and casmi26-glacier. Claude has not checked their training data. Whether Track B can be one
of the two finals is the owner's decision. A public-board slot is a measurement only.
