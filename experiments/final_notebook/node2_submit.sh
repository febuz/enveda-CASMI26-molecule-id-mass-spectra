#!/bin/bash
# Claude 28-11: run submit_own on node2 (RDKit lives there; laptop has none by owner rule). Syncs the guards, the candidate kernel dir,
# all official-submission receipts and the AgentBus Kafka segment logs, then runs submit_own with the given arguments.
# Usage: node2_submit.sh <candidate_kernel_dir relative to repo> -- <submit_own args...>
set -euo pipefail
REPO=~/Kaggle/CASMI/CASMI2026; H=knight2@192.168.1.197; K="-i $HOME/.ssh/id_ed25519"; R=/mnt/pmem1/casmi26/submit_repo
CAND=$1; shift; [ "$1" = "--" ] && shift
rsync -a --delete --exclude __pycache__ -e "ssh $K" $REPO/experiments/final_notebook/ $H:$R/experiments/final_notebook/
ssh $K $H "mkdir -p $R/$CAND $R/reports/official_submission ~/agentbus/kafka/data/agents.casmi26-0"
rsync -a -e "ssh $K" $REPO/$CAND/ $H:$R/$CAND/
rsync -a -e "ssh $K" $REPO/reports/official_submission/ $H:$R/reports/official_submission/
rsync -a -e "ssh $K" ~/agentbus/kafka/data/agents.casmi26-0/ $H:agentbus/kafka/data/agents.casmi26-0/
ssh $K $H "cd $R && python3 experiments/final_notebook/submit_own.py $(printf '%q ' "$@")"
rsync -a -e "ssh $K" $H:$R/reports/official_submission/ $REPO/reports/official_submission/   # bring receipts back
