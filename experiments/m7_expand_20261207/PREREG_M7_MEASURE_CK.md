# M7 read 1 and read 2: checkpointed rerun (addendum to PREREG_TRACKB.md, TB-M7)

**Written 08-12-2026, 22:11 UTC (date -u), before any M7 measure report or vt0 overlap count exists.**
The two earlier runs of `m7_expand.py measure` on node2 ended without writing a report, so no number of read 1 or read 2
has been seen:
* run 1: started 07-12 23:33Z, lost at the node2 reboot of 08-12 06:20Z;
* run 2: started 08-12 06:23Z, paused at 07:20Z for the two-GPU DDP job (bus #2108), lost at the power cycle of 21:37Z.

**Owner, 08-12 about 22:05Z:** "plan de m7_expand opnieuw in. Als er ruimte is laat het vannacht al lopen, verbeter het
protocol met meer checkpoints voor minder tijdsverlies als er weer iets gebeurd".

## What changes
* **Read 1** is computed by `m7_measure_ck.py` instead of `m7_expand.py measure`.
  * The definitions are unchanged and are imported from `m7_expand.py` (sha256 05759a9a…): the ±10 ppm windows on the
    NP-DEV 300 panel, the metric key, the hit rule and the report keys.
  * Three implementation differences, listed in the script's docstring:
    * the representative row per standard IK14 is the first in shard order (before: any row);
    * "not in PubChem" is an anti-join on the standard IK14 (before: `is_in()` against about 105.9M values, the line
      both lost runs had reached);
    * metric keys are joined on the SMILES (before: `replace_strict`).
  * Checkpoints: the in-window table, one file plus receipt per chunk of 2,000 SMILES, the PubChem membership table,
    and the report. A rerun verifies each receipt's sha256 and skips what is done.
* **Chain** `chain_measure_pack_v2.sh`: measure → pack → tier → overlap, with a `.done` marker per stage, `flock`, and a
  stop after 3 failures of one stage. The knight2 crontab starts it every 10 minutes as a watchdog (tag
  `casmi26-m7-chain-watchdog`), so a crash or reboot costs at most 10 minutes plus the chunks in flight.
* **CPU:** `cap95.sh`, `taskset -c 36-47,84-95`, nice 15, 24 workers: the rule of bus #2108 for CPU jobs next to a
  two-GPU DDP job.
* **Pack, tier and read 2** (`m7_expand.py pack`, `make_m7_vt_tier.py`, `vt0_overlap.py`) run unchanged, with the
  arguments of the v1 chain.

## What does not change
* The gate, the integration, the forecast, the decision rule and the timing of addendum TB-M7.
  * Gate: at least 2 of the 11 absent-from-PubChem identities recovered; if read 2 exists, at least 1 of those not in
    vt0; median M7 products not in PubChem per ±10 ppm window at most 2,000.
* One read per criterion. The first session that sees `measure_step1s.json` (and later `vt0_overlap.json`) reads it once
  against the gate, posts it on the bus and records it in the AUDIT. Nothing is tuned or re-read.
* No new arm after 10-12 12:00 UTC.

## Code test before the run
`--smoke 3` runs all four stages on the first 3 panel keys, with its own checkpoint directory and output file. It only
shows that the code runs to the end. Its numbers are not read.
