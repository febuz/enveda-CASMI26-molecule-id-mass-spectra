"""In-RAM L350-F prefilter for FRESHDEV (Claude, 28-11; owner: "Gebruik ook meer ram"). The whole candidate layer
(generated + PubChem, mass-sorted) is held in RAM, ~70-90 GB. Per FRESHDEV query (v7 TF/MLP ensemble, production
inference), the +-10 ppm window is ranked by probability-Tanimoto on exact Morgan r2/4096 bits (computed in a 72-worker
pool). Outputs:
  - runs/L350F/prefilter/topk.parquet: the top-300 per query (smiles, src, score, rank), the input for the pipeline screen;
  - runs/L350F/prefilter/report.json: whether the truth is present in the layer at all (FRESHDEV truths are held out from
    generation, so presence means regenerated or in PubChem), recall@K for K in {25, 100, 300, 1000} of the held-out truth,
    and window sizes.
No pandas. Usage: python3 l350_prefilter_ram.py --groups groups_eval0.parquet groups_eval1.parquet"""
from __future__ import annotations
import argparse, glob, json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
sys.path.insert(0, str(Path(__file__).resolve().parent))
import q350_test as Q
assert 'pandas' not in sys.modules
T0 = time.monotonic()


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}), flush=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--root', type=Path, default=Path('/mnt/pmem0/casmi26/runs/L350F'))
    ap.add_argument('--v7', type=Path, default=Path('/home/knight2/casmi26/runs/fpnet_v7/out')); ap.add_argument('--train', type=Path, default=Path('/home/knight2/casmi26/data/train.parquet'))
    ap.add_argument('--fpnet-src', type=Path, default=Path('/mnt/pmem0/casmi26/src')); ap.add_argument('--groups', type=Path, nargs='+', required=True)
    ap.add_argument('--workers', type=int, default=72); ap.add_argument('--k', type=int, default=300)
    ap.add_argument('--tag', default='prefilter'); a = ap.parse_args()   # --tag: output subdir (NP-DEV run: prefilter_npdev)
    out = a.root/a.tag; out.mkdir(exist_ok=True)
    ipc0 = a.root/'layer_sorted.arrow'
    gen = (pl.concat([pl.read_parquet(f, columns=['smiles', 'mass']) for f in sorted(glob.glob(str(a.root/'layer/gen_*.parquet')))]).with_columns(pl.lit(0, pl.Int8).alias('src')) if not ipc0.exists() else None)
    pc = None if ipc0.exists() else pl.concat([pl.read_parquet(f, columns=['smiles_rd', 'mono_mass']).rename({'smiles_rd': 'smiles', 'mono_mass': 'mass'}) for f in sorted(glob.glob(str(a.root/'pubchem_q/pubchem_q_*.parquet')))]).drop_nulls('smiles').with_columns(pl.lit(1, pl.Int8).alias('src'))
    ipc = a.root/'layer_sorted.arrow'   # PMem as overflow memory: an uncompressed Arrow IPC file on the DAX filesystem, memory-mapped (no DRAM copy)
    if not ipc.exists():
        lay = pl.concat([gen, pc]).sort('mass'); lay.write_ipc(ipc.with_suffix('.tmp'), compression='uncompressed'); ipc.with_suffix('.tmp').rename(ipc)
        log(stage='layer_built_in_dram_then_written_to_pmem', rows=lay.height, generated=gen.height, pubchem=pc.height, dram_GB=round(lay.estimated_size()/1e9, 1)); del lay
    del gen, pc
    lay = pl.read_ipc(ipc, memory_map=True); M = lay['mass'].to_numpy(); SM = lay['smiles']; SRC = lay['src'].to_numpy()
    log(stage='layer_memory_mapped_from_pmem', rows=lay.height, file_GB=round(ipc.stat().st_size/1e9, 1))
    qa = argparse.Namespace(v6=a.v7, train=a.train, fpnet_src=a.fpnet_src, groups=a.groups); Qs = Q.query_fps(qa)   # v7 bundle in the V6 slot (same format)
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    rows, rep_q = [], []
    with Pool(a.workers, initializer=Q._winit) as pool:
        for qi, (mid, (key, tsmi, p)) in enumerate(Qs.items()):
            tm = Chem.MolFromSmiles(tsmi)
            if tm is None:
                continue
            Chem.RemoveStereochemistry(tm); tcan = Chem.MolToSmiles(tm, isomericSmiles=False); mass = ExactMolWt(tm)
            lo, hi = np.searchsorted(M, mass*(1-10e-6)), np.searchsorted(M, mass*(1+10e-6)); sm = SM.slice(lo, hi-lo).to_list(); src = SRC[lo:hi]
            present = tcan in set(sm)
            if not sm:
                rep_q.append({'mid': mid, 'window': 0, 'present': False, 'rank': None}); continue
            bits = [x for part in pool.map(Q.onbits, [sm[i:i+2000] for i in range(0, len(sm), 2000)]) for x in part]
            idx = np.concatenate(bits).astype(np.int64) if bits else np.zeros(0, np.int64); offs = np.r_[0, np.cumsum([len(b) for b in bits])[:-1]]; cnt = np.array([len(b) for b in bits], np.float32)
            inter = np.add.reduceat(p[idx], offs) if len(idx) else np.zeros(len(bits)); s = inter/(p.sum()+cnt-inter+1e-6)
            order = np.argsort(-s); rank = int(np.flatnonzero(np.asarray(sm, dtype=object)[order] == tcan)[0])+1 if present else None
            for r_, j in enumerate(order[:a.k]):
                rows.append({'mid': mid, 'rank': r_+1, 'smiles': sm[j], 'src': int(src[j]), 'score': float(s[j]), 'is_truth': sm[j] == tcan})
            rep_q.append({'mid': mid, 'window': len(sm), 'present': present, 'rank': rank, 'present_src': int(src[sm.index(tcan)]) if present else None})
            if qi % 25 == 0:
                log(stage='queries', done=qi+1, of=len(Qs), window=len(sm), present=present, rank=rank)
    pl.DataFrame(rows).write_parquet(out/'topk.parquet'); R = pl.DataFrame(rep_q); R.write_parquet(out/'per_query.parquet')
    n = R.height; pres = R['present'].to_numpy(); rk = R['rank'].to_list()
    rep = {'queries': n, 'truth_present_in_layer': float(pres.mean()),
           'truth_present_generated': float(np.mean([x == 0 for x in R['present_src'].to_list()])), 'truth_present_pubchem': float(np.mean([x == 1 for x in R['present_src'].to_list()])),
           'recall': {K: float(np.mean([r is not None and r <= K for r in rk])) for K in (25, 100, 300, 1000)},
           'window_median': float(R['window'].median()), 'window_p90': float(R['window'].quantile(.9)), 'layer_rows': int(len(M)), 'seconds': round(time.monotonic()-T0),
           'note': 'FRESHDEV + NP-DEV identities held out from generation (L350F); PubChem not held out (truths may be in PubChem as in reality)'}
    (out/'report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **rep)


if __name__ == '__main__':
    main()
