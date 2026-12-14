"""Lists of V39dd and V39de for the 1,229 open cases of the case page, out of fold: each case is ordered by tree models (two) that did not learn from that case. Same merge rules as the notebook stage. Claude 0440f7, 13-12-2026.   nb_oof.py WORKERS"""
import sys, json, pickle; from pathlib import Path; H = Path('/media/knight2/claude-data/knight1/testcases15k_20261212/koppel'); sys.path[:0] = [str(H), str(H / 'modules')]
def sleutel(s): import nieuw_stage7 as S; return s, S.mkey(s)
if __name__ == '__main__':
    NW = int(sys.argv[1]); sys.argv = ['x', 'geen']; from shared_matrix_runtime import install_zero_pandas_guard; install_zero_pandas_guard(); import fit6 as M, numpy as np, polars as pl, nieuw_stage7 as S, multiprocessing as mp; from concurrent.futures import ProcessPoolExecutor
    O = M.O; U = Path('/dev/shm/testcases15k/nbpagina'); vrij = set(json.loads(Path('/media/knight2/claude-data/knight1/detailcases_20261212/vrij.json').read_text())); X = {}; Z = {}; N = {}; G = {}
    for w in ('U', 'U3'):
        for x in M.F.load(w):
            if x['m'] in vrij: X[x['m']] = (w, x)
        Z[w], N[w] = np.load(O / f'nieuw3_{w}/dump/dump.npz'), np.load(O / f'np_{w}.npz'); G.update({m: g.sort('place') for (m,), g in pl.read_parquet(O / f'nieuw3_{w}/lists60.parquet').filter(pl.col('molecule_id').is_in(list(vrij))).group_by('molecule_id')})
    assert set(X) == vrij; plan = {}; nodig = set()
    for v, naam, c1, c2 in (('V39dd', 'basis', 0., 0.), ('V39de', 'coco', 1., .5)):
        out = pickle.load(open(O / f'fit8_{naam}.pkl', 'rb'))['out']
        for m, (w, x) in X.items():
            z, y, na = out[w, m, 'A']; g = G[m]; lk, ls = g['key'].to_list()[:25], g['smiles'].to_list()[:25]
            if z is None: plan[v, m] = [(k, s, '') for k, s in zip(lk, ls)]; continue
            assert na == len(lk) == min(25, len(x['sa'])); ka = np.zeros(len(x['sa']), bool); ka[:na] = True; made = ~np.isnan(x['info'][:, :3]).all(1); kb = np.flatnonzero(made & (~x['yb'] | (not x['in_pool'])) & ~np.isin(x['key'], x['ka'][ka])); assert na + len(kb) == len(z); co = N[w][m + '|A'][:na, 1]; s = z + 2 * np.r_[c1 * co, np.full(len(kb), c2)]; o = S.volgorde(s, x['lib'] >= M.THR)[:60]; smi, srt = Z[w][m + '|smiles'], Z[w][m + '|soort']
            plan[v, m] = [(lk[j], ls[j], '') if j < na else (None, str(smi[kb[j - na]]), str(srt[kb[j - na]])) for j in o]; nodig |= {q[1] for q in plan[v, m][:45] if q[0] is None}
    print('te bepalen sleutels', len(nodig), flush=True)
    with ProcessPoolExecutor(NW, mp_context=mp.get_context('spawn')) as ex: K = dict(ex.map(sleutel, sorted(nodig), chunksize=40))
    for v, pk in (('V39dd', 'casmi26-boom-code-20261213'), ('V39de', 'casmi26-natuur-code-20261213')):
        rows, ins, eerste = [], 0, 0
        for m in vrij:
            have = {k for k, _, _ in plan[v, m] if k}; uit = []
            for k, s, q in plan[v, m]:
                if k is None:
                    k = K.get(s)
                    if not k or k in have: continue
                    have.add(k)
                uit.append((m, len(uit) + 1, s, k, q != '', q))
                if len(uit) == 25: break
            rows += uit; ins += sum(r[4] for r in uit); eerste += uit[0][4]
        D = pl.DataFrame(rows, schema={'molecule_id': pl.String, 'place': pl.Int32, 'smiles': pl.String, 'key': pl.String, 'made': pl.Boolean, 'kind': pl.String}, orient='row'); assert D['molecule_id'].n_unique() == 1229 and D.select('molecule_id', 'key').n_unique() == D.height; lab = {str(a): {b, c} for a, b, c in pl.read_parquet(H.parent / 'U/U_labels.parquet').select('molecule_id', 'metric_key', 'inchikey14_raw').iter_rows()}; R = [next((i + 1 for i, k in enumerate(g.sort('place')['key'].to_list()) if k in lab[m]), None) for (m,), g in D.group_by('molecule_id')]
        for p in range(4): E = U / f'{v}_{p}'; E.mkdir(exist_ok=True); D.filter(pl.col('molecule_id').is_in(sorted(vrij)[p::4])).write_parquet(E / 'nieuw_lists.parquet'); (E / 'nieuw_report.json').write_text(json.dumps({'skipped_time': 0, 'spec_sha16': S.sha(Path('/dev/shm/testcases15k/nieuwpkg') / pk / 'nieuw_spec.json')[:16], 'inserted': ins if p == 0 else 0, 'first': eerste if p == 0 else 0, 'out_of_fold': True}))
        print(v, 'MRR@25', round(float(np.mean([1 / r if r else 0 for r in R])), 4), 'plaats 1', sum(r == 1 for r in R), 'buiten 25', sum(r is None for r in R), 'eigen stoffen in de lijsten', ins, 'op plaats 1', eerste)
