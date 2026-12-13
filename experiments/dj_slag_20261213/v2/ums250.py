#!/usr/bin/env python3
"""dj_slag v2 step 1: the UltraMS U-head score for every candidate of the E5 top 250 (U0, V 00-08, R3DEV). Formulas of ums_channel.py, unchanged.
Also counts how many R3DEV answers the head was trained on. Writes ums_<set>.parquet (molecule_id, cand_key, ums)."""
import hashlib, importlib.util, json, sys, time
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
from pathlib import Path
import numpy as np, polars as pl
K = Path('/media/knight2/claude-data/knight1'); U = K/'casmi26_ultrams'; H = K/'kaggle_input_stage_20261211/casmi26-ultrams-head-20261206'; OUT = Path(__file__).resolve().parent; T0 = time.time()
BPI = '/mnt/pmem1/casmi26/research_ext/decision_20261201/checkout/experiments/kaggle_ds/build_pc_index.py'
TEST = {'U0': K/'testcases15k_20261212/U/U_test.parquet', 'V': K/'testcases15k_20261212/V/V_test.parquet', 'R3DEV': K/'zoo_20261211/inputs_prodpool/dev_test.parquet'}


def log(*a): print(f'[{time.time()-T0:5.0f}s]', *a, flush=True)


def feats(sm):
    sp = importlib.util.spec_from_file_location('build_pc_index', BPI); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); _, _, r2, r3, mc, de, ok = m.feats(sm); return r2, r3, mc, de.astype(np.float32), np.asarray(ok)


def main():
    frames = {s: pl.read_parquet(OUT/f'frame250_{s}.parquet', columns=['molecule_id', 'cand_key', 'cand_smiles', 'label']) for s in TEST}
    sm = sorted({x for d in frames.values() for x in d['cand_smiles'].to_list()}); pos = {x: i for i, x in enumerate(sm)}
    with ProcessPoolExecutor(48, mp_context=mp.get_context('spawn')) as ex: F = [np.concatenate(x) for x in zip(*ex.map(feats, [sm[i:i+500] for i in range(0, len(sm), 500)]))]
    log('molecule features', len(sm), 'readable', int(F[4].sum()))
    import torch; sys.path[:0] = [str(U), str(U/'src')]; import ums_channel as C; from ums_head_model import make_uhead
    cfg = json.loads((H/'head_config.json').read_text()); assert C.sha(H/'uhead.pt') == cfg['uhead_sha256']
    class ResBlock(torch.nn.Module):   # the block of ums_channel.py
        def __init__(self, d, dropout=0.15): super().__init__(); self.net = torch.nn.Sequential(torch.nn.LayerNorm(d), torch.nn.Linear(d, d), torch.nn.GELU(), torch.nn.Dropout(dropout), torch.nn.Linear(d, d), torch.nn.Dropout(dropout))
        def forward(self, x): return x + self.net(x)
    head = make_uhead(cfg['meta_dim'], cfg['mol_dim'], cfg['nbits_fp'], ResBlock); head.load_state_dict(torch.load(H/'uhead.pt', map_location='cpu', weights_only=True)); head.eval().cuda()
    torch.backends.cuda.matmul.allow_tf32 = False; ums = C.load_ultrams(U/'kaggle_ultrams'); col = ums.batch_converter(); ums.cuda(); log('models ready')
    with torch.inference_mode():
        Z = np.concatenate([head.encode_mol(torch.from_numpy(np.c_[np.unpackbits(F[0][i:i+4096], axis=1)[:, :4096], np.unpackbits(F[1][i:i+4096], axis=1)[:, :2048], np.unpackbits(F[2][i:i+4096], axis=1)[:, :167], F[3][i:i+4096]].astype(np.float32)).cuda()).cpu().numpy() for i in range(0, len(sm), 4096)])
        for s, d in frames.items():
            ids = d['molecule_id'].unique().to_list(); tmp = OUT/f'_ums_test_{s}.parquet'; pl.read_parquet(TEST[s]).filter(pl.col('molecule_id').is_in(ids)).write_parquet(tmp)
            mids, spectra, META, npk, ok = C.read_test(tmp, cfg['adducts']); tmp.unlink(); Q = np.zeros((len(spectra), 512), np.float32); ix = np.flatnonzero(ok)
            for k in range(0, len(ix), 32):
                ii = ix[k:k+32]; b = col([{'mz': spectra[i][0], 'intensity': spectra[i][1], 'precursor_mz': float(spectra[i][2])} for i in ii]); e = ums(b['peaks'].cuda(), b['attention_mask'].cuda(), b['precursor_mz'].cuda()); Q[ii] = head.encode_uspec(e, torch.from_numpy(META[ii]).cuda()).cpu().numpy()
            by = {}; [by.setdefault(m, []).append(j) for j, m in enumerate(mids) if ok[j]]; m = d['molecule_id'].to_numpy(); st = np.r_[0, np.flatnonzero(m[1:] != m[:-1])+1, len(m)]; row = np.array([pos[x] for x in d['cand_smiles'].to_list()]); v = np.full(len(m), np.nan)
            for a, b in zip(st[:-1], st[1:]):
                js = by.get(m[a])
                if js: w = np.log1p(np.maximum(npk[js], 1.)); w = w/w.sum(); g = F[4][row[a:b]].astype(bool); v[a:b][g] = (Z[row[a:b]]@(w@Q[js]))[g]
            d.select('molecule_id', 'cand_key').with_columns(pl.Series('ums', v)).write_parquet(OUT/f'ums_{s}.parquet'); log(s, 'molecules', len(ids), 'spectra', len(mids), 'embedded', int(ok.sum()), 'rows with a score', int(np.isfinite(v).sum()), 'of', len(v))
    h = lambda k: int.from_bytes(hashlib.sha256((k+'fpval').encode()).digest()[:8], 'big') % 100; ex = set(pl.read_parquet(K/'experimenten_20261212/rainbow/uitsluit.parquet')['inchikey14'].to_list()); tr = set(pl.read_parquet(K/'casmi26_fgn/data/train.parquet', columns=['inchikey14'])['inchikey14'].unique().to_list())
    for s, d in frames.items(): t = d.filter(pl.col('label') == 1)['cand_key'].to_list(); log(s, 'answers in the list', len(t), 'in train', sum(k in tr for k in t), 'seen by the U-head', sum(k in tr and k not in ex and h(k) >= 3 for k in t))
    log('klaar')


if __name__ == '__main__': main()
