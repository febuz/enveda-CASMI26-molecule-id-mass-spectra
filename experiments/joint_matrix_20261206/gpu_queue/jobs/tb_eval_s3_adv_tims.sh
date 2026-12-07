#!/bin/bash
# Registered read for S3 (PREREG_TRACKB.md addendum S3): S3's best_validation_model on S2's candidate sets and S2's full
# spectra table, so the strata are the same as for S1/S2 (Claude 07-12).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; E=$TB/eval/arm_s3_adv_tims
mkdir -p $E && ln -sf $TB/s3_adv_tims/bundle/best_validation_model.pt $E/ && ln -sf $TB/s3_adv_tims/bundle/config.json $E/ && ln -sf $TB/s2_adv/bundle/validation_candidates.npz $E/
cd $TB && CAP95_NICE=0 $Q/cap95.sh python3 -u $TB/tb_eval_strata.py $E $TB/s2_adv/work $TB/s3_adv_tims/kit_staged $TB/eval/strata_s3_adv_tims.json
