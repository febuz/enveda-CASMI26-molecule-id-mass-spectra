#!/bin/bash
cd /content/fgn
PY=/content/fv/bin/python; UV="uv pip install -q --python $PY"
$UV "numpy>=1.24,<2" "cython==3.0.12" setuptools wheel
$UV torch==2.4.1 --index-url https://download.pytorch.org/whl/cu121
$UV torch_scatter==2.1.2 -f https://data.pyg.org/whl/torch-2.4.0+cu121.html && echo SCATTER_OK
($UV "dgl==1.0.4" -f https://data.dgl.ai/wheels/cu121/repo.html && echo DGL_DGLAI) || ($UV --no-deps "dgl==1.1.3" && echo DGL_PYPI_113) || echo DGL_MISSING
$UV "pandas==2.2.3" "rdkit==2023.9.5" "scipy==1.15.2" scikit-learn "joblib>=1.3.2" "lightning==2.4.0" "torch_geometric==2.6.1" tqdm matplotlib pyteomics omegaconf h5py pandarallel pyopenms polars pyarrow "kaggle==2.2.5" six psutil requests
cd fragnnet && $UV --no-build-isolation --no-deps -e . 2>&1 | tail -3
$PY -c "import fragnnet, torch, torch_geometric, torch_scatter; import fragnnet.utils.frag_utils as fu; print('IMPORT_OK', torch.__version__, torch.cuda.is_available(), torch_geometric.__version__)"
cd /content/fgn && $PY probe_dag.py > probe_dag.log 2>&1
echo PROBE2_DONE
