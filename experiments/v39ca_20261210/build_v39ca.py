#!/usr/bin/env python3
"""V39ca-RiskOn-L2PC-E5Lead (Claude lane 1, 10-12-2026; owner: take over Codex's RiskOn-L2PC, improve it, version system from V39ca).

Base: develuse/finalist-2-riskon-l2pc v1 (sha256 8a1c098e..., built by Claude lane 2, handoff to Codex #2335, never submitted).
Its leader was L2 (leader_col ev_dual_neural, gate 999), the configuration that scored 0.179 as Safe-L2Lead. Exact-once edits:
  cell 1   CFG candidate -> V39ca-RiskOn-L2PC-E5Lead; rank1_swap_margin_gate 999.0 -> 1.25 (RiskOn-RC9-10 default)
  cell 25  finalize leader_col "ev_dual_neural" -> "e5_unbiased" (E5 leads, as in RC9-10 0.377 and Safe v3 0.382)
Everything else (L2_tims PubChem prefilter, K2 600, RiskOn knobs, mass anchor) is unchanged, so V39ca - RC9-10 measures the
L2 prefilter + mass anchor pool levers with the scored E5 leader. Usage: build_v39ca.py --notebook V1.ipynb --out OUT.ipynb
"""
import argparse, hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'finalist_ma_c104_20261209'))
from remove_limits import once

ap = argparse.ArgumentParser(); ap.add_argument('--notebook', type=Path, required=True); ap.add_argument('--out', type=Path, required=True); a = ap.parse_args()
raw = a.notebook.read_bytes(); src = hashlib.sha256(raw).hexdigest(); assert src.startswith('8a1c098ea7fc8268'), src
nb = json.loads(raw.decode()); base = json.loads(raw.decode())
s1 = ''.join(nb['cells'][1]['source'])
s1 = once(s1, "CFG = {'candidate': 'Finalist-2-RiskOn-L2PC'", "CFG = {'candidate': 'V39ca-RiskOn-L2PC-E5Lead'", 'label')
s1 = once(s1, "'rank1_swap_margin_gate': 999.0,", "'rank1_swap_margin_gate': 1.25,", 'gate'); compile(s1, 'cfg', 'exec')
s25 = once(''.join(nb['cells'][25]['source']), 'leader_col="ev_dual_neural",', 'leader_col="e5_unbiased",', 'leader'); compile(s25, 'finalize', 'exec')
nb['cells'][1]['source'] = s1.splitlines(keepends=True); nb['cells'][25]['source'] = s25.splitlines(keepends=True)
changed = [i for i, (x, y) in enumerate(zip(base['cells'], nb['cells'])) if x != y]; assert changed == [1, 25], changed
a.out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
print(json.dumps({'source_notebook_sha256': src, 'changed_cells': changed, 'out_notebook_sha256': hashlib.sha256(a.out.read_bytes()).hexdigest()}, indent=1))
