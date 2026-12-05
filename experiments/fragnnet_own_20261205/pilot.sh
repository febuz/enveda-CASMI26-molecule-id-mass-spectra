#!/bin/bash
set -o pipefail
W=/content/fgn; R=$W/fragnnet; PY=/content/fv/bin/python; cd $W
ts() { date -u +%T; }
echo "STEP0 $(ts)"; pip install -q "rdkit==2026.3.3" polars pyarrow "kaggle==2.2.5" six 2>&1 | tail -1
python3 - <<'PYEOF'
import os, zipfile
from pathlib import Path
os.environ['KAGGLE_API_TOKEN'] = Path('/root/.kaggle/access_token').read_text().strip()
from kaggle.api.kaggle_api_extended import KaggleApi
a = KaggleApi(); a.authenticate(); D = Path('/content/fgn/data')
if not (D/'v35_base.parquet').exists():
    a.dataset_download_file('develuse/casmi26-bio-ice-interaction-inputs-20261201', 'v35_base.parquet', path=str(D), quiet=True)
    for z in D.glob('*.zip'): zipfile.ZipFile(z).extractall(D); z.unlink()
print('v35_base', (D/'v35_base.parquet').exists())
PYEOF
mkdir -p $R/data/raw/spectraverse
echo "STEP1 prep $(ts)"; python3 $W/prep_mgf.py --train $W/data/train.parquet --manifest $W/fpnet_excluded_identities.json --freshdev $W/data/v35_base.parquet --npdev $W/t9_np_dev_keys.json --out $R/data/raw/spectraverse/casmi_train.mgf --n-mol ${NMOL:-2000} --cap 4 || exit 1
cd $R
echo "STEP2 01 $(ts)"; $PY preproc_scripts/01_prepare_df.py --input_format=spectraverse --output_format=csv --output_name=casmi --mgf_file=spectraverse/casmi_train.mgf 2>&1 | tail -3 || exit 1
echo "STEP3 02 $(ts)"; $PY preproc_scripts/02_prepare_proc.py --proc_dp data/proc/casmi --dsets spectraverse 2>&1 | tail -5 || exit 1
echo "STEP4 03 $(ts)"; /usr/bin/time -v $PY preproc_scripts/03_prepare_dag_feats.py --proc_dp data/proc/casmi --frag_dp data/frag/casmi_d3_h4 --dsets spectraverse --max_depth 3 --max_h_transfer 4 --disable_tqdm True 2>&1 | grep -v -i "^\s*$" | tail -14 || exit 1
echo "STEP5 04 $(ts)"; $PY preproc_scripts/04_prepare_split.py --split_type random --split_key inchikey_s --primary_dsets spectraverse --proc_dp data/proc/casmi --frag_dp data/frag/casmi_d3_h4 --split_dp data/split/casmi --test_frac 0.1 --val_frac 0.1 --ce_types single ramped stepped none 2>&1 | tail -8 || exit 1
echo "PILOT_DONE $(ts)"
