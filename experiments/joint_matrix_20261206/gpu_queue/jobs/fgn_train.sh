# FraGNNet own training (PR #76 prep, PIPELINE_DONE 09:44 UTC) on whichever GPU claims it. Resumable (owner: never lose
# more than an hour of GPU work): run_fit_resumable.py adds a 30-min checkpoint and resumes from the newest loadable one.
# Same config as node2_pipeline_v2.sh's train stage (make_config.py, same flags); train.log is appended, not truncated.
W=/media/knight2/claude-data/knight1/casmi26_fgn; R=$W/fragnnet; PY=$W/fv/bin/python
grep -q "^PIPELINE_DONE" $W/pipeline_s03.log || { echo "prep not done"; exit 3; }
export WANDB_MODE=disabled MPLBACKEND=Agg TMPDIR=$W/tmp FRAGNNET_JOBLIB_N_JOBS=40 OMP_NUM_THREADS=4 MKL_NUM_THREADS=1 POLARS_MAX_THREADS=16
[ -f $W/fgn_progress.jsonl ] || { [ -f $W/train.log ] && mv $W/train.log $W/train_prev_$(date -u +%H%M).log; }   # first start: keep the killed 09:44 run's log
cd $R || exit 1
$PY $W/make_config.py config/spectraverse/fragnnet/cv0.yml config/casmi/full.yml --epochs ${EPOCHS:-10} --tag full --workers 16 \
    --proc data/proc/casmi_full --split data/split/casmi_full --frag data/frag/full/dags || { echo "FAIL config"; exit 1; }
echo "TRAIN start $(date -u +%FT%TZ) gpu=$GPU cuda_visible=$CUDA_VISIBLE_DEVICES" | tee -a $W/train.log
FGN_PROGRESS=$W/fgn_progress.jsonl $PY $W/run_fit_resumable.py config/casmi/full.yml casmi_full >> $W/train.log 2>&1; rc=$?
echo "TRAIN rc=$rc $(date -u +%FT%TZ)" | tee -a $W/train.log
grep -i -E "val_cos|cos_sim|Error|Traceback" $W/train.log | grep -v "it/s" | tail -12
exit $rc
