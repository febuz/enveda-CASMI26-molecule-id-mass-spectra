#!/bin/bash
R=/content/fgn/fragnnet; PY=/content/fv/bin/python; cd $R; export WANDB_MODE=disabled MPLBACKEND=Agg
rm -rf data/frag/casmi_fast data/split/casmi_fast
t0=$(date +%s)
$PY preproc_scripts/03_prepare_dag_feats.py --proc_dp data/proc/casmi --frag_dp data/frag/casmi_fast --dsets spectraverse --max_depth 3 --max_h_transfer 4 --max_time 30 --disable_tqdm True --skip_stats True > /content/fgn/p03fast.log 2>&1 || { echo "FFAIL 03"; grep -v "it/s" /content/fgn/p03fast.log | tail -12; exit 1; }
t1=$(date +%s); echo "03 skip_stats s=$((t1-t0)) dags=$(ls data/frag/casmi_fast/dags 2>/dev/null | wc -l)"
$PY preproc_scripts/04_prepare_split.py --split_type random --split_key inchikey_s --primary_dsets spectraverse --proc_dp data/proc/casmi --frag_dp data/frag/casmi_fast --split_dp data/split/casmi_fast --test_frac 0.1 --val_frac 0.1 --ce_types single ramped stepped none --dag_filtering False > /content/fgn/p04fast.log 2>&1 || { echo "FFAIL 04"; grep -E ">>" /content/fgn/p04fast.log | tail -6; grep -v "it/s" /content/fgn/p04fast.log | tail -8; exit 1; }
t2=$(date +%s); echo "04 no-dag-filter s=$((t2-t1))"; for s in train val test; do echo "$s $(wc -l < data/split/casmi_fast/${s}_ids.csv) vs stats-split $(wc -l < data/split/casmi/${s}_ids.csv)"; done
echo "FAST_DONE $(date -u +%T)"
