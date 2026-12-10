# CV5 out-of-fold aggregation (PREREG 11:35). CPU only.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
for k in 0 1 2 3 4; do until [ -f $Q/done/tb_eval_cv5_f$k.rc ]; do sleep 120; done; done
cd $TB && python3 $TB/cv5_oof.py $(echo $TB/eval/strata_cv5_f{0,1,2,3,4}.json | tr ' ' ',') > $TB/eval/cv5_oof.json && cat $TB/eval/cv5_oof.json
