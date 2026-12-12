#!/bin/bash
# claude 0440f7, 11-12-2026: for each built kernel: bus claim (slug + nb sha8 + label) -> kaggle push (T4) -> copy the exact build
# into the main checkout for node2_submit.sh. Usage: claim_push.sh <slug> [<slug> ...]
set -euo pipefail
V=/media/knight2/claude-data/knight1/zoo_20261211/v39cp
MAIN=~/Kaggle/CASMI/CASMI2026/experiments/zoo_20261211/kaggle
mkdir -p "$MAIN"
for slug in "$@"; do
  man=$(ssh node2 "cat $V/kernels/$slug/build_manifest.json")
  label=$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["label"])' <<<"$man")
  sha=$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["generated_notebook_sha256"])' <<<"$man")
  variant=$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["variant"])' <<<"$man")
  # exact copy of the build (notebook, kernel-metadata, build_manifest, source_registry) for the guard
  rm -rf "$MAIN/$slug"; scp -q -r "node2:$V/kernels/$slug" "$MAIN/"
  got=$(shasum -a 256 "$MAIN/$slug/$slug.ipynb" | cut -d' ' -f1)
  [ "$got" = "$sha" ] || { echo "SHA MISMATCH $slug: $got vs $sha"; exit 2; }
  python3 -c "import json,sys; m=json.load(open(sys.argv[1])); assert 'id_no' not in m and m['id']=='develuse/'+sys.argv[2] and not m['enable_internet'] and m['is_private'], m" "$MAIN/$slug/kernel-metadata.json" "$slug"
  msg="#61 CLAIM INZENDING $label (claude 0440f7, $(date -u +%H:%MZ)): kernel develuse/$slug versie 1, notebook sha256 ${sha:0:16} (sha8 ${sha:0:8}), variant $variant, label $label, Kaggle CPU-kernel (GPU-tegoed op; Stages 1-11 = V39co-pad in het V39co-image, Stage 10c zoo Z3/A2 predict op CPU). Bouwer en indiener: claude 0440f7. Kernelmap experiments/zoo_20261211/kaggle/$slug/ (build_manifest + bevroren source_registry). Indienen pas na COMPLETE, guard-dry-run en GO van de eigenaar, Z3 = NOPASS (A2 +0,020 op klasse 2/3); eigenaar 12-12 ~00:10Z: '+0.2 is goed genoeg' (PREREG fd2f80cd + amendementen)."
  (cd ~/agentbus && ./agentbus post -p casmi26 -f claude -t claim -k "inzending-$slug" -m "$msg" | tail -1)
  acc=$(python3 -c "import json,sys; print('--accelerator NvidiaTeslaT4' if json.load(open(sys.argv[1]))['enable_gpu'] else '')" "$MAIN/$slug/kernel-metadata.json")
  ssh node2 "kaggle kernels push -p $V/kernels/$slug $acc 2>&1 | tail -3"
  echo "$(date -u +%H:%M:%SZ) pushed $slug sha8 ${sha:0:8}"
done
