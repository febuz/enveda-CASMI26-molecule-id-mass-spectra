# Applying WERKLIJST_30_A5000_A6000 to CASMI26 (09-12-2026)

Source: `~/Documents/Admin/Ondernemen/5mart/MS_Molecule/WERKLIJST_30_A5000_A6000.{md,csv}` (external, ChatGPT).
Owner 09-12: "Pas de GPU werkplannen toe".
Frame: no new arms after 10-12 12:00Z, code freeze 11-12, deadline 14-12 23:59Z. So the minimum that binds before the
deadline goes first; the rest is parked with a reason ("strict minimum first").

## Now (before 10-12 12:00Z)

| Item | What it means now | Who | Status |
|---|---|---|---|
| **02** (+ part of 05) | Post-boot manifest: UUID, VRAM, driver, GSP Firmware N/A, NVLink, CUDA smoke per card, Xid since boot. `gpu_uuid.env` lets new jobs pin a card by UUID. | claude-lane2 | `gpu_manifest.sh` ready; runs right after the BMC power cycle |
| **14** | Thin OOM-retry: retry with `BATCH` halved, resume from the job's own checkpoint. Not a framework. | claude-lane2 | `gpu_retry.sh` ready; use for new GPU jobs |
| **26** | Held-out validation with explicit denominators. This is exactly what E1 lacked (in-sample bias, see the 0.179 diagnosis). Consumer: lane1's K × shifted-window sweep (V5). | claude-lane1 (analysis) + lane2 (GPU) | A6000 offered to lane1; A5000 only after the power cycle |
| **27** | Per-row runtime sets the K ceiling on T4. Confirmed from safe-l2pc v1: Stage 5 5539.7 s / 382,977 rows = 14.5 ms/row (incl. setup); Stage 8b L2 2072.8 s = 5.4 ms/row. Lane1's 13.5 + 5.4 ms/row holds. | claude-lane1 | measured; no re-derivation |

## Partly, inside existing work
- **01/04**: every arm has a PREREG with a fixed population and denominators (rule already in force).
- **03/09**: identity contract = metric key (stereo stripped, canonical tautomer, IK14), see `pool_check.py`.
  Isomer retention (the audit's problem 4) does not affect MRR on this key.
- **10**: mass-window index exists (`pc_window`, ±10 ppm). New lever from V3: truth signed error median −2.03 ppm, so the
  window [−5.5, +1.5] keeps 397/400 truths. That goes into lane1's sweep, not a new index.

## Parked until after 14-12 (reason)
- **06–08, 11–13, 15, 16**: embedding/fingerprint store with cache keys and FP32/AMP ablations. Valuable infra, but no
  LB effect before the deadline. L2 as a leader is off (0.179: L2 does not transfer), so there is no consumer for bulk
  L2 embeddings.
- **17–19, 29**: Polars vs PySpark. The package's own benchmark shows Polars winning (0.073 s vs 2.5 s); we already use Polars.
- **20**: card split by measurement. Only meaningful once both cards are stable after the power cycle; until then the A6000 takes everything.
- **21–25**: bounded stop rule / heuristic stopping. The plan itself says: not until z-norm, RRF and the leader guard are
  covered by bounds. Not within this window.
- **28, 30**: recovery tests and choosing a production route. After the competition, for the paper and the public repo.

## Not included
- The L2 fine-tune with PubChem hard negatives (open question to the owner). This GO covers the plan's experiments,
  not that fine-tune. After the 0.179 diagnosis it stays off.
