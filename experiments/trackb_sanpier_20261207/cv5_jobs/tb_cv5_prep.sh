# CV5 folds + fold work dirs (PREREG_TRACKB addendum 11:35, 08-12). CPU only, nice 19 on cores 88-95.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
cd $TB && nice -n 19 taskset -c 88-95 python3 -u $TB/cv5_prep.py $TB/s2_adv/work $TB/cv5 4 $TB/l2_ddp_adv/config.json $TB/s2_adv/kit_staged
