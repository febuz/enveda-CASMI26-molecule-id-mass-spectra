#!/bin/bash
# FraGNNet runtime for Kaggle (Claude, 06-12): the node2 uv Python 3.10 + the fv site-packages + fragnnet/src as one
# tar.gz, for a Kaggle dataset (develuse/casmi26-fgn-env-20261206, private). On Kaggle: extract to /tmp/fgn and run
#   /tmp/fgn/uvpython/cpython-3.10-linux-x86_64-gnu/bin/python3.10 -s -c "import site; site.addsitedir('/tmp/fgn/site-packages'); ..."
# with PYTHONPATH=/tmp/fgn/fragnnet_src, in a subprocess separate from the driver (Kaggle's own torch 2.11 untouched).
# Excluded: __pycache__ only. receipt.json: sha256 of the tarball, versions, source paths.
set -euo pipefail
W=/media/knight2/claude-data/knight1/casmi26_fgn; O=${1:?outdir}; mkdir -p $O; ST=$O/stage; rm -rf $ST; mkdir -p $ST
ln -s $W/.uvpython $ST/uvpython; ln -s $W/fv/lib/python3.10/site-packages $ST/site-packages; ln -s $W/fragnnet/src $ST/fragnnet_src
t0=$(date +%s)
tar -C $ST -chf - --exclude=__pycache__ uvpython site-packages fragnnet_src | gzip -5 > $O/fgn_env.tar.gz
rm -rf $ST
S=$(sha256sum $O/fgn_env.tar.gz | cut -d' ' -f1)
cat > $O/receipt.json <<J
{"what": "FraGNNet runtime (uv CPython 3.10 + fv site-packages + fragnnet/src) for the A1 arm, Kaggle offline",
 "tar_sha256": "$S", "bytes": $(stat -c %s $O/fgn_env.tar.gz), "seconds": $(( $(date +%s)-t0 )),
 "fragnnet_commit": "$(cat $W/commit.txt)", "torch": "2.4.1+cu121", "dgl": "1.1.3", "rdkit": "2023.9.5",
 "built_utc": "$(date -u +%FT%TZ)"}
J
cp "$0" $O/
echo "DONE $(cat $O/receipt.json | tr -d '\n')"
