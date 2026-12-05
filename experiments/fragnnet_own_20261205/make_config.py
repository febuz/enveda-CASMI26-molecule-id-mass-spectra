#!/usr/bin/env python3
"""FraGNNet training config for our own fold-safe CASMI data (Claude, 05-12; OFAT A1; issue #15).
Derived from the upstream config/spectraverse/fragnnet/cv0.yml by exact text substitutions (each asserted), so any
upstream change fails loudly. Usage: python make_config.py <upstream cv0.yml> <out.yml> [--epochs N] [--tag pilot]
"""
import argparse
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--epochs', type=int, default=10)
ap.add_argument('--tag', default='pilot'); ap.add_argument('--workers', type=int, default=8); a = ap.parse_args()
s = Path(a.src).read_text()
subs = [
    ('wandb_name: spectraverse_fragnnet_cv0', f'wandb_name: casmi_fragnnet_{a.tag}'),
    ('wandb_group: spectraverse_fragnnet', 'wandb_group: casmi_fragnnet'),
    ('spec_fp: data/proc/spectraverse/spec_df.pkl', 'spec_fp: data/proc/casmi/spec_df.pkl'),
    ('mol_fp: data/proc/spectraverse/mol_df.pkl', 'mol_fp: data/proc/casmi/mol_df.pkl'),
    ('split_dp: data/split/spectraverse_benchmark/cv0', 'split_dp: data/split/casmi'),
    ('frag_dp: data/frag/spectraverse_ma_mi_d3_h4_isoFalse/dags', 'frag_dp: data/frag/casmi_d3_h4/dags'),
    ('min_epochs: 100', f'min_epochs: {a.epochs}'),
    ('max_epochs: 100', f'max_epochs: {a.epochs}'),
    ('upload_checkpoints: True', 'upload_checkpoints: False'),
    ('num_workers: 6', f'num_workers: {a.workers}'),
]
for old, new in subs:
    assert s.count(old) == 1, f'upstream config changed: {old!r} occurs {s.count(old)}x'
    s = s.replace(old, new)
# our instrument vocabulary includes QqQ and unknown (stage 02 standardises to QQQ / NA)
old = '  inst_types:\n    - "FT"\n    - "QTOF"\n    - \'IT\'\n    - "Other"'
assert s.count(old) == 1, 'inst_types block changed upstream'
s = s.replace(old, '  inst_types:\n    - "FT"\n    - "QTOF"\n    - \'IT\'\n    - "QQQ"\n    - "NA"\n    - "Other"')
Path(a.out).write_text(s); print('config written', a.out)
