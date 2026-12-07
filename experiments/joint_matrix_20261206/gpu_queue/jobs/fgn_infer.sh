# FraGNNet channel f (A1) on the r3 + FRESHDEV top-20 per view (Claude 07-12). PREREG_P1_P3 addenda "arm E1SF" (16:09 UTC
# 06-12) and "E1SF checkpoint and GPU inference" (07-12). GPU0 worker. Every step is skipped when its output exists, so a
# rerun after the 08:00 reboot resumes at the first unfinished step (the r3 run restarts from its beginning).
# 1. wait until the training ended (done/fgn_train.rc = 0 and no training process); give up at 05:30 UTC
# 2. copy the training's own epoch-best checkpoint next to the kept time checkpoint; one val pass over both (fgn_val.py);
#    the checkpoint with the higher val_cos_sim_0.01 is channel f's checkpoint
# 3. parity: the same 30 FRESHDEV views on CPU and on GPU; identical availability and max |d score| <= 1e-3, else stop
# 4. FRESHDEV, then r3, on GPU -> $J/f_r3/scores_long_f_{FRESHDEV,r3}.parquet
ulimit -n $(ulimit -Hn)
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; W=/media/knight2/claude-data/knight1/casmi26_fgn; R=$W/fragnnet; PY=$W/fv/bin/python
D=/media/knight2/claude-data/knight1/fgn_deploy_20261206; K=/media/knight2/claude-data/knight1/fgn_ckpt_keep_20261207
J=/media/knight2/claude-data/knight1/joint_matrix_20261206; O=$J/f_r3; mkdir -p $O $K
export WANDB_MODE=disabled MPLBACKEND=Agg TMPDIR=$W/tmp FRAGNNET_JOBLIB_N_JOBS=16 OMP_NUM_THREADS=4 MKL_NUM_THREADS=1 FGN_TMP=$D/tmp
[ -f $O/scores_long_f_r3.json ] && [ -f $O/scores_long_f_FRESHDEV.json ] && { echo "f output exists"; exit 0; }
until [ "$(cat $Q/done/fgn_train.rc 2>/dev/null)" = 0 ] && ! pgrep -u "$(id -u)" -f "^$W/fv/bin/python $W/run_fit_resumable.py" >/dev/null; do
  h=$(date -u +%H%M); [ "$h" -ge 530 ] && [ "$h" -lt 1200 ] && { echo "training not finished by 05:30 UTC"; exit 4; }
  sleep 60
done
echo "training done, start $(date -u +%FT%TZ)"
if [ ! -f $K/val.json ] || ! grep -q '"best"' $K/val.json; then
  F=$(ls $R/tmp_ckpt/model-epoch=*.ckpt | head -1); [ -n "$F" ] || { echo "no epoch-best checkpoint"; exit 5; }
  cp -p "$F" $K/final_$(basename "$F"); (cd $K && sha256sum *.ckpt > SHA256SUMS)
  (cd $R && $PY $D/fgn_val.py config/casmi/full.yml $K/val.json $K/time-epoch=004-step=0010504.ckpt $K/final_$(basename "$F")) > $K/val.log 2>&1 \
    || { echo "val pass failed rc=$?"; tail -20 $K/val.log; exit 6; }
fi
CK=$(python3 -c "import json; print(json.load(open('$K/val.json'))['best'] or '')"); [ -f "$CK" ] || { echo "no best checkpoint"; exit 6; }
echo "checkpoint $CK $(sha256sum $CK | cut -c1-16) $(date -u +%FT%TZ)"
if [ ! -f $O/parity.json ]; then
  for dv in cpu cuda; do
    $PY $D/fgn_infer.py dev --set FRESHDEV --n-mids 30 --ckpt $CK --out $O/parity_$dv --device $dv --threads 8 --workers 2 > $O/parity_$dv.log 2>&1 \
      || { echo "parity $dv rc=$?"; tail -20 $O/parity_$dv.log; exit 7; }
  done
  python3 - $O <<'EOF' || { echo "parity failed"; cat $O/parity_failed.json; exit 7; }
import json, sys
import polars as pl
o = sys.argv[1]
a = pl.read_parquet(f'{o}/parity_cpu/scores_long_f_FRESHDEV.parquet').select('mid', 'cand_key', 'available', pl.col('score').alias('c'))
b = pl.read_parquet(f'{o}/parity_cuda/scores_long_f_FRESHDEV.parquet').select('mid', 'cand_key', pl.col('available').alias('ab'), pl.col('score').alias('g'))
t = a.join(b, on=['mid', 'cand_key'], how='full', coalesce=True)
d = (t['c'] - t['g']).abs()
r = dict(rows_cpu=a.height, rows_gpu=b.height, rows_joined=t.height, available_cpu=int(a['available'].sum()), available_gpu=int(b['ab'].sum()),
         availability_equal=bool((t['available'] == t['ab']).all()), max_abs_diff=float(d.max() or 0), median_abs_diff=float(d.median() or 0),
         rule='identical availability and max |d score| <= 1e-3 (PREREG addendum E1SF checkpoint and GPU inference)')
r['pass'] = r['availability_equal'] and r['rows_cpu'] == r['rows_gpu'] == r['rows_joined'] and r['max_abs_diff'] <= 1e-3
print(json.dumps(r))
open(f'{o}/parity.json' if r['pass'] else f'{o}/parity_failed.json', 'w').write(json.dumps(r, indent=1))
sys.exit(0 if r['pass'] else 1)
EOF
fi
for S in FRESHDEV r3; do
  [ -f $O/scores_long_f_$S.json ] && continue
  echo "infer $S start $(date -u +%FT%TZ)"
  $PY $D/fgn_infer.py dev --set $S --ckpt $CK --out $O --device cuda --threads 4 --workers 8 > $O/infer_$S.log 2>&1 \
    || { echo "infer $S rc=$?"; tail -20 $O/infer_$S.log; exit 8; }
  echo "infer $S done $(date -u +%FT%TZ)"; tail -1 $O/infer_$S.log | cut -c1-400
done
