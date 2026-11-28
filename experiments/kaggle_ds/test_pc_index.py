"""Test of D1 (casmi26-pc-index) as the Kaggle notebook would use it (Claude, 28-11).
Per query: select the shards overlapping the +-10 ppm window (MANIFEST mass ranges), read only that window via parquet row-group
pushdown, and score the FULL window with the v7 probability-Tanimoto on the stored Morgan r2/4096 on-bits.
Reports, per set (FRESHDEV 297, NP-DEV 324): truth present, recall@{1,25,150,1000}, MRR@25 over all queries, and the rank the truth
would have under the current production cap (truth must be within the documentation top-30,000 and then the FPNet top-150);
plus wall time per query with 4 threads (Kaggle CPU session). Reference (prefilter, PubChem-only lower bound): FRESHDEV MRR@25
>= 0.308, NP-DEV >= 0.287. Usage: OMP_NUM_THREADS=4 POLARS_MAX_THREADS=4 python3 test_pc_index.py"""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
import numpy as np
import polars as pl
sys.path.insert(0, '/mnt/pmem1/casmi26/src')
import q350_test as Q
assert 'pandas' not in sys.modules


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--d1', type=Path, default=Path('/mnt/pmem1/casmi26/kaggle_ds/casmi26-pc-index'))
    ap.add_argument('--v7', type=Path, default=Path('/home/knight2/casmi26/runs/fpnet_v7/out')); a = ap.parse_args()
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog('rdApp.*')
    man = json.loads((a.d1 / 'MANIFEST.json').read_text())['shards']; shards = sorted(man.items(), key=lambda kv: kv[1]['mass_min'])
    out = {}
    for name, gfiles in (('FRESHDEV', ['groups_eval0.parquet', 'groups_eval1.parquet']), ('NP-DEV', ['groups_npdev.parquet'])):
        qa = __import__('argparse').Namespace(v6=a.v7, train=Path('/home/knight2/casmi26/data/train.parquet'), fpnet_src=Path('/mnt/pmem1/casmi26/src'),
                                              groups=[Path('/mnt/pmem1/casmi26/src') / g for g in gfiles])
        Qs = Q.query_fps(qa); ranks, cap_ranks, wins, times = [], [], [], []
        for mid, (key, tsmi, p) in Qs.items():
            tm = Chem.MolFromSmiles(tsmi)
            if tm is None:
                continue
            Chem.RemoveStereochemistry(tm); tcan = Chem.MolToSmiles(tm, isomericSmiles=False); mass = ExactMolWt(tm)
            lo, hi = mass * (1 - 10e-6), mass * (1 + 10e-6); t0 = time.perf_counter()
            parts = [pl.scan_parquet(a.d1 / f'{n}.parquet').filter((pl.col('mono_mass') >= lo) & (pl.col('mono_mass') <= hi))
                     .select('smiles_rd', 'pop', 'r2_on').collect() for n, m in shards if m['mass_min'] <= hi and m['mass_max'] >= lo]
            w = pl.concat(parts) if parts else pl.DataFrame({'smiles_rd': [], 'pop': [], 'r2_on': []})
            if w.height == 0:
                ranks.append(None); cap_ranks.append(None); wins.append(0); times.append(time.perf_counter() - t0); continue
            on = w['r2_on']; lens = on.list.len().to_numpy().astype(np.int64); idx = on.explode().drop_nulls().to_numpy().astype(np.int64)
            offs = np.r_[0, np.cumsum(lens)[:-1]]; pv = p.astype(np.float32)[idx]
            inter = np.add.reduceat(pv, offs) if len(idx) else np.zeros(len(lens)); inter[lens == 0] = 0.
            s = inter / (p.sum() + lens - inter + 1e-6); order = np.argsort(-s, kind='stable'); times.append(time.perf_counter() - t0)
            sm = w['smiles_rd'].to_numpy(); hit = np.flatnonzero(sm[order] == tcan); wins.append(w.height)
            r = int(hit[0]) + 1 if len(hit) else None; ranks.append(r)
            if r is None:
                cap_ranks.append(None); continue
            ti = order[r - 1]; doc = np.argsort(-w['pop'].to_numpy(), kind='stable')[:30000]   # production cap: documentation top-30,000, then FPNet top-150
            if ti not in set(doc.tolist()):
                cap_ranks.append(None); continue
            sub = doc[np.argsort(-s[doc], kind='stable')][:150]; pos = np.flatnonzero(sub == ti); cap_ranks.append(int(pos[0]) + 1 if len(pos) else None)
        n = len(ranks); rk = np.array([r if r else 10**9 for r in ranks]); ck = np.array([r if r else 10**9 for r in cap_ranks])
        mrr = lambda x: float(np.sum(np.where(x <= 25, 1 / x, 0)) / n)
        out[name] = {'queries': n, 'truth_present': float(np.mean([r is not None for r in ranks])),
                     'recall_full': {K: float(np.mean(rk <= K)) for K in (1, 25, 150, 1000)}, 'mrr25_full_window': mrr(rk),
                     'recall_cap150': {K: float(np.mean(ck <= K)) for K in (1, 25, 150)}, 'mrr25_cap150': mrr(ck),
                     'window_median': float(np.median(wins)), 'window_p90': float(np.percentile(wins, 90)),
                     'sec_per_query_median': float(np.median(times)), 'sec_per_query_p90': float(np.percentile(times, 90)), 'sec_total': float(np.sum(times))}
        print(json.dumps({name: out[name]}), flush=True)
    Path(a.d1.parent / 'test_pc_index.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
