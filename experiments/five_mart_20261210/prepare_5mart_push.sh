#!/bin/bash
# 5mart v2 (V39cd-Safe-5mart / V39ce-RiskOn-5mart): build both notebooks, write the CPU kernel folders kaggle_safe_v2/ and
# kaggle_riskon_v2/, and run both source-policy checks (kernel registry + the notebook's embedded registry/validate list).
# NO Kaggle API calls: no dataset creation, no push, no claim, no submission (the main session does those).
# The E6 chain that used to live here is gone (E6 removed, PREREG_5MART amendment 1; E1U out, main session 10-12).
# Swap the V39ag model variant with V39AG_DATASET=develuse/SLUG V39AG_EVIDENCE='...' (the V39ag cells stay byte-identical).
# Claude, 10-12-2026.
set -euo pipefail
REPO=/Users/develuse/Kaggle/CASMI/worktrees/claude-verbeteringen-20261209
F=$REPO/experiments/five_mart_20261210
S=${S:-$(mktemp -d)}
RC=/Users/develuse/Kaggle/CASMI/CASMI2026_wt_claude/experiments/finalists_20261208/kaggle/finalist-2-riskon-rc9-10/notebook.ipynb
MAX=$REPO/experiments/finalists_20261208/kaggle/finalist-1-safe-max/finalist-1-safe-max.ipynb
CAT=69a57d511825ccca39edbe285f7899393894d0f4d8051f2d23d33e34ca35bfb6
V39AG=()   # default = v39ag_port.V39AG_DATASET / V39AG_EVIDENCE (the shipping nopope1 variant, develuse/casmi26-v39ag-nopope1-20261210)
if [ -n "${V39AG_DATASET:-}" ]; then V39AG+=(--v39ag-dataset "$V39AG_DATASET"); fi
if [ -n "${V39AG_EVIDENCE:-}" ]; then V39AG+=(--v39ag-evidence "$V39AG_EVIDENCE"); fi
for P in safe riskon; do
  python3 $F/build_5mart.py --profile $P --max $MAX --rc $RC --catalog-sha $CAT ${V39AG[@]+"${V39AG[@]}"} --out $S/nb_$P.ipynb --receipt $S/build_$P.json > $S/build_$P.log
  python3 $F/make_5mart_kernel.py --notebook $S/nb_$P.ipynb --profile $P ${V39AG[@]+"${V39AG[@]}"} --out $F/kaggle_${P}_v2
done
python3 - <<EOF
import ast, json, sys, types
sys.path.insert(0, '$REPO/experiments/final_notebook')
from source_policy import validate_sources
for P, slug in (('safe', 'v39cd-safe-5mart'), ('riskon', 'v39ce-riskon-5mart')):
    d = '$F/kaggle_' + P + '_v2'
    md = json.load(open(d + '/kernel-metadata.json')); reg = json.load(open(d + '/source_registry.json'))
    rep = validate_sources(md['dataset_sources'] + md['kernel_sources'] + ['competition:' + c for c in md['competition_sources']], reg)
    nb = json.load(open(d + '/' + slug + '.ipynb'))
    lines = next(''.join(c['source']) for c in nb['cells'] if ''.join(c['source']).startswith('source_registry = {')).splitlines()
    emb = ast.literal_eval(lines[0][len('source_registry = '):]); l6 = next(l for l in lines if 'sp.validate_sources(' in l)
    m = types.ModuleType('sp'); exec(compile(ast.literal_eval(lines[1][lines[1].index('.write_text(') + 12:lines[1].rindex(')')]), 'sp', 'exec'), m.__dict__)
    emb_rep = m.validate_sources(ast.literal_eval(l6[l6.index('['):l6.rindex(']') + 1]), emb)
    print(P, md['id'], 'kernel registry', rep['source_policy'], rep.get('track'), '| embedded', emb_rep['source_policy'], '| gpu', md.get('enable_gpu'))
EOF
echo "prepared (builds in $S; nothing uploaded or pushed)"
