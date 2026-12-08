#!/bin/bash
# Full proof pipeline (Claude, 01-12; issue #15): Colab A100 (fallback L4/T4) -> download scores -> node2 paired read -> report in repo.
set -u
HERE=~/Kaggle/CASMI/CASMI2026_wt_v32/experiments/v35_iceberg_glacier_20261201; OUT=/private/tmp/claude-501/-Users-develuse/29d9c449-c681-4877-a7c6-4ebdd3e9d6b6/scratchpad/v35full
mkdir -p $OUT; cd $HERE
~/Kaggle/CASMI/CASMI2026_wt_v32/tools/colab_run_any.sh "A100 L4 T4" v35full colab_v35_full.py --keep --timeout 0 --env KAGGLE_API_TOKEN="$(cat ~/.kaggle/access_token)" > $OUT/colab.log 2>&1
S=$(~/bin/colab sessions 2>&1 | grep -oE "v35full-[A-Z0-9]+" | head -1); echo "session $S"
for f in colab_full_report.json scores_ice.jsonl scores_gl.jsonl scores_ice.report.json scores_gl.report.json; do ~/bin/colab download -s "$S" /content/out/$f $OUT/$f > /dev/null 2>&1; done
~/bin/colab stop -s "$S" > /dev/null 2>&1
ls -la $OUT; [ -s $OUT/scores_ice.jsonl ] && [ -s $OUT/scores_gl.jsonl ] || { echo "scores missing"; tail -20 $OUT/colab.log; exit 1; }
scp -q $OUT/scores_ice.jsonl $OUT/scores_gl.jsonl node2:/mnt/pmem1/casmi26/runs/ideas/v35/ && scp -q $HERE/v35_eval.py node2:/mnt/pmem1/casmi26/runs/ideas/v35/
ssh node2 'cd /mnt/pmem1/casmi26/runs/ideas && python3 v35/v35_eval.py --dir v35 > v35/eval_full.log 2>&1'
scp -q node2:/mnt/pmem1/casmi26/runs/ideas/v35/v35_eval_report.json $OUT/v35_eval_report.json
python3 - "$OUT" <<'PY'
import json, sys
o = sys.argv[1]; c = json.load(open(o + '/colab_full_report.json')); r = json.load(open(o + '/v35_eval_report.json'))
print('GPU', c.get('gpu'), 'env build s', c.get('env_build_seconds'))
for m in ('ice', 'gl'):
    x = c[m]; print(m, 'rc', x['rc'], 's', x['seconds'], 'scored', x['n_scored'], '/', x['n_pairs'], 'skipped_elements', x['n_skipped_unsupported_elements'])
print('coverage', r['coverage_truth_groups'])
for arm, o_ in r['arms'].items():
    for st, x in o_.items(): print(arm, st, x['n'], x['d_class'], 'wcomp', x['d_wcomp'], [x['lo90'], x['hi90']], 'wins', x['rank1_wins'], 'losses', x['rank1_losses'])
PY
cp $OUT/colab_full_report.json ~/Kaggle/CASMI/CASMI2026_wt_v32/reports/v35_colab_full_report_20261201.json; cp $OUT/v35_eval_report.json ~/Kaggle/CASMI/CASMI2026_wt_v32/reports/v35_freshdev_eval_full_20261201.json
