#!/bin/bash
R=/content/fgn/fragnnet; PY=/content/fv/bin/python; cd $R; export WANDB_MODE=disabled
sed -i -E 's/^(COLLISION_ENERGY_[0-9]=[0-9.e+-]+) eV$/\1/' data/raw/spectraverse/casmi_train.mgf; echo "ce bare: $(grep -c -E '^COLLISION_ENERGY_1=[0-9.e+-]+$' data/raw/spectraverse/casmi_train.mgf)"
rm -rf data/df data/proc/casmi data/split/casmi
t0=$(date +%s)
$PY preproc_scripts/01_prepare_df.py --input_format=spectraverse --output_format=csv --output_name=spectraverse --mgf_file=spectraverse/casmi_train.mgf > /content/fgn/p01.log 2>&1 || { echo "PFAIL 01"; tail -5 /content/fgn/p01.log; exit 1; }
$PY preproc_scripts/02_prepare_proc.py --proc_dp data/proc/casmi --dsets spectraverse > /content/fgn/p02.log 2>&1 || { echo "PFAIL 02"; grep -v "it/s" /content/fgn/p02.log | tail -12; exit 1; }
t2=$(date +%s); echo "01+02 s=$((t2-t0))"; $PY -c "import pandas as pd; s=pd.read_pickle('data/proc/casmi/spec_df.pkl'); print('ace nonnull', s['ace'].notna().sum(), 'of', len(s))"
$PY preproc_scripts/03_prepare_dag_feats.py --proc_dp data/proc/casmi --frag_dp data/frag/casmi_d3_h4 --dsets spectraverse --max_depth 3 --max_h_transfer 4 --disable_tqdm True --use_cached_dag True > /content/fgn/p03b.log 2>&1 || { echo "PFAIL 03"; grep -v "it/s" /content/fgn/p03b.log | tail -15; exit 1; }
t3=$(date +%s); echo "03 cached s=$((t3-t2))"
$PY preproc_scripts/04_prepare_split.py --split_type random --split_key inchikey_s --primary_dsets spectraverse --proc_dp data/proc/casmi --frag_dp data/frag/casmi_d3_h4 --split_dp data/split/casmi --test_frac 0.1 --val_frac 0.1 --ce_types single ramped stepped none > /content/fgn/p04.log 2>&1 || { echo "PFAIL 04"; grep -E ">>" /content/fgn/p04.log | tail -12; grep -v "it/s" /content/fgn/p04.log | tail -5; exit 1; }
t4=$(date +%s); echo "04 s=$((t4-t3))"; grep -v "it/s" /content/fgn/p04.log | grep -v ">>" | tail -8; ls data/split/casmi
echo "PILOT5_DONE $(date -u +%T)"
