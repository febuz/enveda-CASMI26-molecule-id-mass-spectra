#!/bin/bash
W=/content/fgn; R=$W/fragnnet; PY=/content/fv/bin/python; export WANDB_MODE=disabled MPLBACKEND=Agg
ts() { date -u +%T; }
mkdir -p $R/data/raw/spectraverse
t0=$(date +%s); echo "F1 prep start $(ts)"
python3 $W/prep_mgf.py --train $W/data/train.parquet --manifest $W/fpnet_excluded_identities.json --freshdev $W/data/v35_base.parquet --npdev $W/t9_np_dev_keys.json --out $R/data/raw/spectraverse/casmi_full.mgf --n-mol 200000 --cap 4 2>&1 | grep -E "stage|Error|Trace" || { echo "FFAIL prep"; exit 1; }
t1=$(date +%s); echo "F1 prep s=$((t1-t0)) records=$(grep -c '^BEGIN IONS' $R/data/raw/spectraverse/casmi_full.mgf) ms2=$(grep -c '^MS_LEVEL=MS2$' $R/data/raw/spectraverse/casmi_full.mgf) ce_bare=$(grep -c -E '^COLLISION_ENERGY_1=[0-9.e+-]+$' $R/data/raw/spectraverse/casmi_full.mgf)"
cd $R
$PY preproc_scripts/01_prepare_df.py --input_format=spectraverse --output_format=csv --output_name=spectraverse --output_dp data/df_full --mgf_file=spectraverse/casmi_full.mgf > $W/f01.log 2>&1 || { echo "FFAIL 01"; grep -v "it/s" $W/f01.log | tail -6; exit 1; }
t2=$(date +%s); echo "F2 01 s=$((t2-t1))"
$PY preproc_scripts/02_prepare_proc.py --df_dp data/df_full --proc_dp data/proc/casmi_full --dsets spectraverse > $W/f02.log 2>&1 || { echo "FFAIL 02"; grep -v "it/s" $W/f02.log | tail -12; exit 1; }
t3=$(date +%s); echo "F3 02 s=$((t3-t2))"; $PY -c "import pandas as pd; s=pd.read_pickle('data/proc/casmi_full/spec_df.pkl'); m=pd.read_pickle('data/proc/casmi_full/mol_df.pkl'); print('spec', len(s), 'mol', len(m), 'ace', int(s['ace'].notna().sum()))"
echo "FULL_PREP_DONE $(ts)"
