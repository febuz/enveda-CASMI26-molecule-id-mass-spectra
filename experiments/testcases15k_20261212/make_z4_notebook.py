#!/usr/bin/env python3
"""Build the Z4 notebook version from the exact V39cp build (Claude 0440f7, 12-12-2026, PREREG_ZOO_Z4_U_20261212.md, A6 and A8).

Changes against V39cp v2, nothing else:
  1. CFG: candidate label; the last step of V39cu (rank1_swap_margin_gate 999, evidence weight only on e5_unbiased); zoo_lock_rank1; zoo_mix_weight;
  2. source registry + reference list + metadata: the Z3 zoo dataset is replaced by the Z4 zoo dataset;
  3. Stage 10c: a block at the end that, in a mix mode, makes the ranker score a fixed share of the leading score (A8);
  4. Stage 11: zoo_compose is skipped in a mix mode;
  5. header and Stage 10c text, kernel slug, code_file notebook.ipynb.
The Z4 boosters take the same 524 columns in the same order, so the scoring code is untouched. No pandas.

  make_z4_notebook.py --base <v39cp build dir> --out <dir> --label V39cv-... --slug v39cv-... --dataset develuse/... --arm Z4b
                      --mode {unlocked,locked,mix30,mix50} --evidence FILE --header FILE --registry-path PATH"""
import argparse
import datetime
import hashlib
import json
import re
from pathlib import Path

OLD_DS = 'develuse/casmi26-zoo-z3a2-20261211'
OLD_LABEL = 'V39cp-Zoo-Z3A2-AllCand'
MODES = {'locked': (True, 0.0), 'unlocked': (False, 0.0), 'mix30': (False, 0.3), 'mix50': (False, 0.5)}
MIX = '''
# A8 (PREREG_ZOO_Z4_U_20261212.md): in a mix mode the ranker score is a fixed share of the leading score and Stage 11 ranks on the mix, without zoo_compose.
ZOO_MIX = float(CFG.get('zoo_mix_weight', 0.0))
if ZOO_OK and ZOO_MIX > 0:
    _zs = _Z.select(pl.col('molecule_id').cast(pl.Utf8).alias('_zm'), pl.col('cand_key').cast(pl.Utf8).alias('_zk'), pl.col('zoo_score').cast(pl.Float64).alias('_zs'))
    assert _zs.select('_zm', '_zk').n_unique() == _zs.height, 'zoo mix: more than one score per key'
    _n_ctx = CTX.candidates.height
    _c = (CTX.candidates.with_row_index('_zi').with_columns(pl.col('molecule_id').cast(pl.Utf8).alias('_zm'), pl.col('cand_key').cast(pl.Utf8).alias('_zk'))
          .join(_zs, on=['_zm', '_zk'], how='left').sort('_zi'))      # Stage 11 groups by position: the row order must stay
    assert _c.height == _n_ctx
    _zsd = pl.col('_zs').std(ddof=0).over('_zm')
    _zz = pl.when(pl.col('_zs').is_null()).then(pl.col('e5_unbiased')).when(_zsd > 1e-12).then((pl.col('_zs') - pl.col('_zs').mean().over('_zm')) / _zsd).otherwise(0.0)
    _c = _c.with_columns(pl.col('e5_unbiased').alias('e5_before_zoo'), _zz.alias('_zz')).with_columns(((1.0 - ZOO_MIX) * pl.col('e5_unbiased') + ZOO_MIX * pl.col('_zz')).alias('e5_unbiased'))
    assert _c['e5_unbiased'].is_finite().all()
    ZOO['mix'] = {'weight': ZOO_MIX, 'rows': _n_ctx, 'rows_without_zoo_score': int(_c['_zs'].null_count())}
    CTX.candidates = _c.drop('_zi', '_zm', '_zk', '_zs', '_zz')
    print(json.dumps({'stage': '10c_zoo_mix', **ZOO['mix']}))
'''
MD10C = """## Stage 10c — Zoo ranker {arm} over ALL candidates (xgboost `rank:ndcg`, child process), mode `{mode}`
Boosters: the final refit of arm {arm} of `experiments/testcases15k_20261212/z4_train.py` (PREREG_ZOO_Z4_U_20261212.md), three seeds, 500 rounds: 3,575 timsTOF molecules of the
official train set that no network and no active ranker had seen (set U, shards 00-34) plus the 679 R3DEV views. {blank} in training. Features, order and code are those of V39cp: 69 `e5_dump` columns and 455 `feature_factory_500` columns, computed here, hard assert on every name, no zero fill.
{text}
Any failure stops the notebook in the commit and in the rerun: a silent fallback would be read as a ranker result."""
TEXT = {'unlocked': 'Stage 11: every position follows the ranker order, except entries without a ranker score, which keep their place.',
        'locked': 'Stage 11: rank 1 stays the E5 rank 1; every other position follows the ranker order, except entries without a ranker score, which keep their place.',
        'mix': 'The ranker score is a fixed share ({w}) of the leading score: (1 - {w}) z(E5) + {w} z(ranker), z over all table rows of the molecule. Stage 11 ranks on that score.'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def src(c):
    return ''.join(c.get('source', ''))


def put(c, text):
    c['source'] = text.splitlines(keepends=True)
    if c.get('cell_type') == 'code':
        c['outputs'], c['execution_count'] = [], None


def one(cells, test, what):
    hit = [i for i, c in enumerate(cells) if test(c)]
    assert len(hit) == 1, (what, hit)
    return hit[0]


def sub1(s, old, new):
    assert s.count(old) == 1, (old[:80], s.count(old))
    return s.replace(old, new)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for n in ('base', 'out', 'label', 'slug', 'dataset', 'arm', 'evidence', 'header', 'registry-path'):
        ap.add_argument('--' + n, required=True)
    ap.add_argument('--mode', choices=list(MODES), required=True)
    a = ap.parse_args()
    lock, w = MODES[a.mode]
    base, out = Path(a.base), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    nbp = next(base.glob('*.ipynb'))
    raw = nbp.read_bytes()
    nb, meta = json.loads(raw), json.loads((base / 'kernel-metadata.json').read_text())
    man = json.loads((base / 'build_manifest.json').read_text())
    assert sha(raw) == man['generated_notebook_sha256'] and man['label'] == OLD_LABEL, 'the base is not the V39cp build'
    cells = nb['cells']
    before = [src(c) for c in cells]

    # 1. header and CFG
    put(cells[0], Path(a.header).read_text().rstrip() + '\n\n' + src(cells[0]))
    i = one(cells, lambda c: c['cell_type'] == 'code' and f"'candidate': '{OLD_LABEL}'" in src(c), 'cfg')
    s = sub1(src(cells[i]), f"'candidate': '{OLD_LABEL}'", f"'candidate': '{a.label}'")
    s = sub1(s, "'zoo_lock_rank1': True,", f"'zoo_lock_rank1': {lock},\n 'zoo_mix_weight': {w},")
    s = sub1(s, "'rank1_swap_margin_gate': 1.25,", "'rank1_swap_margin_gate': 999.0,")
    m = re.search(r"'evidence_weights': \{([^}]*)\}", s)
    old = dict(re.findall(r"'(\w+)': ([0-9.]+)", m.group(1)))
    assert old['e5_unbiased'] == '0.24' and old['ev_peel_xlib_consensus'] == '0.09' and len(old) == 14, old
    s = sub1(s, m.group(0), "'evidence_weights': " + json.dumps({k: (1.0 if k == 'e5_unbiased' else 0.0) for k in old}).replace('"', "'"))
    put(cells[i], s)

    # 2. registry, references, metadata
    i = one(cells, lambda c: c['cell_type'] == 'code' and '\nsource_registry = {' in '\n' + src(c), 'registry')
    lines = src(cells[i]).split('\n')
    k = [q for q, x in enumerate(lines) if x.startswith('source_registry = {')]
    assert len(k) == 1
    reg = json.loads(lines[k[0]][len('source_registry = '):])
    z3 = reg.pop(OLD_DS)
    reg[a.dataset] = {'dependencies': z3['dependencies'], 'evidence': Path(a.evidence).read_text().strip(), 'nist_status': z3['nist_status']}
    lines[k[0]] = 'source_registry = ' + json.dumps(reg)
    s = '\n'.join(lines)
    m = re.search(r"source_policy_report = sp\.validate_sources\((\[[^\]]*\])", s)
    assert m and m.group(1).count(OLD_DS) == 1
    put(cells[i], s.replace(m.group(1), m.group(1).replace(OLD_DS, a.dataset)))
    assert meta['dataset_sources'].count(OLD_DS) == 1 and 'id_no' not in meta
    meta['dataset_sources'] = [a.dataset if d == OLD_DS else d for d in meta['dataset_sources']]
    meta.update(id=f'develuse/{a.slug}', title=a.slug, code_file='notebook.ipynb')
    assert meta['is_private'] and not meta['enable_internet'] and not meta['enable_gpu']
    refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']]
    assert json.loads(re.search(r"validate_sources\((\[[^\]]*\])", src(cells[i])).group(1).replace("'", '"')) == refs, 'reference list differs from the metadata'

    # 3 and 4. Stage 10c and Stage 11
    i = one(cells, lambda c: c['cell_type'] == 'code' and src(c).startswith('# Stage 10c (V39cp)'), 'code10c')
    assert '_Z = pl.read_parquet(' in src(cells[i])
    put(cells[i], src(cells[i]).rstrip('\n') + '\n' + MIX)
    i = one(cells, lambda c: c['cell_type'] == 'code' and src(c).startswith('import csv\n_by_mid, _fin = CTX.finalize_cascade_and_late_dedup('), 'code11')
    put(cells[i], sub1(src(cells[i]), "if ZOO_OK:\n    _by_mid, _fin['zoo_compose'] = zoo_compose(_by_mid)", "if ZOO_OK and not ZOO_MIX:\n    _by_mid, _fin['zoo_compose'] = zoo_compose(_by_mid)"))
    i = one(cells, lambda c: c['cell_type'] == 'markdown' and src(c).startswith('## Stage 10c'), 'md10c')
    blank = '20 columns that tell the two training sources apart' + (' and 95 structure-only columns (2 are in both groups)' if a.arm in ('Z4be', 'Z4e') else '') + ' are blank'
    put(cells[i], MD10C.format(arm=a.arm, mode=a.mode, blank=blank, text=TEXT['mix' if w else a.mode].format(w=w)))
    for c in cells:
        if c['cell_type'] == 'code':
            compile(src(c), 'cell', 'exec')
            c['outputs'], c['execution_count'] = [], None
    changed = [q for q, (x, c) in enumerate(zip(before, cells)) if x != src(c)]
    assert [cells[q]['cell_type'] for q in changed] == ['markdown', 'code', 'code', 'markdown', 'code', 'code'], changed

    data = (json.dumps(nb, indent=1, ensure_ascii=False) + '\n').encode()
    assert b'import pandas' not in data and b'from pandas' not in data
    (out / 'notebook.ipynb').write_bytes(data)
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=1) + '\n')
    rb = (json.dumps(reg, indent=2, sort_keys=True) + '\n').encode()
    (out / 'source_registry.json').write_bytes(rb)
    manifest = {'generated_notebook_sha256': sha(data), 'registry_sha256': sha(rb), 'registry_path': a.registry_path, 'builder_agent': 'claude', 'builder_session': '0440f7',
                'label': a.label, 'kernel': meta['id'], 'variant': a.mode, 'arm': a.arm, 'zoo_device': 'cpu', 'cells_changed': changed,
                'base': {'kernel': man['kernel'], 'notebook': nbp.name, 'sha256': sha(raw), 'label': OLD_LABEL},
                'changes': ['CFG: candidate label, zoo_lock_rank1, zoo_mix_weight, rank1_swap_margin_gate 999.0, evidence_weights e5_unbiased 1.0 and the other 13 channels 0.0 (V39cu)',
                            f'{OLD_DS} -> {a.dataset} in registry, reference list and metadata', 'Stage 10c: mix block at the end (inactive when zoo_mix_weight is 0)',
                            'Stage 11: zoo_compose is skipped in a mix mode', 'header and Stage 10c text', 'kernel slug'],
                'builder_sha256': sha(Path(__file__).read_bytes()), 'built_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
    (out / 'build_manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
    print(json.dumps({k: manifest[k] for k in ('label', 'kernel', 'variant', 'generated_notebook_sha256', 'registry_sha256', 'cells_changed')}))


if __name__ == '__main__':
    main()
