#!/bin/bash
# Haal de nieuwste logs van de testset (H of U) op en werk de gegevens van 00_index.html bij. Herlaad daarna de pagina in de browser.
# node2 wordt alleen gelezen; de export staat op de RAM-disk (/dev/shm). Lage prioriteit en alleen geheugenknoop 1, want op node2 draait een GPU-training.
# De netwerkscores voor "Architectuur samenstellen" staan al op node2 in $R/blokken (kopie: claude-data/knight1/casusindex_blokken_20261212); hier worden ze alleen ingepakt.
# Opnieuw rekenen: blokken_node2.py score op node2, of op Colab-CPU met de scripts in tools/casusindex/colab_20261212/.
set -euo pipefail
cd "$(dirname "$0")"; R=/dev/shm/index15k_20261212; V="export NUMPY_MADVISE_HUGEPAGE=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 POLARS_MAX_THREADS=4; cd $R"; P="nice -n 15 numactl --membind=1,2 --physcpubind=30-47,78-95"
ssh -o BatchMode=yes node2 "mkdir -p $R/out"
rsync -a export_node2.py jev_voorlopig.sh embed_node2.py blokken_node2.py blokken_pak.py node2:$R/
ssh -o BatchMode=yes node2 "$V; read -r _ S _ < <(python3 export_node2.py --welke-run); [ -f out/embed_\$S.js ] || $P python3 embed_node2.py out \$S 2>&1 | tail -n 1"     # PCA and t-SNE: once per set, about 4 minutes
ssh -o BatchMode=yes node2 "$V; $P bash $R/jev_voorlopig.sh"
ssh -o BatchMode=yes node2 "$V; $P python3 export_node2.py --out $R/out $*"
ssh -o BatchMode=yes node2 "$V; for s in U R; do $P python3 blokken_node2.py pack --set \$s --out $R/out | tail -n 1; done"
rsync -a --checksum --delete --include='*/' --include='*.js' --exclude='*' node2:$R/out/ ../data/
du -sh ../data | cut -f1
node test_rekenkern.js || echo "LET OP: de samensteller geeft niet de gemeten rangen terug; gebruik die weergave niet"
python3 bewaar_versie.py || echo "geen backup gemaakt (zie de regel hierboven)"      # page + ipynb to ~/outputs/CASMI26/<version>_<date>/, once the run is complete
