#!/bin/bash
# l3_tims, PARALLEL start (Claude 07-12, owner OK). Same arm and recipe as tb_l3_tims.sh (tb_finetune.py on l3_ddp_adv,
# lr 5e-5, <=15 epochs, patience 3); timing only differs. The holdout stage starts when L3's holdout stage has ended
# (L3 final_model.pt exists = refit running, best_validation_model.pt final), in parallel with L3's refit. The refit stage
# waits for L3's training_result.json (TB_FT_WAIT_REFIT). L3 writes config.json only at its end, so the view carries the
# config rebuilt by gen_ddp_config.py (method identical to the real file on L and L2); compared with L3's real one at the end.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
L3=$TB/l3_ddp_adv; V=$TB/view_l3_ddp_adv_p; G=$TB/view_l3_cfg/config.json
until [ -f $L3/final_model.pt ]; do sleep 120; done
echo "L3 holdout stage ended $(date -u +%FT%TZ)"
mkdir -p $V/bundle && ln -sfn $L3/best_validation_model.pt $V/bundle/best_validation_model.pt && ln -sfn $L3/final_model.pt $V/bundle/final_model.pt \
  && cp $G $V/bundle/config.json && ln -sfn $TB/s2_adv/work $V/work && ln -sfn $TB/s2_adv/kit_staged $V/kit_staged
export TB_FT_WAIT_REFIT=$L3/training_result.json
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_finetune.py $V $TB/l3_tims; rc=$?
python3 -c "import json,sys; a=json.load(open(sys.argv[1])); b=json.load(open(sys.argv[2])); d={k:(a.get(k),b.get(k)) for k in set(a)|set(b) if a.get(k)!=b.get(k)}; print('CONFIG_CHECK', 'identical' if not d else d)" $G $L3/config.json
exit $rc
