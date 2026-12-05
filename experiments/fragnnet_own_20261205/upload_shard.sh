#!/bin/bash
# Persist one finished stage-03 shard as a private Kaggle dataset (Claude, 05-12): Colab /content is ephemeral, and Kaggle is the
# source of truth. Needs /root/.kaggle/access_token (0600; never printed). Usage: upload_shard.sh <i>
i=$1; R=/content/fgn/fragnnet; U=/content/fgn/up_s$i; K=/content/fv/bin/kaggle
rm -rf $U && mkdir -p $U && tar cf $U/dags_s$i.tar -C $R/data/frag full_s$i || { echo "UFAIL tar $i"; exit 1; }
sha=$(sha256sum $U/dags_s$i.tar | cut -c1-64)
printf '{"title": "casmi26-fragnnet-dags-s%s", "id": "develuse/casmi26-fragnnet-dags-s%s", "licenses": [{"name": "other"}]}\n' $i $i > $U/dataset-metadata.json
for t in 1 2 3; do $K datasets create -p $U -q > /content/fgn/up_s$i.log 2>&1 && break; sleep 60; done
grep -q -i -E "error|invalid|denied" /content/fgn/up_s$i.log && { echo "UFAIL kaggle $i"; tail -3 /content/fgn/up_s$i.log; exit 1; }
echo "UPLOADED s$i sha256=$sha bytes=$(stat -c %s $U/dags_s$i.tar) $(date -u +%T)"; rm -f $U/dags_s$i.tar
