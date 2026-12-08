#!/bin/bash
# Registered read for L-tims on TB-L's candidate sets / S2 spectra table (Claude 07-12).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; E=$TB/eval/arm_l_tims
mkdir -p $E && ln -sf $TB/l_tims/bundle/best_validation_model.pt $E/ && ln -sf $TB/l_tims/bundle/config.json $E/ && ln -sf $TB/s2_adv/bundle/validation_candidates.npz $E/
cd $TB && CAP95_NICE=0 $Q/cap95.sh python3 -u $TB/tb_eval_strata.py $E $TB/s2_adv/work $TB/l_tims/kit_staged $TB/eval/strata_l_tims.json
