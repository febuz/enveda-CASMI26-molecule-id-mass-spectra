#!/bin/bash
# Claude 2-12: after the dose chain reports, fill the night: L100 (extra data, 20 ep, GPU0) || L0 (matched control, 20 ep, GPU1) -> pool tests -> dose_report L0-vs-L100 view
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs; LOG=$L/cas9_dose_chain.log
until grep -q "report rc=" $LOG; do sleep 60; done
echo "[long-chain] start $(date -u +%FT%TZ)" >> $LOG
pool() { CUDA_VISIBLE_DEVICES=$3 CAS9_SIZE=30M CAS9_TAG=_pooltest_$2 P57T_INIT=$RUNS/pad57_a6000/out CAS9_EVAL_CKPT=$1 CAS9_POOL_OUT=cas9_pool_abl_$2.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_$2.log 2>&1; }
( bash $S/run_cas9_dose_long.sh 100 0 && pool $RUNS/cas9_30M_abl_L100/out/cas9.pt L100 0 ) &
( bash $S/run_cas9_dose_long.sh 0 1 && pool $RUNS/cas9_30M_abl_L0/out/cas9.pt L0 1 ) &
wait
python3 - >> $LOG 2>&1 <<'PY'
import json; from pathlib import Path
P = Path('/mnt/pmem1/casmi26/runs/L350F'); S = ('FRESHDEV', 'NP-DEV', 'BLIND')
r = {a: {s: json.loads((P / f'cas9_pool_abl_{a}.json').read_text())['results'][s]['mrr25']['CAS9'] for s in S} for a in ('L0', 'L100')}
d = {s: round(r['L100'][s] - r['L0'][s], 5) for s in S}; m = sum(d.values()) / 3
print('[long-chain] L100 vs L0 (matched 20 ep):', d, 'mean', round(m, 5), 'verdict', 'WIN' if m >= 0.005 and min(d.values()) >= -0.01 else 'no')
PY
echo "[long-chain] finished $(date -u +%FT%TZ)" >> $LOG
