# CV5 fold 2: read of the fold fine-tune model on fold 2's own validation identities (PREREG 11:35).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
K=2; F=$TB/cv5/fold$K; B=$F/tims/bundle; E=$TB/eval/arm_cv5_f$K
until [ -f $Q/done/tb_cv5_f${K}_ft.rc ] && [ -f $Q/done/tb_cv5_f4_ddp.rc ]; do sleep 120; done   # reads after all fold DDPs
[ "$(cat $Q/done/tb_cv5_f${K}_ft.rc)" = 0 ] || { echo "cv5 fold $K fine-tune rc not 0"; exit 3; }
mkdir -p $E && ln -sf $B/best_validation_model.pt $E/ && ln -sf $B/config.json $E/ && ln -sf $F/validation_candidates.npz $E/
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_eval_strata.py $E $F/work $F/tims/kit_staged $TB/eval/strata_cv5_f$K.json
