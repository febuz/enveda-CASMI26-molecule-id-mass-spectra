#!/bin/bash
# Deploy the public CASMI26 method-graph viewer to https://www.knitweb.art/chemfield/casmi26/ (TransIP, password route).
# Usage: KNITWEB_PW='…' bash deploy_knitweb_art.sh   (password only via env var; never written to disk)
set -euo pipefail
SRC="$HOME/repo/knitweb-chemfield/web/casmi26"
: "${KNITWEB_PW:?set KNITWEB_PW in the environment}"
[ -f "$SRC/index.html" ] && [ -f "$SRC/graph.json" ]
/usr/bin/expect <<EXP
set timeout 180
spawn scp -o StrictHostKeyChecking=accept-new -r "$SRC" knitwebart@knitwh.ssh.transip.me:www/chemfield/
expect {
  -re "(?i)password:" { send -- "\$env(KNITWEB_PW)\r"; exp_continue }
  eof
}
EXP
curl -s -o /dev/null -w "viewer %{http_code}\n" https://www.knitweb.art/chemfield/casmi26/
curl -s -o /dev/null -w "graph.json %{http_code}\n" https://www.knitweb.art/chemfield/casmi26/graph.json
