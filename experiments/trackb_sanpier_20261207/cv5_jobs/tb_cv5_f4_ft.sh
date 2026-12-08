# CV5 fold 4: timsTOF fine-tune, holdout stage only, on the fold work dir (PREREG 11:35). GPU0 lane.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
K=4; F=$TB/cv5/fold$K; B=$F/view
until [ -f $Q/done/tb_cv5_f${K}_ddp.rc ] && [ -f $Q/done/tb_l2_s2_tims_w2.rc ] && [ -f $Q/done/tb_l2_s3_tims_w.rc ]; do sleep 120; done
[ "$(cat $Q/done/tb_cv5_f${K}_ddp.rc)" = 0 ] || { echo "cv5 fold $K DDP rc not 0"; exit 3; }
mkdir -p $B && ln -sfn $F/l2 $B/bundle && ln -sfn $F/work $B/work && ln -sfn $TB/s2_adv/kit_staged $B/kit_staged
[ "$(readlink $B/work)" = "$F/work" ] && [ "$(readlink $B/bundle)" = "$F/l2" ] || { echo "view does not point at the fold"; exit 4; }
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $TB && CAP95_NICE=0 timeout 10800 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_finetune_cv.py $B $F/tims
