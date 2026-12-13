#!/bin/bash
# M7 chain v2 with checkpoints (Claude 08-12). Owner 08-12: "plan de m7_expand opnieuw in ... verbeter het protocol met meer
# checkpoints voor minder tijdsverlies als er weer iets gebeurt". Replaces chain_measure_pack_v1.sh and
# chain_tier_overlap_v1.sh, whose two runs ended without a report (reboot 08-12 06:20Z; power cycle 08-12 21:37Z).
# * Stages: measure (m7_measure_ck.py: per-chunk checkpoints) -> pack -> tier -> overlap. Each finished stage leaves
#   ck_v2/STAGE.done; a restart skips it. The measure stage resumes inside itself.
# * Safe to start any number of times: flock, so the knight2 crontab can run it every 10 min as a watchdog. After a crash
#   or a reboot the chain is back within 10 min and loses at most the chunks that were in flight.
# * A stage that ends with rc != 0 is retried at the next start; after 3 failures the chain writes ck_v2/STOP and stays down.
# * CPU rule of bus #2108 while a two-GPU DDP job runs: cap95 + taskset to CPUs 36-47,84-95, nice >= 10.
set -u
M=/media/knight2/claude-data/knight1/m7_expand_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
PCDIR=/mnt/pmem1/casmi26/data/pubchem_own/out; PC="$PCDIR/pubchem_own_*.parquet"
[ -d $M/step1s ] && [ -d $PCDIR ] || exit 0          # a disk is not mounted (yet): try again at the next start
cd $M || exit 0
mkdir -p ck_v2
exec 9> ck_v2/chain.lock; flock -n 9 || exit 0
[ -f ck_v2/STOP ] && exit 0
[ -f ck_v2/overlap.done ] && exit 0
LOG=$M/chain_measure_pack_v2.log
CPUS=${M7_CPUS:-36-47,84-95}; W=${M7_WORKERS:-24}
ts() { date -u +%FT%TZ; }
run() { CAP95_NICE=${M7_NICE:-15} $Q/cap95.sh taskset -c $CPUS "$@"; }
stage() {
  local n=$1; shift
  [ -f ck_v2/$n.done ] && return 0
  echo "$(ts) stage $n start (boot $(cut -c1-8 /proc/sys/kernel/random/boot_id), cpus $CPUS, workers $W)" >> $LOG
  "$@" >> $LOG 2>&1; local rc=$?
  echo "$(ts) stage $n rc=$rc" >> $LOG
  if [ $rc = 0 ]; then ts > ck_v2/$n.done; return 0; fi
  local f=$(( $(cat ck_v2/$n.fail 2>/dev/null || echo 0) + 1 )); echo $f > ck_v2/$n.fail
  [ $f -ge 3 ] && { echo "$(ts) stage $n failed $f times: STOP (remove ck_v2/STOP and ck_v2/$n.fail to retry)" >> $LOG; touch ck_v2/STOP; }
  return 1
}
stage measure run python3 code/m7_measure_ck.py --products step1s --panel in/pubchem_coverage_per_identity.parquet \
  --pubchem "$PC" --ck ck_v2/measure --out measure_step1s.json --workers $W || exit 1
stage pack run python3 code/m7_expand.py pack --products step1s --seeds seeds_v1.parquet --pubchem "$PC" --out pack_v1 || exit 1
stage tier run python3 code/make_m7_vt_tier.py --pack pack_v1 --out vt_tier_v1 --lp-const -7.6640625 \
  --lp-source "median of ishankarnick/casmi26-vtlp vt_lp_e1.npy (float16, 47702392 rows, sha256 3f25f53c...), node2 07-12" || exit 1
stage overlap run python3 code/vt0_overlap.py --pack pack_v1 --vt0 vt0_ref --measure measure_step1s.json \
  --panel in/pubchem_coverage_per_identity.parquet --out vt0_overlap.json --sample 50000 --workers $W || exit 1
echo "$(ts) chain v2 complete" >> $LOG
