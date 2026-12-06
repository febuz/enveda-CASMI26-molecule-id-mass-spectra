# FraGNNet own training (PR #76 pipeline; prep PIPELINE_DONE 09:44 UTC) on whichever GPU claims it
W=/media/knight2/claude-data/knight1/casmi26_fgn
grep -q "^PIPELINE_DONE" $W/pipeline_s03.log || { echo "prep not done"; exit 3; }
[ -f $W/train.log ] && mv $W/train.log $W/train_prev_$(date -u +%H%M).log   # keep the 09:44 killed run log
cd $W && FGN_GPU=$GPU EPOCHS=${EPOCHS:-10} bash node2_pipeline_v2.sh train
