#!/usr/bin/env python3
"""Runs the two final reads of z4_train.py (veto, confirm) on OPEN shards 0-1 with smoke-test models, so that the one real read cannot fail on a code
error. Reads no label of set V and nothing of shards 35-44. Needs the smoke-test folder of `z4_train.py cv --shards 0-1 --rounds 20`. Claude 0440f7, 12-12-2026."""
import argparse
import json
import shutil
import sys
from pathlib import Path

import polars as pl

import z4_train as Z

src, out = Path(sys.argv[1]), Path(sys.argv[2])
shutil.rmtree(out, ignore_errors=True)
(out / 'final').mkdir(parents=True)
for arm in ('Z4b', 'Z4e'):
    ms = []
    for s, k in zip(Z.SEEDS, range(3)):
        p = out / 'final' / f'{arm}_final_seed{s}.json'
        shutil.copy(src / 'models' / f'{arm}_fold{k}.json', p)
        ms.append({'file': p.name, 'sha256': Z.sha(p)})
    (out / f'final_{arm}.json').write_text(json.dumps({'result': {'models': ms}}))
(out / 'choice.json').write_text(json.dumps({'z3_mix': {'mode': 'mix50'}, 'models': [{'arm': 'Z4b', 'mode': 'mix50'}, {'arm': 'Z4e', 'mode': 'unlocked'}]}))
a = argparse.Namespace(cmd='confirm', out=str(out), nthread=8, extra=[], z4='/dev/shm/testcases15k/z4', runs='/dev/shm/testcases15k/runs/V39cp_v2_U', shards=[0, 1],
                       labels=str(Z.K / 'testcases15k_20261212/U/U_labels.parquet'), without_veto=False)
# 1. the veto path: the same groups as cmd_veto, with a score column that U does not have
g = lambda T: [(f'alle ({T.height})', T), ('waarheid in de pool', T.filter(pl.col('in_pool')))]
v = Z.read_once(a, 'veto_read.json', g, lambda x: True)
print('veto-pad', json.dumps(v['verdict']))
try:
    Z.read_once(a, 'veto_read.json', g, lambda x: True)
    sys.exit('FOUT: een tweede lezing werd niet geweigerd')
except AssertionError as e:
    print('tweede lezing geweigerd:', e)
# 2. the confirm path with another ranker's lists for every molecule
u, _ = Z.open_blocks(a, [0, 1], r3dev=False)
pl.DataFrame([{'molecule_id': m, 'keys': b.prod.get(m, [])} for b in u for m in b.mids]).write_parquet(out / 'extra.parquet')
a.extra = [f'uranker={out}/extra.parquet']
Z.HOLDOUT = [0, 1]
r = Z.cmd_confirm(a)
first = next(iter(r['sets'].values()))
assert first['mrr']['uranker'] == first['mrr']['production'], 'the extra ranker is not scored as given'
print('confirm-pad', json.dumps(r['verdict']), list(r['sets']))
# 3. a changed model is refused
p = next((out / 'final').glob('Z4b_*'))
p.write_text(p.read_text() + ' ')
for f in ('confirm_read.json',):
    (out / f).unlink()
try:
    Z.cmd_confirm(a)
    sys.exit('FOUT: een gewijzigd model werd geaccepteerd')
except AssertionError as e:
    print('gewijzigd model geweigerd:', e)
print('GESLAAGD')
