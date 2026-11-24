"""T1-cc (pre-registered 24-11 18:21 UTC, AUDIT): chance-corrected forward score, mechanism check on the saved T1-v2 model.
CPU, no training, no pandas. S_cc(G|x) = S(G|x) - mean_{x' in N} S(G|x'), N = first spectra of <= 8 other same-formula identities
(train or eval) excluding the truth and its decoys (swap: both members). Instrument tokens are recovered on TRAIN spectra only,
because T1 hashed instrument strings with the per-process Python hash(). Attribution: Claude (Opus 5.5), 24-11.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
from multiprocessing import Pool
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import rdFingerprintGenerator
from t1_fragments import channels
from t1_model import T1, to_tensors, peak_match, EPS
from train_t1_v2 import ce_value, load_fpnet, fpnet_scores, MH

RDLogger.DisableLog('rdApp.*')


def _ch(s):
    try:
        return s, channels(s)
    except Exception:
        return s, None


def ce_tok(ce):
    c = ce_value(ce)
    return 40 + min(int(c // 10), 20) if np.isfinite(c) else 61


def main():
    ap = argparse.ArgumentParser()
    for n in ('train', 'fpnet', 't1', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--workers', type=int, default=4); ap.add_argument('--pool', type=int, default=8); ap.add_argument('--calib', type=int, default=60)
    ap.add_argument('--budget', type=float, default=30000)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic(); torch.set_num_threads(a.workers)
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    cols = ['inchikey14', 'normalized_smiles', 'molecular_formula', 'adduct', 'instrument_type', 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']
    sch = pl.read_parquet_schema(a.train); cols = [c for c in cols if c in sch]
    df = pl.read_parquet(a.train, columns=cols).filter(pl.col('adduct') == MH)
    if 'instrument_type' not in df.columns:
        df = df.with_columns(pl.lit('unknown').alias('instrument_type'))
    if 'collision_energy_ev' not in df.columns:
        df = df.with_columns(pl.lit(None, pl.Float64).alias('collision_energy_ev'))
    df = df.with_columns(pl.col('instrument_type').cast(pl.String).fill_null('unknown'))
    excl = set(json.loads((a.fpnet/'fpnet_excluded_identities.json').read_text()))
    first = lambda d: d.sort('inchikey14', maintain_order=True).group_by('inchikey14', maintain_order=True).head(1)
    ev1 = first(df.filter(pl.col('inchikey14').is_in(list(excl)))); tr1 = first(df.filter(~pl.col('inchikey14').is_in(list(excl))))
    rows = {r['inchikey14']: r for r in ev1.iter_rows(named=True)}; trows = {r['inchikey14']: r for r in tr1.iter_rows(named=True)}
    by_f, ev_by_f = {}, {}
    for k, r in sorted(trows.items()):
        by_f.setdefault(r['molecular_formula'], []).append(k)
    for k, r in sorted(rows.items()):
        ev_by_f.setdefault(r['molecular_formula'], []).append(k)
    allrow = {**trows, **rows}
    log(stage='data', eval_identities=len(rows), train_identities=len(trows), instruments=sorted(df['instrument_type'].unique().to_list())[:20])

    # pairs: truth vs <= 5 same-formula TRAIN structures; null pool excludes truth and its decoys
    pairs, swaps = [], []
    for k, r in sorted(rows.items()):
        f = r['molecular_formula']; dec = [d for d in by_f.get(f, []) if allrow[d]['normalized_smiles'] != r['normalized_smiles']][:5]
        if not dec:
            continue
        ex = {k, *dec}; pool = [x for x in sorted(set(by_f.get(f, [])) | set(ev_by_f.get(f, []))) if x not in ex][:a.pool]
        pairs.append((k, dec, pool))
    for f, ks in ev_by_f.items():
        for i in range(len(ks)):
            for j in range(i+1, min(len(ks), i+4)):
                A_, B_ = ks[i], ks[j]; pool = [x for x in sorted(set(by_f.get(f, [])) | set(ks)) if x not in (A_, B_)][:a.pool]
                swaps.append((A_, B_, pool))
    cand_keys = {x for k, dec, _ in pairs for x in [k, *dec]} | {x for A_, B_, _ in swaps for x in (A_, B_)}
    spec_keys = {k for k, _, _ in pairs} | {x for A_, B_, pool in swaps for x in (A_, B_, *pool)} | {x for _, _, pool in pairs for x in pool}
    need = {allrow[x]['normalized_smiles'] for x in cand_keys}
    # instrument recovery calibration rows (TRAIN only, outside every pair, decoy and pool used in the evaluation)
    used = cand_keys | spec_keys
    calib = {}
    for k, r in sorted(trows.items()):
        if k in used:
            continue
        L = calib.setdefault(r['instrument_type'], [])
        if len(L) < a.calib:
            L.append(r)
    insts = sorted({allrow[x]['instrument_type'] for x in spec_keys})
    need |= {r['normalized_smiles'] for i in insts for r in calib.get(i, [])}
    log(stage='plan', pairs=len(pairs), swaps=len(swaps), structures=len(need), instruments_needed=insts, calib={i: len(calib.get(i, [])) for i in insts})
    with Pool(a.workers) as p_:
        CH = dict(p_.map(_ch, sorted(need), chunksize=50))
    log(stage='channels', ok=sum(v is not None for v in CH.values()), of=len(CH))

    model = T1(); model.load_state_dict(torch.load(a.t1/'t1_model.pt', map_location='cpu', weights_only=True)); model.eval()
    TT, LQ = {}, {}

    def S(smi, row, inst_idx):
        ch = CH.get(smi)
        if ch is None:
            return None
        pk = peak_match(ch, row['ms2_mzs'] or [], row['ms2_normalized_intensities'] or [], float(row['precursor_mz']))
        if pk is None:
            return None
        tok = (int(inst_idx), ce_tok(row['collision_energy_ev'])); key = (smi, tok)
        if key not in LQ:
            if smi not in TT:
                TT[smi] = to_tensors(ch)
            with torch.no_grad():
                LQ[key] = model.logq(TT[smi], torch.tensor(tok)).reshape(-1)
            if len(LQ) > 60000:
                LQ.clear()
        q = LQ[key].exp(); P = pk['y'].shape[0]
        qt = torch.zeros(P).index_add_(0, pk['pidx'], q[pk['cidx']]) if len(pk['pidx']) else torch.zeros(P)
        return float((pk['y']*torch.log(qt+EPS)).sum())

    # 1. instrument-row recovery on TRAIN spectra
    imap, irep = {}, {}
    for inst in insts:
        cal = calib.get(inst, [])
        if not cal:
            imap[inst] = 0; irep[inst] = {'calib': 0}; continue
        means = []
        for idx in range(40):
            v = [S(r['normalized_smiles'], r, idx) for r in cal]; v = [x for x in v if x is not None]
            means.append(float(np.mean(v)) if v else -1e9)
        o = np.argsort(means)[::-1]; imap[inst] = int(o[0])
        irep[inst] = {'calib': len(cal), 'row': int(o[0]), 'best': means[o[0]], 'second': means[o[1]], 'median': float(np.median(means)), 'margin': means[o[0]]-means[o[1]]}
        log(stage='instrument_recovered', inst=inst, **irep[inst]); LQ.clear()

    def scores(smi, row, pool_rows):
        s = S(smi, row, imap[row['instrument_type']])
        nb = [S(smi, pr, imap[pr['instrument_type']]) for pr in pool_rows]; nb = [x for x in nb if x is not None]
        return s, (s - float(np.mean(nb)) if s is not None and len(nb) >= 2 else None)

    # 2. pairs (truth vs train decoys under the truth spectrum)
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    trfps = [gen.GetFingerprint(m) for m in (Chem.MolFromSmiles(s) for s in sorted({r['normalized_smiles'] for r in trows.values()})) if m is not None]
    fpm = load_fpnet(a.fpnet, 'cpu'); res = []
    for n_, (k, dec, pool) in enumerate(pairs):
        if time.monotonic()-t0 > a.budget*0.75:
            log(stage='pair_budget_stop', at=n_); break
        r = rows[k]; prs = [allrow[x] for x in pool]
        st, stc = scores(r['normalized_smiles'], r, prs)
        if st is None or stc is None:
            continue
        m = Chem.MolFromSmiles(r['normalized_smiles']); nn = max(DataStructs.BulkTanimotoSimilarity(gen.GetFingerprint(m), trfps)) if m is not None else 1.
        fpt = fpnet_scores(fpm, r, [r['normalized_smiles']]+[allrow[d]['normalized_smiles'] for d in dec], 'cpu')
        for j, d in enumerate(dec):
            sd, sdc = scores(allrow[d]['normalized_smiles'], r, prs)
            if sd is None or sdc is None:
                continue
            res.append({'key': k, 'raw': st > sd, 'cc': stc > sdc, 'fp': None if fpt is None else fpt[0] > fpt[j+1], 'nn': nn})
        if n_ % 100 == 0:
            log(stage='pairs', done=n_, of=len(pairs), rows=len(res))
    assert res, 'no evaluable pairs'
    R = pl.DataFrame(res)
    ident = R.group_by('key').agg(pl.col('raw').cast(pl.Float64).mean(), pl.col('cc').cast(pl.Float64).mean(), pl.col('fp').cast(pl.Float64).mean(), pl.col('nn').first())
    acc = lambda d, c: float(d[c].mean()) if d.height else None
    dis = ident.filter(pl.col('nn') < .7)
    # 3. swap consistency on the same swap pairs for both scores
    sw = []
    for n_, (A_, B_, pool) in enumerate(swaps):
        if time.monotonic()-t0 > a.budget*0.95:
            log(stage='swap_budget_stop', at=n_); break
        rA, rB = rows[A_], rows[B_]; prs = [allrow[x] for x in pool]; sA, sB = rA['normalized_smiles'], rB['normalized_smiles']
        aa, ab, ba, bb = scores(sA, rA, prs), scores(sB, rA, prs), scores(sA, rB, prs), scores(sB, rB, prs)
        if any(x[0] is None or x[1] is None for x in (aa, ab, ba, bb)):
            continue
        sw.append({'raw': float(aa[0] > ab[0] and bb[0] > ba[0]), 'cc': float(aa[1] > ab[1] and bb[1] > ba[1])})
    W = pl.DataFrame(sw) if sw else pl.DataFrame({'raw': [], 'cc': []})
    rep = {'pairs': R.height, 'identities': ident.height, 'pair_acc_raw': acc(ident, 'raw'), 'pair_acc_cc': acc(ident, 'cc'), 'pair_acc_fpnet_v4': acc(ident, 'fp'),
           'disjoint_lt07': {'identities': dis.height, 'raw': acc(dis, 'raw'), 'cc': acc(dis, 'cc'), 'fpnet_v4': acc(dis, 'fp')},
           'swap_pairs': W.height, 'swap_raw': acc(W, 'raw'), 'swap_cc': acc(W, 'cc'), 'instrument_recovery': irep, 'pool_size': a.pool}
    ok = rep['swap_cc'] is not None and rep['pair_acc_cc'] is not None
    rep['rule'] = {'adopt_cc': bool(ok and rep['swap_cc'] >= .60 and rep['swap_cc']-rep['swap_raw'] >= .03 and rep['pair_acc_cc'] >= rep['pair_acc_raw']-.01),
                   'definition': 'swap_cc >= 0.60 and swap_cc - swap_raw >= 0.03 and pair_acc_cc >= pair_acc_raw - 0.01 (same pairs)'}
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'t1_cc_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **{k: v for k, v in rep.items() if k != 'instrument_recovery'})


if __name__ == '__main__':
    sys.exit(main())
