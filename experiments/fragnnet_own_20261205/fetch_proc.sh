#!/bin/bash
# Second VM: fetch the slim stage-02 output, then run its stage-03 shards (Claude, 05-12). Usage: fetch_proc.sh "3 4"
P=/content/fgn/fragnnet/data/proc/casmi_full; mkdir -p $P
for t in $(seq 1 20); do /content/fv/bin/kaggle datasets download -d develuse/casmi26-fragnnet-proc-full -p $P --unzip -q > /content/fgn/fetch.log 2>&1 && [ -s $P/mol_df.pkl ] && break; sleep 60; done
[ -s $P/mol_df.pkl ] || { echo "SFAIL fetch"; tail -3 /content/fgn/fetch.log; exit 1; }
echo "PROC_FETCHED $(sha256sum $P/*.pkl | cut -c1-16 | tr '\n' ' ') $(date -u +%T)"
bash /content/fgn/run_shards.sh "$1"
