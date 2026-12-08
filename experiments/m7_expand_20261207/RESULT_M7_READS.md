# M7 reads (PREREG_TRACKB.md addendum TB-M7; PREREG_M7_MEASURE_CK.md)

## Read 1: recovery on NP-DEV 300 (one read, 08-12-2026 22:31 UTC)
Report `results/measure_step1s.json` (sha256 56f5543c…), written by `m7_measure_ck.py` (sha256 feb14430…) on node2 at
22:30:31Z. The measure stage took 18.5 minutes on 24 workers; the two earlier runs of `m7_expand.py measure` ran for
hours without a report.

| Quantity | Value | Gate |
|---|---|---|
| M7 products, unique standard IK14 | 29,160,251 | |
| Panel identities recovered (metric key or standard IK14 inside ±10 ppm) | 151 of 300 | |
| Recovered among the 11 with the right neutral mass but no PubChem candidate | **5 of 11** | ≥ 2: **pass** |
| M7 products per ±10 ppm window, all | median 837, p90 4,440, max 29,289 | |
| M7 products per ±10 ppm window, not in PubChem | **median 811.5**, p90 4,399, max 29,183 | median ≤ 2,000: **pass** |
| PubChem reference per ±10 ppm window | median 4,328.5 | |

The 5 recovered keys: APEJMQOBVMLION, CHJJGSNFBQVOTG, GDSVDEUYRBIVIJ, HPNMFZURTQLUMO, PHSPJQZRQAJPPF.

Limits of this read:
* It uses labels on a development panel. It measures whether the truth is among the M7 products, not its rank and not
  a leaderboard effect.
* The 300 panel keys were removed from the seeds, so a recovered identity was built from another seed.
* A median of 811.5 added candidates per window means the truth competes with that many extra structures.

## Pack and tier (no read)
* `pack_v1`: 29,160,251 rows, 28,700,744 not in PubChem, 29 band files, 1.40 GB (`results/pack_v1_manifest.json`).
* `vt_tier_v1`: 28,688,179 rows (formal charge 0, not in PubChem, not a seed), 3.3 GB
  (`results/vt_tier_v1_manifest.json`).

## Read 2: overlap with vt0
Running since 22:35:27Z (`vt0_overlap.py`, unchanged). Gate: at least 1 of the 5 recovered identities is not in vt0.
The result is added here when `vt0_overlap.json` exists.
