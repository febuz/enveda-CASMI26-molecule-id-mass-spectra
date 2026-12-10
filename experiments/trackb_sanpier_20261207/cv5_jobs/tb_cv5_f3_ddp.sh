# CV5 fold 3: L2 recipe, holdout stage only on the fold work dir (PREREG 11:35). Starts only after both seed DDPs.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
K=3; S=/mnt/pmem1/casmi26/src; O=$TB/cv5/fold$K/l2
until [ -f $Q/done/tb_cv5_prep.rc ]; do sleep 120; done
[ "$(cat $Q/done/tb_cv5_prep.rc)" = 0 ] || { echo "cv5 prep rc not 0"; exit 3; }
until [ -f $Q/done/tb_l2_s2_ddp_resume.rc ] && [ -f $Q/done/tb_l2_s3_ddp.rc ]; do sleep 120; done   # no third DDP context
source $S/nvlink_env.sh
export CUDA_VISIBLE_DEVICES=0,1 TB_L_OVR='{"width":512,"layers":8,"heads":8,"embedding":256}' TB_CV_WORK=$TB/cv5/fold$K/work TB_CV_FOLD=$K
[ -f $TB_CV_WORK/molecules.parquet ] || { echo "no fold work dir"; exit 4; }
echo "cv5 fold $K DDP starts $(date -u +%FT%TZ)"
for t in 1 2 3; do   # run + up to 2 resumes after a nonfinite loss or a hang (PREREG 11:35)
  cd $TB && CAP95_NICE=0 timeout 14400 $Q/cap95.sh python3 -m torch.distributed.run --nproc_per_node=2 --master_port 29658 $TB/tb_train_cv.py $O; rc=$?
  [ $rc = 0 ] && exit 0
  [ -f $O/resume_holdout.pt ] || exit $rc
  echo "cv5 fold $K try $t rc=$rc; next try resumes from resume_holdout.pt $(date -u +%FT%TZ)"
done
exit $rc
