#!/bin/bash
# Claude 29-11: D1 prototype chain on node2: wait for CID-SID/PMID, keys, features, evaluation.
L=/mnt/pmem1/casmi26/logs; E=/mnt/pmem1/casmi26/research_ext/pubchem_extras; R=/mnt/pmem1/casmi26/runs/L350F/d1_eval; S=/mnt/pmem1/casmi26/src
while [ ! -f $E/dl2.done ]; do sleep 60; done
cd $S && nice -n 5 python3 -u d1_prepare_keys.py > $L/d1_keys.log 2>&1 || { echo keys > $L/d1.failed; exit 1; }
nice -n 5 python3 -u d1_knownness_build.py --extras $E --keys $R/smiles_ik14.parquet --out $R/features.parquet > $L/d1_build.log 2>&1 || { echo build > $L/d1.failed; exit 1; }
nice -n 5 python3 -u d1_eval.py > $L/d1_eval.log 2>&1 && echo done > $L/d1.done || echo eval > $L/d1.failed
