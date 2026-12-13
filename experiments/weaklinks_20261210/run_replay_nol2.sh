#!/bin/bash
cd /media/knight2/claude-data/knight1/finalist_replay_20261209
O=/home/knight2/weaklinks_20261210
POLARS_MAX_THREADS=8 OMP_NUM_THREADS=4 nice -n 19 /usr/bin/python3 $O/replay_nol2.py --notebook $O/nb/v39ch-safe-nol2.ipynb --expect-sha 6cf734a89cd9b1b382c922d074c19c72b3c6690da3be6591e8900f287c3eb3b6 --inputs inputs --l2 l2_all/l2tims_score.parquet --out $O/replay_nol2_safe > $O/replay_nol2_safe.log 2>&1 &
POLARS_MAX_THREADS=8 OMP_NUM_THREADS=4 nice -n 19 /usr/bin/python3 $O/replay_nol2.py --notebook $O/nb/v39ci-riskon-nol2.ipynb --expect-sha 3e49b45c67bebf9bcbb78eeced7b4389fdd69a4741d9730df13ad4745670134d --inputs inputs --l2 l2_all/l2tims_score.parquet --out $O/replay_nol2_riskon > $O/replay_nol2_riskon.log 2>&1 &
wait
date -u +%FT%TZ > $O/replay_nol2.done
