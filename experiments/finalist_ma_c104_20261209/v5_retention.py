"""V5: truth retention of the PubChem channel per cap, held-out (Claude, 9 December 2026). node2, CPU, no pandas.

Question: how many truths does Safe's exact PubChem selection keep at K2 = 300 (Safe v3 / MA-C104) and at larger K, with and
without the pop-0 quota change and the shifted mass window, on labelled identities whose FPNet never saw them.

Population: the R3 cohorts (R3TRAIN + R3DEV), one row per query identity (mid). The FPNet is the panel FPNet of the R3 run
(casmi26-fpnet-foldsafe-v5): every R3 identity is in its exclusion list (asserted here, as in harness_t9). The PubChem layer is
the R3 run's own layer. Mass = pipeline_mass from view_truths_v2 (the driver's mass rule).

Selection rules (scores within the window; unparsable SMILES get fp = -1):
* safe:  s = z(fp) + 0.1 * z(pop); pop-0 quota q = min(Q, #pop<=0) best by s among pop<=0; plus the top (K - q) by s overall.
         Q = 75 (Safe v3 / MA-C104) or max(75, K // 4) (Uncap, batch 3 A3).
* panel: the R3 harness rule (FP-only top 500 union top 300 by z(fp) + 0.3 * raw pop). Parity check against view_truths_v2:
         every view whose truth came through the panel's PubChem channel must be selected by this rule.
Windows: w10 = |m - M| <= max(0.003, M * 10 ppm) (production); shift = (m - M) / M in [-5.5, +1.5] ppm (session 2, visible timsTOF).

Usage: python3 v5_retention.py --view-truths VT.parquet --out DIR [--workers 48]
"""
import argparse, hashlib, json, sys, time
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import polars as pl
import pyarrow.parquet as pq

R3 = Path('/mnt/pmem1/casmi26/runs/r3')
SRC = R3/'src'; FPNET = R3/'data/casmi26-fpnet-foldsafe-v5/fpnet'; LAYER = R3/'data/casmi26-own-pubchem/out'
TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
KS = [150, 300, 600, 1000, 1500, 3000, 10**9]
POP0 = __import__('os').environ.get('V5_POP0') == '1'   # round 3: novel-truth simulation columns r_p0_* (v5_variants.py --pop0)
T0 = time.monotonic()


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0, 1), **k}), flush=True)


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def fpnet_probs(groups, workers_threads):
    """Mean FPNet-v5 MLP probability vector per mid, from the mid's train spectra (harness_t9.fp_probs, mlp only)."""
    import torch
    sys.path.insert(0, str(SRC))
    from fpnet_train import MLP, peaks_of, NPEAK
    cfg = json.loads((FPNET/'fpnet_config.json').read_text()); ad_index = {x: i for i, x in enumerate(cfg['adducts'])}
    mdl = MLP(cfg['meta_dim'], **(cfg.get('arch') or {}).get('mlp', {}))
    mdl.load_state_dict(torch.load(FPNET/'fpnet_mlp.pt', map_location='cpu', weights_only=True)); mdl.eval(); torch.set_num_threads(workers_threads)
    excluded = set(json.loads((FPNET/'fpnet_excluded_identities.json').read_text()))
    leaked = [g for g in groups['key'].to_list() if g not in excluded]
    assert not leaked, f'FPNet v5 trained on {len(leaked)} of these identities'
    need = np.asarray(sorted({r for rows in groups['rows'].to_list() for r in rows}), np.int64)
    spec, offset = {}, 0
    cols = ['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'adduct', 'ionization_mode', 'collision_energy_ev']
    for batch in pq.ParquetFile(TRAIN).iter_batches(batch_size=8192, columns=cols):
        n = len(batch); lo, hi = np.searchsorted(need, offset), np.searchsorted(need, offset+n)
        if hi > lo:
            b = batch.take(need[lo:hi]-offset).to_pylist()
            for rid, r in zip(need[lo:hi], b):
                spec[int(rid)] = r
        offset += n
    out = {}
    for mid, rows in zip(groups['mid'].to_list(), groups['rows'].to_list()):
        S = [spec[r] for r in rows]
        M = np.zeros((len(S), NPEAK), np.float32); V = np.zeros_like(M); P = np.zeros(len(S), np.float32); MT = np.zeros((len(S), cfg['meta_dim']), np.float32)
        for i, s in enumerate(S):
            pm, pv = peaks_of(s['ms2_mzs'] or [], s['ms2_normalized_intensities'] or [], s['precursor_mz']); M[i, :len(pm)] = pm; V[i, :len(pv)] = pv
            P[i] = s['precursor_mz']; ce = s.get('collision_energy_ev'); ce = [x for x in ce if x is not None] if isinstance(ce, list) else ce   # list column: mean, as harness_t9 l.92
            ce = (float(np.mean(ce)) if len(ce) else None) if isinstance(ce, list) else ce; ce = float(ce) if ce is not None and np.isfinite(ce) else np.nan
            MT[i, :4] = [P[i]/1000., 1. if str(s['ionization_mode']).lower() == 'positive' else -1., 0. if np.isnan(ce) else ce/100., float(np.isnan(ce))]
            MT[i, 4+ad_index.get(s['adduct'], len(cfg['adducts']))] = 1.
        keep = V.max(1) > 0
        if keep.any():
            with torch.no_grad():
                out[mid] = torch.sigmoid(mdl(*(torch.from_numpy(x[keep]) for x in (M, V, MT, P)))).mean(0).numpy().astype(np.float64)
    return out


def ranks(s, t_idx, popv):
    """(rank overall, rank among pop<=0 or 0, #pop<=0) of the best truth row under score s (ties: lower index first)."""
    best = None
    for t in t_idx:
        r = int(np.sum(s > s[t]) + np.sum((s == s[t]) & (np.arange(len(s)) < t))) + 1
        if best is None or r < best[0]:
            best = (r, t)
    r, t = best; c3 = popv <= 0
    rc3 = int(np.sum(c3 & (s > s[t])) + np.sum(c3 & (s == s[t]) & (np.arange(len(s)) < t))) + 1 if c3[t] else 0
    return r, rc3, int(c3.sum())


def zs(x):
    return (x - x.mean()) / (x.std() + 1e-9)


def variants(fpc, popv):
    """Selection-score variants (round 2, 09-12): raw-pop z (Safe = z01), log-pop z, pop-only, rank sum."""
    zf, zp, zl = zs(fpc), zs(popv), zs(np.log1p(np.maximum(popv, 0.)))
    out = {f'z{int(w*100):03d}': zf + w*zp for w in (0.1, 0.3, 0.5, 1.0)}
    out |= {f'l{int(w*100):03d}': zf + w*zl for w in (0.1, 0.2, 0.3, 0.5, 1.0, 2.0)}
    out['pop'] = zl + 1e-3*zf
    rf = np.argsort(np.argsort(-fpc, kind='stable'), kind='stable'); rp = np.argsort(np.argsort(-popv, kind='stable'), kind='stable')
    out['rk'] = -(rf + rp).astype(np.float64)
    return out


def work(arg):
    chunk, dump = arg
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*')
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    shards, bits, res, dumps = {}, {}, [], []
    for mid, keys, mass, pr in chunk:
        tol = max(.003, mass*10e-6); frames = []
        for lo in sorted({int((mass-tol)//50*50), int((mass+tol)//50*50)}):
            if lo not in shards:
                f = LAYER/f'pubchem_own_{lo:04d}.parquet'
                if len(shards) >= 3:
                    shards.pop(next(iter(shards)))
                shards[lo] = pl.read_parquet(f, columns=['ik14', 'mono_mass', 'pop', 'smiles']) if f.exists() else None
            if shards[lo] is not None:
                frames.append(shards[lo].filter((pl.col('mono_mass')-mass).abs() <= tol))
        row = {'mid': mid, 'mass': mass, 'n_w10': 0, 'n_shift': 0, 'truth_in_w10': False, 'truth_in_shift': False}
        w = pl.concat(frames) if frames else None
        if w is None or not w.height or pr is None:
            res.append(row); continue
        smi = w['smiles'].to_list(); fp = np.full(w.height, -1.); psum = float(pr.sum())
        for i, s in enumerate(smi):
            on = bits.get(s)
            if on is None:
                m = Chem.MolFromSmiles(s or '')
                on = np.asarray(list(gen.GetFingerprint(m).GetOnBits()), np.int64) if m is not None else np.zeros(0, np.int64)
                bits[s] = on
                if len(bits) > 400000:
                    bits.clear()
            if len(on):
                inter = float(pr[on].sum()); fp[i] = inter/(psum+len(on)-inter+1e-6)
        popv = w['pop'].fill_null(0.).to_numpy().astype(np.float64); ppm = (w['mono_mass'].to_numpy()-mass)/mass*1e6
        if dump:   # per window row: FP-only rank (= harness pc_rank), Safe-rule rank, pop-0 rank (dilution join, round 3)
            s_all = zs(np.where(fp < 0, -1., fp)) + 0.1*zs(popv); n_ = len(fp)
            rf = np.empty(n_, np.int64); rf[np.argsort(-fp, kind='stable')] = np.arange(1, n_+1)
            rs = np.empty(n_, np.int64); rs[np.argsort(-s_all, kind='stable')] = np.arange(1, n_+1)
            c3 = np.flatnonzero(popv <= 0); rc = np.zeros(n_, np.int64); rc[c3[np.argsort(-s_all[c3], kind='stable')]] = np.arange(1, len(c3)+1)
            dumps.append(pl.DataFrame({'mid': [mid]*n_, 'fp_rank': rf, 'safe_rank': rs, 'c3_rank': rc, 'n_c3': [len(c3)]*n_, 'pop': popv, 'ik14': w['ik14']}))
        if dump and dump.startswith('only|'):
            res.append(row); continue
        is_t = np.isin(np.asarray(w['ik14'].to_list(), dtype=object), list(keys))
        row['n_w10'] = int(w.height); row['n_shift'] = int(((ppm >= -5.5) & (ppm <= 1.5)).sum())
        row['n_c3_w10'] = int((popv <= 0).sum())
        if is_t.any():
            t_idx = np.flatnonzero(is_t); row['truth_in_w10'] = True
            row['truth_ppm'] = float(ppm[t_idx[0]]); row['truth_pop'] = float(popv[t_idx[0]])
            row['fp_rank'] = ranks(fp, t_idx, popv)[0]
            s_safe = zs(np.where(fp < 0, -1., fp)) + 0.1*zs(popv)
            row['r_w10'], row['rc3_w10'], row['nc3_w10'] = ranks(s_safe, t_idx, popv)
            s_pan = zs(fp) + 0.3*popv
            row['panel_sel'] = bool(ranks(fp, t_idx, popv)[0] <= 500 or ranks(s_pan, t_idx, popv)[0] <= 300)
            for vn, sv in variants(np.where(fp < 0, -1., fp), popv).items():
                row[f'r_{vn}'], row[f'rc3_{vn}'], _ = ranks(sv, t_idx, popv)
            if POP0:   # round 3: what if this truth were novel (pop 0)? Same window, truth rows' pop set to 0, all scores recomputed.
                pz = popv.copy(); pz[t_idx] = 0.
                row['r_p0_w10'], row['rc3_p0_w10'], row['nc3_p0'] = ranks(zs(np.where(fp < 0, -1., fp)) + 0.1*zs(pz), t_idx, pz)
                for vn, sv in variants(np.where(fp < 0, -1., fp), pz).items():
                    row[f'r_p0_{vn}'], row[f'rc3_p0_{vn}'], _ = ranks(sv, t_idx, pz)
            sh = (ppm >= -5.5) & (ppm <= 1.5)
            if (is_t & sh).any():
                idx = np.flatnonzero(sh); t2 = np.flatnonzero(is_t[idx]); row['truth_in_shift'] = True
                s2 = zs(np.where(fp[idx] < 0, -1., fp[idx])) + 0.1*zs(popv[idx])
                row['r_shift'], row['rc3_shift'], row['nc3_shift'] = ranks(s2, t2, popv[idx])
        res.append(row)
    if dump and dumps:
        pl.concat(dumps).write_parquet(Path(dump.split('|')[-1])/f'rows_{hashlib.sha1(chunk[0][0].encode()).hexdigest()[:12]}.parquet')
    return res


def selected(r, rc3, nc3, K, Q):
    if r is None:
        return False
    q = min(Q, nc3)
    return bool(r <= max(K - q, 0) or (rc3 and rc3 <= q))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--view-truths', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=48); ap.add_argument('--limit', type=int, default=0, help='smoke test: first N mids')
    ap.add_argument('--dump-rows', action='store_true', help='round 3: write per-window-row ranks to OUT/rows and skip the truth/variant work'); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    vt = pl.read_parquet(a.view_truths)
    groups = pl.concat([pl.read_parquet(f) for f in sorted((R3/'panels').glob('p0*/groups_train*.parquet'))]).unique('mid', keep='first')
    mids = vt.filter(pl.col('file').str.starts_with('r3_')).group_by('mid').agg(pl.col('key').first(), pl.col('truth_metric_key').first(), pl.col('pipeline_mass').first())
    groups = groups.join(mids, on='mid', how='inner').filter(pl.col('pipeline_mass').is_not_null()).sort('mid')
    if a.limit:
        groups = groups.head(a.limit)
    log(stage='inputs', mids=groups.height, view_truths_sha256=sha(a.view_truths), fpnet_mlp_sha256=sha(FPNET/'fpnet_mlp.pt'))
    probs = fpnet_probs(groups, 16); log(stage='fpnet', mids_with_probs=len(probs))
    items = sorted(((m, {k, tk}, float(ms), probs.get(m)) for m, k, tk, ms in groups.select('mid', 'key', 'truth_metric_key', 'pipeline_mass').iter_rows()), key=lambda x: x[2])
    n = max(1, len(items)//(a.workers*4)); chunks = [items[i:i+n] for i in range(0, len(items), n)]
    rows = []
    with get_context('spawn').Pool(a.workers) as pool:   # spawn: polars and torch thread pools are not fork-safe (fork deadlocked)
        dump = None
        if a.dump_rows:
            (a.out/'rows').mkdir(exist_ok=True); dump = 'only|' + str(a.out/'rows')
        for i, r in enumerate(pool.imap_unordered(work, [(c, dump) for c in chunks]), 1):
            rows.extend(r)
            if i % 20 == 0:
                log(stage='windows', chunks=i, of=len(chunks))
    per = pl.from_dicts(rows, infer_schema_length=None); per.write_parquet(a.out/'v5_per_mid.parquet')
    if a.dump_rows:
        log(stage='done_rows', files=len(list((a.out/'rows').glob('*.parquet')))); return

    # Views: join, then retention per rule.
    v = vt.join(per, on='mid', how='inner').with_columns((pl.col('ppm_abs_max') <= 10).alias('hr'),
                                                         pl.col('truth_channel').is_in(['catalogue', 'expansion']).fill_null(False).alias('other'))
    recs = v.select('mid', 'cls', 'hr', 'other', 'in_pool', 'truth_channel', 'truth_in_w10', 'truth_in_shift', 'panel_sel',
                    'r_w10', 'rc3_w10', 'nc3_w10', 'r_shift', 'rc3_shift', 'nc3_shift', 'n_w10', 'n_shift').to_dicts()
    rules = {f'w10_K{K}_q75': ('w10', K, lambda K: 75) for K in KS} | {f'w10_K{K}_qK4': ('w10', K, lambda K: max(75, K//4)) for K in KS} \
        | {f'shift_K{K}_q75': ('shift', K, lambda K: 75) for K in KS} | {f'shift_K{K}_qK4': ('shift', K, lambda K: max(75, K//4)) for K in KS}
    summ = {}
    for name, (win, K, qf) in rules.items():
        for r in recs:
            sel = selected(r.get(f'r_{win}'), r.get(f'rc3_{win}') or 0, r.get(f'nc3_{win}') or 0, K, qf(K)) if r.get(f'truth_in_{win}') else False
            r[name] = bool(r['other'] or sel)
    for cohort, flt in (('all', lambda r: True), ('hr', lambda r: r['hr']), ('class3', lambda r: r['cls'] == 'class3'),
                        ('class3_hr', lambda r: r['cls'] == 'class3' and r['hr'])):
        R = [r for r in recs if flt(r)]
        summ[cohort] = {'views': len(R), 'panel_in_pool': sum(bool(r['in_pool']) for r in R),
                        'truth_in_w10': sum(bool(r['truth_in_w10']) for r in R), 'truth_in_shift': sum(bool(r['truth_in_shift']) for r in R),
                        'recall': {name: sum(r[name] for r in R) for name in rules}}
    pc = [r for r in recs if r['truth_channel'] == 'pubchem']
    parity = {'panel_pubchem_views': len(pc), 'reproduced_by_panel_rule': sum(bool(r['panel_sel']) for r in pc)}
    win = per.filter(pl.col('n_w10') > 0)
    windows = {'mids': per.height, 'w10_median': float(win['n_w10'].median()), 'w10_p95': float(win['n_w10'].quantile(.95)), 'w10_max': int(win['n_w10'].max()),
               'w10_over_30k': int((win['n_w10'] > 30000).sum()), 'shift_median': float(win['n_shift'].median()), 'shift_max': int(win['n_shift'].max())}
    rep = {'parity': parity, 'windows': windows, 'summary': summ, 'seconds': round(time.monotonic()-T0, 1)}
    (a.out/'v5_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', parity=parity, windows=windows)


if __name__ == '__main__':
    main()
