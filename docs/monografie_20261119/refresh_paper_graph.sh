#!/usr/bin/env bash
# One command to bring the paper ↔ theory ↔ code graph up to date (Claude, 02-12; issues #27/#15).
# Order matters: scores + lint -> code index -> KG export -> managed blocks -> LightRAG store.
# Report-only for the chapters (only the managed blocks of chapter 128 are rewritten). Nothing is published.
# Usage: docs/monografie_20261119/refresh_paper_graph.sh [--no-scores] [--no-gitnexus] [--gither]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"; cd "$ROOT"
SCORES=1; GN=1; GITHER=0
export GN_REPO="$(basename "$ROOT" | tr '[:upper:]_' '[:lower:]-' | sed 's/^casmi2026-wt-/casmi26-wt-/')"   # GitNexus alias of this checkout
for a in "$@"; do case "$a" in --no-scores) SCORES=0;; --no-gitnexus) GN=0;; --gither) GITHER=1;; *) echo "unknown option $a"; exit 2;; esac; done

echo "== 1 lint (scores: $SCORES)"
if [ "$SCORES" = 1 ]; then python3 "$HERE/paper_lint.py" --refresh-scores; else python3 "$HERE/paper_lint.py"; fi

echo "== 1b version facts -> voorwerk/06 + ch.47 ladder (from metadata/official_scores.json)"
python3 "$HERE/version_sync.py" --write
python3 "$HERE/paper_lint.py" > /dev/null   # re-lint: the regenerated ladder is checked against the readback too

if [ "$GN" = 1 ]; then
  echo "== 2 GitNexus index (worktree, AGENTS.md/CLAUDE.md untouched)"
  gitnexus analyze --skip-agents-md --name "$GN_REPO" . | tail -2
fi

if [ "$GITHER" = 1 ]; then
  OUT="reports/code_overlap_$(date -u +%Y%m%d)"; mkdir -p "$OUT"
  echo "== 2b Gither CodeGraph -> $OUT (the 22-11 snapshot of chapter 93 stays untouched)"
  # tree-sitter comes from a throwaway uv environment; the gither tool venv is not modified
  PYTHONPATH="$HOME/repo/gither/src" uv run -q --no-project --with tree-sitter --with tree-sitter-python --with cryptography --with requests \
    python -c "import sys; sys.argv=['gither','analyze-python','--root','$ROOT','--glob','experiments/**/*.py','--snapshot-file','$OUT/snapshot.json','--json']; from gither.cli import main; main()" > "$OUT/analyze.json"
fi

echo "== 3 KG export (LightRAG custom KG + signed ChemField staging)"
python3 "$HERE/kg_export.py" $([ "$GN" = 1 ] && echo --gitnexus)
echo "== 4 managed blocks of chapter 128"
python3 "$HERE/render_definitions.py"
echo "== 5 LightRAG store"
python3 "$HERE/lightrag_ingest.py" --rebuild 2>&1 | grep -v '^INFO'   # warnings stay visible (UNKNOWN source_id must be 0)
echo "== done: metadata/lint_report.json, metadata/kg/, hoofdstukken/128_*.md"
