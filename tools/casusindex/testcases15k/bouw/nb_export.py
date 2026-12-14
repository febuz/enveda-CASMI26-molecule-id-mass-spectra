#!/usr/bin/env python3
"""Final lists of the own notebook versions on the open U cases, for 00_index.html. Writes plain scripts (a file:// page may not use fetch). Claude 0440f7, 13-12-2026.
  nb_export.py VERSIES.json OUT      index.js  window.NB_INDEX(<base64 gzip json>): notebooks, rank per case, part per case;   NN.js  window.NB_DEEL("NN", ...): lists and new candidates per 50 cases"""
import sys, json, datetime as dt; from concurrent.futures import ProcessPoolExecutor; from pathlib import Path
H = Path(__file__).parent; sys.path.insert(0, str(H)); import export_node2 as X
def teken(s): X._mk or X._init(); return s, X.describe(s)
if __name__ == '__main__':
    import polars as pl; V = json.loads(Path(sys.argv[1]).read_text()); out = Path(sys.argv[2]); out.mkdir(exist_ok=True); O = Path('/dev/shm/testcases15k/nbpagina'); R = Path('/dev/shm/testcases15k/runs/V39cp_v2_U'); T = X.N; vrij = set(json.loads((T.parent / 'detailcases_20261212/vrij.json').read_text())); lab = {str(r['molecule_id']): r for r in pl.read_parquet(T / 'U/U_labels.parquet').iter_rows(named=True)}; assert len(vrij) == 1229 and not any(X.closed('U', lab[m]['inchikey14_raw']) for m in vrij)
    L = {'V39da': pl.read_parquet(O / 'basis.parquet').with_columns(pl.lit('').alias('kind'))}; stand = {}
    for v in ('V39db', 'V39dc', 'V39dd', 'V39de'):
        P = [O / f'{v}_{p}' for p in range(4)]
        if not all((p / 'nieuw_lists.parquet').is_file() and (p / 'nieuw_report.json').is_file() for p in P): print(v, 'nog niet klaar, weggelaten'); continue
        rep = [json.loads((p / 'nieuw_report.json').read_text()) for p in P]; assert not any(r['skipped_time'] for r in rep), 'molecules left out'; spec = {r['spec_sha16'] for r in rep}; assert len(spec) == 1; L[v] = pl.concat([pl.read_parquet(p / 'nieuw_lists.parquet') for p in P]); stand[v] = dict(spec=spec.pop(), ingevoegd=sum(r['inserted'] for r in rep), plaats1=sum(r['first'] for r in rep))
    bekend = {}      # keys that the page already draws from the case log
    for h in range(35):
        w = R / f'shard_{h:02d}/work'
        for fn in X.FILES.values():
            for m, (s, k) in X.read_lists(w / fn).items():
                if m in vrij: bekend.setdefault(m, set()).update(k)
    lists, ranks = {m: {} for m in vrij}, {m: {} for m in vrij}
    for v, d in L.items():
        assert set(d['molecule_id'].unique().to_list()) == vrij, v
        for (m,), g in d.sort('molecule_id', 'place').group_by('molecule_id', maintain_order=True):
            k = g['key'].to_list(); t = {lab[m]['metric_key'], lab[m]['inchikey14_raw']}; assert len(k) == len(set(k)) <= 25; lists[m][v] = list(zip(k, g['smiles'].to_list(), g['kind'].to_list())); ranks[m][v] = next((i + 1 for i, x in enumerate(k) if x in t), None)
    nieuw = {s for m in vrij for x in lists[m].values() for k, s, q in x if k not in bekend[m]}; print('lijsten', list(L), 'te tekenen', len(nieuw), flush=True)
    with ProcessPoolExecutor(10, initializer=X._init) as ex: D = dict(ex.map(teken, sorted(nieuw), chunksize=50))
    ids = sorted(vrij); deel = {}
    for a in range(0, len(ids), 50):
        n = f'{a // 50:02d}'; o = {}
        for m in ids[a:a + 50]:
            deel[m] = n; c = {}
            for x in lists[m].values():
                for k, s, q in x:
                    if k not in bekend[m] or q: e = c.setdefault(k, {}); e.update(dict(zip('sfmd', [s, *D[s]])) if k not in bekend[m] else {}); e.update({'mk': q} if q else {})
            o[m] = {'l': {v: [k for k, _, _ in x] for v, x in lists[m].items()}, 'c': c}
        (out / f'{n}.js').write_text(f'window.NB_DEEL({json.dumps(n)},{json.dumps(X.pack(o))});')
    for r in V:
        v = r['v']
        if v in L: x = [ranks[m][v] for m in ids]; r.update(n=len(x), mrr=round(sum(1 / i for i in x if i) / len(x), 4), eerste=sum(i == 1 for i in x), buiten=sum(i is None for i in x), **stand.get(v, {})); print(v, r['n'], r['mrr'], r['eerste'], r['buiten'], stand.get(v))
    (out / 'index.js').write_text(f"window.NB_INDEX({json.dumps(X.pack({'made': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'nb': V, 'r': ranks, 'deel': deel}))});"); print('klaar', sum(p.stat().st_size for p in out.glob('*.js')) // 1000, 'kB', flush=True)
