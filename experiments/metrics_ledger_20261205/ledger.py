#!/usr/bin/env python3
"""Metrics ledger (Claude, 05-12; owner: "blijf ook de winst in reductie rmse en verbetering MRR@25 meten met behoud van robuustheid").
One JSON record per measurement; rendered to LEDGER.md. Robustness fields are mandatory where they apply:
  screens  -> MRR@25 delta with paired-bootstrap 90% CI and n; verdict only GO when lo90 > 0 (pre-registered gates)
  training -> train and validation metric (loss / RMSE / cosine) and the gap in % ((val - train) / train for losses);
              a growing gap = overfitting, gap <= 0 on a loss = leakage suspicion (owner 24-11)
  LB       -> public score vs the pre-registered window and vs the frozen base V33a 0.385
Usage: python3 ledger.py add '<json>'   |   python3 ledger.py render
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; DB = HERE/'ledger.json'


def load():
    return json.loads(DB.read_text()) if DB.exists() else []


def render(rows):
    out = ['# Metrics ledger: MRR@25 gain and RMSE reduction, with robustness (CASMI26)', '',
           'Base: V33a public **0.385**. Robust = paired-bootstrap 90% CI excludes 0 (screens), train/val gap reported (training), within pre-registered window (LB).', '',
           '## Screens (offline MRR@25, paired bootstrap 90%)', '', '| date | id | panel (n) | metric | base → arm | Δ [lo90, hi90] | verdict |', '|---|---|---|---|---|---|---|']
    for r in rows:
        if r['kind'] == 'screen':
            ci = f"{r['delta']:+.4f} [{r['lo90']:+.4f}, {r['hi90']:+.4f}]" if r.get('lo90') is not None else f"{r['delta']:+.4f}"
            out.append(f"| {r['date']} | {r['id']} | {r['panel']} ({r.get('n', '')}) | {r['metric']} | {r.get('base', '')} → {r.get('value', '')} | {ci} | {r['verdict']} |")
    out += ['', '## Leaderboard (public)', '', '| date | id | ref | window | score | Δ vs V33a | verdict |', '|---|---|---|---|---|---|---|']
    for r in rows:
        if r['kind'] == 'lb':
            sc = r.get('score'); d = f"{sc-0.385:+.3f}" if isinstance(sc, (int, float)) else ''
            out.append(f"| {r['date']} | {r['id']} | {r.get('ref', '')} | {r.get('window', '')} | {sc if sc is not None else 'PENDING'} | {d} | {r.get('verdict', '')} |")
    out += ['', '## Training (train vs validation, gap %)', '', '| date | model | step | metric | train | validation | gap % | note |', '|---|---|---|---|---|---|---|---|']
    for r in rows:
        if r['kind'] == 'training':
            tr, va = r.get('train'), r.get('val')
            gap = f"{(va-tr)/abs(tr)*100:+.1f}" if isinstance(tr, (int, float)) and isinstance(va, (int, float)) and tr else ''
            out.append(f"| {r['date']} | {r['id']} | {r.get('step', '')} | {r['metric']} | {tr if tr is not None else ''} | {va if va is not None else ''} | {gap} | {r.get('note', '')} |")
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    rows = load()
    if sys.argv[1] == 'add':
        rows.append(json.loads(sys.argv[2])); DB.write_text(json.dumps(rows, indent=1) + '\n')
    (HERE/'LEDGER.md').write_text(render(rows)); print(f'{len(rows)} records')
