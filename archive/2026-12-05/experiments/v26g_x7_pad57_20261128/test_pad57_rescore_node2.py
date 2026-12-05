"""Unit test of the V26g driver functions pad57_init/pad57_rescore on node2 (Claude, 28-11): rank of the truth under the
driver function versus A2's fused rank on the same FRESHDEV windows, plus the failure path. CPU only."""
import ast, hashlib, json, math, sys, tempfile, time
from pathlib import Path
import numpy as np, polars as pl
sys.path.insert(0, '/mnt/pmem1/casmi26/src')
src = Path(sys.argv[1]).read_text(); t = ast.parse(src)
ns = {'np': np, 'math': math, 'json': json, 'hashlib': hashlib, 'Path': Path}
for n in t.body:
    if isinstance(n, ast.FunctionDef) and n.name in ('pad57_init', 'pad57_rescore'):
        exec(compile(ast.Module([n], []), 'drv', 'exec'), ns)
d = Path(tempfile.mkdtemp()); P = Path('/home/knight2/casmi26/runs/pad57_a6000/out'); files = {}
for f in ('bienc_jepa.pt', 'forward_ms2.pt'):
    (d/f).symlink_to(P/f); files[f] = {'sha256': hashlib.sha256((P/f).read_bytes()).hexdigest()}
(d/'pad57_asset_manifest.json').write_text(json.dumps({'files': files})); M57 = ns['pad57_init'](d)
import q350_test as Q, argparse, pyarrow.parquet as pq
from rdkit import Chem
from rdkit.Chem.Descriptors import ExactMolWt
qa = argparse.Namespace(v6=Path('/home/knight2/casmi26/runs/fpnet_v7/out'), train=Path('/home/knight2/casmi26/data/train.parquet'), fpnet_src=Path('/mnt/pmem1/casmi26/src'),
                        groups=[Path('/mnt/pmem1/casmi26/src/groups_eval0.parquet')]); Qs = Q.query_fps(qa)
A2 = pl.read_parquet('/mnt/pmem1/casmi26/runs/L350F/a2_pad57/per_query.parquet'); a2 = {str(r['mid']): r for r in A2.to_dicts()}
G = pl.read_parquet('/mnt/pmem1/casmi26/src/groups_eval0.parquet'); rows_of = dict(zip(G['mid'].cast(pl.Utf8).to_list(), G['rows'].to_list()))
T = pq.read_table('/home/knight2/casmi26/data/train.parquet', columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'adduct', 'ionization_mode', 'collision_energy_ev'])
lay = pl.read_ipc(Path('/mnt/pmem1/casmi26/runs/L350F/layer_sorted.arrow'), memory_map=True); M = lay['mass'].to_numpy(); SM = lay['smiles']; SRC = lay['src'].to_numpy()
from rdkit.Chem import rdFingerprintGenerator
g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False); out = []; t0 = time.time()
for mid, (key, tsmi, p) in list(Qs.items())[:40]:
    r2 = a2.get(str(mid))
    if not r2 or not r2.get('present'):
        continue
    tm = Chem.MolFromSmiles(tsmi); Chem.RemoveStereochemistry(tm); tcan = Chem.MolToSmiles(tm, isomericSmiles=False); mass = ExactMolWt(tm)
    lo, hi = np.searchsorted(M, mass*(1-10e-6)), np.searchsorted(M, mass*(1+10e-6)); keep = np.flatnonzero(SRC[lo:hi] == 1); sm = SM.slice(lo, hi-lo).gather(keep).to_list()
    sfp = np.full(len(sm), -1.)
    for i, s in enumerate(sm):
        m = Chem.MolFromSmiles(s)
        if m is not None:
            on = list(g.GetFingerprint(m).GetOnBits()); inter = float(p[on].sum()); sfp[i] = inter/(p.sum()+len(on)-inter+1e-6)
    h1 = (sfp-sfp.mean())/(sfp.std()+1e-9)
    specs = []
    for r in T.take(list(rows_of[str(mid)])).to_pylist():
        ce = r['collision_energy_ev']; r['ce'] = float(np.mean(ce)) if ce else None; specs.append(r)
    sc = ns['pad57_rescore'](M57, sm, sfp, h1, np.zeros(len(sm)), 0.0, specs, 2000)
    ti = sm.index(tcan); rk = int((sc > sc[ti]).sum()) + 1 if np.isfinite(sc[ti]) else None
    out.append({'mid': mid, 'window': len(sm), 'driver_rank': rk, 'a2_fus': r2['fus'], 'a2_v7': r2['v7']})
try:
    ns['pad57_rescore'](M57, ['C'], np.zeros(1), np.zeros(1), np.zeros(1), 0., [], 10); fail = 'no error'
except ValueError as e:
    fail = 'ValueError: ' + str(e)
R = pl.DataFrame(out); print(R); same = R.filter(pl.col('driver_rank').is_not_null())
print(json.dumps({'queries': R.height, 'secs_per_query': round((time.time()-t0)/max(R.height, 1), 2), 'failure_path': fail,
                  'driver_rank_le_a2_fus+5': int(((same['driver_rank'] - same['a2_fus']).abs() <= 5).sum()), 'driver_mrr25': float(np.mean([1/r if r and r <= 25 else 0 for r in R['driver_rank'].to_list()])),
                  'a2_fus_mrr25': float(np.mean([1/r if r and r <= 25 else 0 for r in R['a2_fus'].to_list()])), 'a2_v7_mrr25': float(np.mean([1/r if r and r <= 25 else 0 for r in R['a2_v7'].to_list()]))}))
