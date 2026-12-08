"""Build the Kaggle CPU kernel that extracts the 45 paper cases from the e5full panels (Claude, 8 December 2026).

The kernel replays the case selection of docs/paper_review_20261208/collect_cases.py (choose_cases, seed
casmi26-paper-r3dev-cases-20261208, 15 distinct identities per class, one shared `used` set) on the R3DEV clean views of
develuse/casmi26-e5full-foldsafe. It then checks each case against case_evidence.json:
* pool size;
* the k-numbers (1-based position of cand_key in sorted order);
* the truth rank under mass (|ppm| ascending), E5 (_e5) and E0 (baseline), each with cand_key as the tie-break.

Outputs:
* cases45_rows.parquet: all candidate rows of the 45 views, every e5full column;
* cases45_check.json: the per-case reconciliation and the top 10 per ordering.

No pandas; CPU; internet off.
Usage: python3 build_extract_kernel.py  ->  kaggle/casmi26-five-case-extract/{notebook.ipynb, kernel-metadata.json}
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLUG = 'casmi26-five-case-extract'


def md(s):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': s.strip('\n')}


def code(s):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': s.strip('\n')}


CELLS = [
    md('''
# CASMI26: extract of the 45 paper cases from the e5full panels
Replays the case selection of `docs/paper_review_20261208/collect_cases.py` on the R3DEV clean views of
`develuse/casmi26-e5full-foldsafe`, checks every case against `case_evidence.json`, and writes the candidate rows of
the 45 views for the five-case PDF (`experiments/spectrum_to_smiles_20261208/five_cases/`). CPU only; no pandas.
'''),
    code('''
import glob, hashlib, json, os, time
from pathlib import Path
import polars as pl
T0 = time.monotonic()
E5 = sorted(glob.glob('/kaggle/input/**/r3_p0?.parquet', recursive=True))
CE = sorted(glob.glob('/kaggle/input/**/case_evidence.json', recursive=True))
assert len(E5) == 8 and len(CE) == 1, (E5, CE)
OUT = Path('/kaggle/working')
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
print(json.dumps({'e5full_parts': [os.path.basename(p) for p in E5], 'case_evidence_sha256': sha(CE[0]), 'polars': pl.__version__}))
'''),
    md('''
## 1. The R3DEV clean universe
One row per view: `_group` (= gid), `key`, `cls`, `mid`, `catv`. Same filter as the collector:
`cohort == 'R3DEV'` and `cond == 'clean'`.
'''),
    code('''
LZ = pl.scan_parquet(E5)
cols = LZ.collect_schema().names()
print(len(cols), 'columns')
UNI = (LZ.filter((pl.col('cohort') == 'R3DEV') & (pl.col('cond') == 'clean'))
         .select(pl.col('_group').alias('gid'), 'key', 'cls', 'mid', 'catv').unique().collect())
assert UNI['gid'].n_unique() == UNI.height, 'duplicate group identity'
print(UNI.height, 'views;', dict(sorted(UNI.group_by('cls').len().iter_rows())))
'''),
    md('''
## 2. Case selection (identical to `choose_cases`)
Per class in the order class1, class2, class3: sort the eligible views by `sha256(seed|key)` and then gid, skip keys that
were already used (one `used` set shared across the classes), and take the first 15. Case names are `C{class}-{nn}`.
'''),
    code('''
SEED = 'casmi26-paper-r3dev-cases-20261208'
used, chosen = set(), []
for kind in ('class1', 'class2', 'class3'):
    eligible = UNI.filter(pl.col('cls') == kind).to_dicts()
    eligible.sort(key=lambda r: (hashlib.sha256(f"{SEED}|{r['key']}".encode()).hexdigest(), r['gid']))
    n = 0
    for r in eligible:
        if r['key'] in used:
            continue
        used.add(r['key']); n += 1
        chosen.append({**r, 'case': f"C{kind[-1]}-{n:02d}"})
        if n == 15:
            break
    assert n == 15, kind
print(len(chosen), 'cases;', [c['case'] for c in chosen[:3]], '...')
'''),
    md('''
## 3. Rows of the 45 views and the three stored orderings
* **Mass:** `mass_error_ppm` ascending.
* **E5:** `_e5` descending.
* **E0:** `baseline` descending.

The tie-break is always `cand_key` ascending. The k-number is the 1-based position of `cand_key` in sorted order, as in
the collector.
'''),
    code('''
gids = [c['gid'] for c in chosen]
ROWS = LZ.filter(pl.col('_group').is_in(gids) & (pl.col('cohort') == 'R3DEV')).collect()
print(ROWS.shape)
STAGES = {'mass': ('mass_error_ppm', False), 'e5': ('_e5', True), 'e0': ('baseline', True)}
def order(g, col, desc):
    return g.sort([col, 'cand_key'], descending=[desc, False], nulls_last=True)
'''),
    code('''
evidence = {c['case']: c for c in json.loads(Path(CE[0]).read_text())['cases']}
check, problems = [], []
for c in chosen:
    g = ROWS.filter(pl.col('_group') == c['gid'])
    keys = sorted(g['cand_key'].to_list()); kn = {k: i for i, k in enumerate(keys, 1)}
    ev = evidence[c['case']]
    rec = {k: c[k] for k in ('case', 'gid', 'key', 'cls', 'mid', 'catv')}
    rec.update(pool=g.height, pool_expected=ev['replay_pool_candidates'], truth_in_pool=bool(g['label'].sum()))
    if g.height != ev['replay_pool_candidates']:
        problems.append((c['case'], 'pool', g.height, ev['replay_pool_candidates']))
    truth = g.filter(pl.col('label') == 1)['cand_key'].to_list()
    rec['truth_k'] = kn[truth[0]] if truth else None
    rec['stages'] = {}
    for name, (col, desc) in STAGES.items():
        o = order(g, col, desc)
        ks = o['cand_key'].to_list()
        r = (ks.index(truth[0]) + 1) if truth else None
        top = [{'k': kn[x['cand_key']], 'cand_key': x['cand_key'], 'score': x[col], 'label': int(x['label'])} for x in o.head(10).to_dicts()]
        rec['stages'][name] = {'truth_rank': r, 'top10': top}
        st = (ev.get('stages') or {}).get(name)
        if st is not None:
            if st['truth_rank'] != r or st['top']['candidate'] != top[0]['k']:
                problems.append((c['case'], name, r, st['truth_rank'], top[0]['k'], st['top']['candidate']))
        elif truth:
            problems.append((c['case'], name, 'evidence has no stage but truth present'))
    check.append(rec)
print('cases checked:', len(check), '| mismatches:', len(problems))
for p in problems[:20]:
    print('  ', p)
'''),
    md('''
## 4. Outputs
`cases45_rows.parquet` (all e5full columns of the 45 views) and `cases45_check.json` (reconciliation and the top 10 per
ordering). Both sha256 values are printed below.
'''),
    code('''
ROWS.write_parquet(OUT / 'cases45_rows.parquet')
(OUT / 'cases45_check.json').write_text(json.dumps({'seed': SEED, 'e5full_columns': cols, 'mismatches': problems, 'cases': check}, indent=1, default=str))
print(json.dumps({'rows': ROWS.height, 'rows_sha256': sha(OUT / 'cases45_rows.parquet'), 'check_sha256': sha(OUT / 'cases45_check.json'),
                  'mismatches': len(problems), 'seconds': round(time.monotonic() - T0, 1)}))
'''),
    code('''
for c in check:
    if c['case'] in ('C1-04', 'C1-10', 'C1-01', 'C2-08', 'C3-04'):
        s = c['stages']
        print(c['case'], c['cls'], 'pool', c['pool'], 'truth k', c['truth_k'], '| ranks mass/e5/e0:',
              s['mass']['truth_rank'], s['e5']['truth_rank'], s['e0']['truth_rank'], '| e0 top k', s['e0']['top10'][0]['k'])
'''),
]


def main():
    nb = {'cells': CELLS, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                                       'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
    for i, c in enumerate(nb['cells']):
        c['id'] = f'c{i:03d}'
        if c['cell_type'] == 'code':
            compile(c['source'], f'cell{i}', 'exec')
    out = HERE / 'kaggle' / SLUG; out.mkdir(parents=True, exist_ok=True)
    b = (json.dumps(nb, indent=1) + '\n').encode(); (out / 'notebook.ipynb').write_bytes(b)
    meta = dict(id=f'develuse/{SLUG}', title='CASMI26 Five Case Extract', code_file='notebook.ipynb', language='python',
                kernel_type='notebook', is_private=True, enable_gpu=False, enable_tpu=False, enable_internet=False,
                dataset_sources=['develuse/casmi26-e5full-foldsafe', 'develuse/casmi26-spectrum-to-smiles-inputs'],
                competition_sources=[], kernel_sources=[], model_sources=[])
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    print(json.dumps({'status': 'BUILT', 'cells': len(nb['cells']), 'sha256': hashlib.sha256(b).hexdigest()}))


if __name__ == '__main__':
    main()
