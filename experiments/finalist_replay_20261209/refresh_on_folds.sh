#!/bin/bash
# Refresh the finalist replay on node2 whenever another cv5 fold model is finished (Claude, 9 December 2026).
# Scores the new folds (GPU 1, niced), replays Safe and RiskOn on every view scored so far, exports the case evidence
# and names the newest export in export_latest.txt. Stops after all five folds or after 12 hours.
R=/media/knight2/claude-data/knight1/finalist_replay_20261209
CV=/media/knight2/claude-data/knight1/trackb_20261207/cv5
SAFE=db239bc9cbb6b206d3c0b0972405a32b8565e782ace56e31e6779cc4f96b6607
RISK=81655c4883ef5df3cc4959adab5149d9f1bd79fc954ecf28b20a33721baf98a4
cd "$R" || exit 1
last=${1:-1}; start=$(date +%s)
while [ "$last" -lt 5 ] && [ $(( $(date +%s) - start )) -lt 43200 ]; do
  n=0
  for k in 0 1 2 3 4; do
    b=$CV/fold$k/tims/bundle
    [ -f "$b/resume_holdout.done" ] && [ -f "$b/training_result.json" ] && [ -f "$b/best_validation_model.pt" ] && n=$((n + 1))
  done
  if [ "$n" -gt "$last" ]; then
    tag=r$n; echo "$(date -u +%FT%TZ) folds=$n start $tag"
    if CUDA_VISIBLE_DEVICES=1 POLARS_MAX_THREADS=8 OMP_NUM_THREADS=4 nice -n 19 /usr/bin/python3 src/score_l2.py --notebook nb/safe_db239bc9.ipynb --inputs inputs --out l2_all --workers 12 > l2_$tag.log 2>&1; then
      POLARS_MAX_THREADS=8 OMP_NUM_THREADS=4 nice -n 19 /usr/bin/python3 src/replay.py --notebook nb/safe_db239bc9.ipynb --expect-sha $SAFE --inputs inputs --l2 l2_all/l2tims_score.parquet --out replay_${tag}_safe > replay_${tag}_safe.log 2>&1 &
      POLARS_MAX_THREADS=8 OMP_NUM_THREADS=4 nice -n 19 /usr/bin/python3 src/replay.py --notebook nb/riskon_81655c48.ipynb --expect-sha $RISK --inputs inputs --l2 l2_all/l2tims_score.parquet --out replay_${tag}_riskon > replay_${tag}_riskon.log 2>&1 &
      wait
      if POLARS_MAX_THREADS=8 nice -n 19 /usr/bin/python3 src/export_cases.py --inputs inputs --l2 l2_all --safe replay_${tag}_safe --riskon replay_${tag}_riskon --cases src/cases.json --out export_$tag/cases_evidence.json > export_$tag.log 2>&1; then
        echo $tag > export_latest.tmp && mv export_latest.tmp export_latest.txt; echo "$(date -u +%FT%TZ) done $tag"
      else
        echo "$(date -u +%FT%TZ) export or replay did not finish for $tag (see replay_${tag}_*.log, export_$tag.log)"
      fi
      last=$n
    else
      echo "$(date -u +%FT%TZ) scoring did not finish for $tag (see l2_$tag.log); retry in 10 minutes"; sleep 600
    fi
  else
    sleep 300
  fi
done
echo "$(date -u +%FT%TZ) refresh loop ended at folds=$last"
