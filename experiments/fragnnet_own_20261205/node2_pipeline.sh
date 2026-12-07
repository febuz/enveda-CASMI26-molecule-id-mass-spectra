#!/bin/bash
# FraGNNet own full-scale run on node2 (Claude, 06-12; owner 05-12: "node2 is weer beschikbaar gebruik de GPUs"; issue #15/#61).
# Same stages and flags as full_prep.sh / run_shards.sh / fast_test.sh (Colab, 05-12), but on one machine: stage 03 runs once with
# FRAGNNET_JOBLIB_N_JOBS workers instead of shards. Fold safety: prep_mgf.py (FPNet exclusion manifest 0c1b5b28 + FRESHDEV + NP-DEV).
# Training only on GPU 0 (A6000). STOP_BEFORE_TRAIN=1 ends after stage 04 (owner 06-12: CAS9 DDP gets both GPUs first). Usage (on node2): bash node2_pipeline.sh [from_stage]
set -o pipefail
W=/media/knight2/claude-data/knight1/casmi26_fgn; R=$W/fragnnet; PY=$W/fv/bin/python; SYS=/media/knight2/EDS2/apps/python/bin/python3
export WANDB_MODE=disabled MPLBACKEND=Agg TMPDIR=$W/tmp FRAGNNET_JOBLIB_N_JOBS=${NJOBS:-40} OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 POLARS_MAX_THREADS=16
FROM=${1:-prep}; ts() { date -u +%FT%TZ; }; go=0
stage() { [ "$1" = "$FROM" ] && go=1; [ $go = 1 ]; }
cd $W; mkdir -p $W/tmp $R/data/raw/spectraverse $R/config/casmi
# 03_prepare_dag_feats.py imports wandb even with --wandb_mode disabled (its check compares with "off", not a valid choice); Colab has
# wandb preinstalled, node2's uv venv did not (s03 stopped 06-12 00:51 UTC, pipeline.log mtime). Installed there: uv pip install --python $PY wandb==0.23.1
$PY -c "import wandb" 2>/dev/null || { echo "FAIL setup: wandb missing in $PY (uv pip install --python $PY wandb==0.23.1)"; exit 1; }
ln -sf /home/knight2/casmi26/data/train.parquet $W/data/train.parquet
[ -f $W/data/v35_base.parquet ] || cp /mnt/pmem1/casmi26/review_bio_ice_interaction_20261201/v35_base.parquet $W/data/v35_base.parquet
echo "START $FROM $(ts) commit=$(cat $W/commit.txt) train=$(sha256sum $W/data/train.parquet | cut -c1-16) manifest=$(sha256sum $W/fpnet_excluded_identities.json | cut -c1-8)"
if stage prep; then t0=$(date +%s)
  $SYS $W/prep_mgf.py --train $W/data/train.parquet --manifest $W/fpnet_excluded_identities.json --freshdev $W/data/v35_base.parquet \
      --npdev $W/t9_np_dev_keys.json --out $R/data/raw/spectraverse/casmi_full.mgf --n-mol 200000 --cap 4 > $W/prep.log 2>&1 || { echo "FAIL prep"; tail -5 $W/prep.log; exit 1; }
  echo "PREP s=$(( $(date +%s)-t0 )) records=$(grep -c '^BEGIN IONS' $R/data/raw/spectraverse/casmi_full.mgf) $(tail -1 $W/prep.log | cut -c1-300)"; fi
cd $R
if stage s01; then t0=$(date +%s)
  $PY preproc_scripts/01_prepare_df.py --input_format=spectraverse --output_format=csv --output_name=spectraverse --output_dp data/df_full \
      --mgf_file=spectraverse/casmi_full.mgf > $W/s01.log 2>&1 || { echo "FAIL 01"; grep -v "it/s" $W/s01.log | tail -8; exit 1; }
  echo "S01 s=$(( $(date +%s)-t0 ))"; fi
if stage s02; then t0=$(date +%s)
  $PY preproc_scripts/02_prepare_proc.py --df_dp data/df_full --proc_dp data/proc/casmi_full --dsets spectraverse > $W/s02.log 2>&1 || { echo "FAIL 02"; grep -v "it/s" $W/s02.log | tail -8; exit 1; }
  echo "S02 s=$(( $(date +%s)-t0 ))"; fi
if stage s03; then t0=$(date +%s)
  $PY preproc_scripts/03_prepare_dag_feats.py --proc_dp data/proc/casmi_full --frag_dp data/frag/full --dsets spectraverse \
      --max_depth 3 --max_h_transfer 4 --max_time 30 --disable_tqdm True --skip_stats True > $W/s03.log 2>&1 || { echo "FAIL 03"; grep -v "it/s" $W/s03.log | tail -8; exit 1; }
  echo "S03 s=$(( $(date +%s)-t0 )) dags=$(ls data/frag/full/dags | wc -l) $(grep -E '^>> [0-9]+ spectra' $W/s03.log)"; fi
if stage s04; then t0=$(date +%s)
  $PY preproc_scripts/04_prepare_split.py --split_type random --split_key inchikey_s --primary_dsets spectraverse --proc_dp data/proc/casmi_full \
      --frag_dp data/frag/full --split_dp data/split/casmi_full --test_frac 0.1 --val_frac 0.1 --ce_types single ramped stepped none \
      --dag_filtering False > $W/s04.log 2>&1 || { echo "FAIL 04"; grep -E ">>" $W/s04.log | tail -6; grep -v "it/s" $W/s04.log | tail -6; exit 1; }
  echo "S04 s=$(( $(date +%s)-t0 )) $(grep -E '>>' $W/s04.log | tail -4 | tr '\n' ' ')"; fi
if [ "${STOP_BEFORE_TRAIN:-0}" = 1 ]; then echo "STOP_BEFORE_TRAIN: GPUs reserved for CAS9 DDP (owner 06-12); resume with: bash node2_pipeline.sh train"; echo "PIPELINE_DONE $(ts)"; exit 0; fi
if stage train; then
  $PY $W/make_config.py config/spectraverse/fragnnet/cv0.yml config/casmi/full.yml --epochs ${EPOCHS:-10} --tag full --workers 16 \
      --proc data/proc/casmi_full --split data/split/casmi_full --frag data/frag/full/dags || { echo "FAIL config"; exit 1; }
  t0=$(date +%s); echo "TRAIN start $(ts) gpu=${FGN_GPU:-0}"
  CUDA_VISIBLE_DEVICES=${FGN_GPU:-0} OMP_NUM_THREADS=4 $PY $W/run_fit.py config/casmi/full.yml casmi_full > $W/train.log 2>&1; rc=$?
  echo "TRAIN rc=$rc s=$(( $(date +%s)-t0 ))"; grep -i -E "val_cos|cos_sim|Error|Traceback" $W/train.log | grep -v "it/s" | tail -12; fi
echo "PIPELINE_DONE $(ts)"
