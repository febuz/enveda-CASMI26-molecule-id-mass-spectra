#!/bin/bash
# push_v5x.sh safe|riskon|dataset [go]: private dataset once, then the kernel; every step is read back. Without "go" only the checks run. No competition submission here.
set -euo pipefail
cd "$(dirname "$0")"; T=$1; GO=${2:-}; K=/home/knight2/.local/bin/kaggle; export KAGGLE_API_TOKEN=$(cat ~/.kaggle/access_token); DS=develuse/casmi26-dj-slag-v5-ext
python3 - "$T" <<'P'
import hashlib,json,sys
from pathlib import Path
t=sys.argv[1]; s=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest(); u=Path('upload_v5x'); d=json.loads((u/'dataset-metadata.json').read_text()); assert d['isPrivate'] is True and d['id']=='develuse/casmi26-dj-slag-v5-ext'
r=json.loads((u/'dj_slag_receipt.json').read_text()); assert set(r)|{'dj_slag_receipt.json','dataset-metadata.json'}=={f.name for f in u.iterdir()}
for f,h in r.items(): assert s(u/f)==h,f
for m in ([t] if t!='dataset' else ['safe','riskon']):
    o=Path(f'out_{m}'); b=json.loads((o/'build_manifest.json').read_text()); k=json.loads((o/'kernel-metadata.json').read_text())
    assert s(o/'notebook.ipynb')==b['notebook_sha256'] and s(o/'source_registry.json')==b['registry_sha256'] and s(u/'dj_slag_receipt.json')==b['package_receipt_sha256'] and s(u/'cas9.pt')==b['encoder']['sha256'] and b['encoder']['ep']==23
    assert b['package_receipt_sha256'] in (o/'notebook.ipynb').read_text() and k['is_private'] is True and not k['enable_internet'] and not k['enable_gpu'] and k['id']==b['kernel']==f'develuse/dj-slag-v5-ext-{m}' and b['dataset'] in k['dataset_sources']; print('CHECKS OK',b['kernel'],b['notebook_sha256'],'receipt',b['package_receipt_sha256'])
P
[ "$GO" = go ] || { echo "checks only, nothing sent"; exit 0; }
[ "$(date -u +%Y%m%d%H%M)" -lt 202612142030 ] || { echo "after 20:30Z: no push"; exit 1; }
if [ "$T" = dataset ]; then
  date -u +%T; if $K datasets status $DS 2>/dev/null | grep -q '^ready'; then $K datasets version -p upload_v5x -m "v5-ext" | tail -2; else $K datasets create -p upload_v5x | tail -2; fi
  W=$(sha256sum upload_v5x/dj_slag_receipt.json | cut -c1-64); ok=0
  for i in $(seq 60); do
    R=$(mktemp -d); $K datasets download $DS -f dj_slag_receipt.json -p $R -q >/dev/null 2>&1 || true; G=$(sha256sum $R/dj_slag_receipt.json 2>/dev/null | cut -c1-64 || true); rm -rf "$R"
    if [ "$G" = "$W" ] && $K datasets status $DS | grep -q '^ready'; then ok=1; break; fi; sleep 10
  done
  [ $ok = 1 ] || { echo "ERROR dataset not live"; exit 1; }
  C=$(curl -s -o /dev/null -w '%{http_code}' https://www.kaggle.com/api/v1/datasets/view/$DS); date -u +%T; echo "dataset live, anonymous $C"; [ "$C" != 200 ] || { echo "ERROR dataset is public"; exit 1; }; touch dataset_live; exit 0
fi
[ -f dataset_live ] || { echo "dataset first"; exit 1; }
date -u +%T; $K kernels push -p out_$T | tee push_$T.txt; grep -q "successfully pushed" push_$T.txt; ! grep -i -E "not valid|invalid|could not" push_$T.txt
sleep 8; R=$(mktemp -d); $K kernels pull develuse/dj-slag-v5-ext-$T -p $R -m >/dev/null
python3 - "$T" "$R" <<'P'
import json,sys
from pathlib import Path
t,r=sys.argv[1:]; g=lambda p:[(c['cell_type'],''.join(c['source'])) for c in json.loads(Path(p).read_text())['cells']]; w=json.loads(Path(f'out_{t}/kernel-metadata.json').read_text())
assert g(next(Path(r).glob('*.ipynb')))==g(f'out_{t}/notebook.ipynb'),'kernel on Kaggle differs'; m=json.loads((Path(r)/'kernel-metadata.json').read_text()); assert m['is_private'] is True and not m['enable_internet'],'public or internet'
assert set(m['dataset_sources'])==set(w['dataset_sources']) and set(m['kernel_sources'])==set(w['kernel_sources']); print('read back: same cells, private, no internet, same inputs')
P
rm -rf "$R"; date -u +%T; $K kernels status develuse/dj-slag-v5-ext-$T | tail -1
