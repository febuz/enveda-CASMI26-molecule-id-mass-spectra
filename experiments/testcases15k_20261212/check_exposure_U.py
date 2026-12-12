#!/usr/bin/env python3
"""Evidence that no active model of the V39cp/V39cq chain was trained on a molecule of set U (or V: check_exposure_U.py V) (12-12-2026, Claude 0440f7).

Counts U's identities (raw InChIKey14 and metric key) among the training truths of every model in the chain. Read only; no identity is printed."""
import hashlib
import json
import sys
from pathlib import Path

import polars as pl

BASE = Path('/media/knight2/claude-data/knight1/testcases15k_20261212')
STAGE = Path('/media/knight2/claude-data/knight1/kaggle_input_stage_20261211')
ZOO = Path('/media/knight2/claude-data/knight1/zoo_20261211')
ROOTS = [Path('/home/knight2/casmi26'), Path('/mnt/pmem1/casmi26'), Path('/media/knight2/claude-data/knight1')]


def keys_of(p, col, labelled):
    lf = pl.scan_parquet(p)
    if labelled:
        lf = lf.filter(pl.col('label').cast(pl.Int32) > 0)
    return {x[:14] for x in lf.select(col).unique().collect()[col].drop_nulls().to_list()}


def training_sources():
    """Yield (model, source, InChIKey14 and metric keys of its training truths) for every ranker of the chain. FPNet v7 is a rule, see main()."""
    yield 'Zoo Z3-A2 (R3DEV prodpool)', 'inputs_prodpool/views.parquet key', keys_of(ZOO / 'inputs_prodpool/views.parquet', 'key', False)
    yield 'Zoo Z3-A2 (R3DEV prodpool)', 'inputs_prodpool/labels.parquet cand_key', keys_of(ZOO / 'inputs_prodpool/labels.parquet', 'cand_key', True)
    d = next(STAGE.rglob('r3_p00.parquet')).parent
    for p in [*sorted(d.glob('r3_p0*.parquet')), *sorted(d.glob('FRESHDEV*.parquet'))]:
        yield 'E5-full panels (R3TRAIN, R3DEV, FRESHDEV)', p.name, keys_of(p, 'cand_key', True)
    ea = next(STAGE.rglob('candidate_pairs.parquet')).parent
    yield 'LightGBM baseline (candidate_pairs)', 'candidate_pairs.parquet truth_key', keys_of(ea / 'candidate_pairs.parquet', 'truth_key', False)
    seen = set()
    for r in ROOTS:
        for p in r.rglob('summary_train.parquet'):
            q = str(p)
            model = ('Rankers P, H2E, H2G (v4 NP TRAIN, t2u-train)' if 'audit-v4-np-train' in q or 't2u-train' in q else
                     'E5-full panels (R3TRAIN, R3DEV, FRESHDEV)' if '/runs/r3/panels/' in q else
                     'old panels of 19-11 (v3, patterns), no active ranker' if 'v3_panels_train' in q or 'patterns_train' in q else None)
            if model is None or 'tc15k_inputs' in q or 'key' not in pl.read_parquet_schema(p):
                continue
            ids = keys_of(p, 'key', False)
            h = hashlib.sha256(json.dumps(sorted(ids)).encode()).hexdigest()[:12]
            if h not in seen:
                seen.add(h)
                yield model, '/'.join(p.parts[-4:]), ids


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'U'
    lab = pl.read_parquet(BASE / name / f'{name}_labels.parquet')
    U = set(lab['inchikey14_raw'].to_list()) | set(lab['metric_key'].to_list())
    out = {}

    def add(model, source, ids):
        out.setdefault(model, []).append({'source': source, 'training_identities': len(ids), 'in_U': len(ids & U), 'hits': sorted(ids & U)})

    exc = set(json.loads(next(STAGE.rglob('casmi26-fpnet-v7-node2-a5000-20261128/fpnet_excluded_identities.json')).read_text()))
    trained = [k for k in lab['inchikey14_raw'].to_list()
               if k not in exc and int.from_bytes(hashlib.sha256((k + 'fpval').encode()).digest()[:8], 'big') % 100 >= 3]
    out['FPNet v7'] = [{'source': "h64(ik14 + 'fpval') % 100 < 3 or exclusion list", 'training_identities': None, 'in_U': len(trained)}]
    old_hits = set()
    for model, source, ids in training_sources():
        add(model, source, ids)
        if model.startswith('old'):
            old_hits |= ids & U
    key2mid = {**dict(zip(lab['metric_key'].to_list(), lab['molecule_id'].to_list())), **dict(zip(lab['inchikey14_raw'].to_list(), lab['molecule_id'].to_list()))}
    old_ids = sorted({key2mid[k] for k in old_hits})
    tot = {m: sum(x['in_U'] for x in v) for m, v in out.items()}
    per_case = {m: sorted({key2mid[k] for x in v for k in x.get('hits', ())}) for m, v in out.items() if m != 'FPNet v7'}
    rec = {'set': name, 'case_ids_per_model': per_case, 'molecules': lab.height, 'in_U_per_model': tot, 'case_ids_in_old_panels': old_ids, 'not_active_in_V39cp': {
        'tb-scorer-l2tims': 'trained on the full train set, stage 8b logs REMOVED_OWNER_10_12_L2', 'v40a panel': 'stage 8 logs SKIPPED_WEIGHT_ZERO',
        'ultrams u-head': 'stage 9 logs active_channels []'}, 'detail': out}
    for v in out.values():
        for x in v:
            x.pop('hits', None)
    (BASE / f'receipts/{name}_exposure_check.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps(tot, indent=1))
    print('cases per model:', {m: len(v) for m, v in per_case.items()})
    for m, v in out.items():
        for x in v:
            if x['in_U']:
                print(m, x)
    print('cases in the old panels:', len(old_ids))
    return 0 if not any(v for m, v in tot.items() if not m.startswith('old')) else 1


if __name__ == '__main__':
    sys.exit(main())
