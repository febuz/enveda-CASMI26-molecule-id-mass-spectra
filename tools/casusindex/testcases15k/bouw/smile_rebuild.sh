#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
cache=$(mktemp -d)
trap 'python3 -c "import shutil,sys;shutil.rmtree(sys.argv[1])" "$cache"' EXIT
git -C "$HOME/repo/knitweb" archive 68ac8ff0ce48c3ec1adfd9031fdb2bb7a813feff src/knitweb | tar -xf - -C "$cache"
git -C "$HOME/repo/knitweb-chemfield" archive 98a1f51681bc6ec2f53702c0cbe153afbcc895a0 smile | tar -xf - -C "$cache"
PYTHONPATH="$cache/src:$cache/smile" python3 bouw/smile_snapshot.py "${1:-$HOME/outputs/CASMI26/casmi_pit_20261213/stage/chemfield}"
python3 bouw/test_smile_ui.py
