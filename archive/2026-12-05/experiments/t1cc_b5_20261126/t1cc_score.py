"""T1-cc B5 scoring (Claude, 26-11; AUDIT 'T1-cc B5 test' + 'panels' amendment). CPU or GPU, no pandas, no labels used for selection.

For each panel query (mid / gid) the top-K candidates by the label-free FPNet ensemble score (fp_ens, else fp_mlp) are scored with both
T1-v3 fold models (fold-safe: every panel identity lies inside the v5 exclusions, asserted against t1v3_train_keys.json):
  S_raw(c, q) = mean over folds and over the query's positive-mode [M+H]+ spectra of S(c, spectrum)
  S_cc(c, q)  = S_raw(c, q) - mean over r in R(c) of S(c, r),
  R(c) = up to POOL positive-mode [M+H]+ train spectra (one per identity) with c's molecular formula, from identities outside the panel cohort
         and different from c and from the query identity, ordered by sha256(ik14 + 'cc' + row) ; |R(c)| < 2 -> S_cc undefined.
Output: t1cc_scores.parquet (gid, mid, cand_key, s_raw, s_cc, n_q, n_pool) and timing.json (seconds per scored candidate, for the 9-hour budget).
"""
from __future__ import annotations
import argparse, hashlib, json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
import torch
from rdkit import Chem, RDLogger
from rdkit.Chem.rdMolDescriptors import CalcMolFormula
from t1_fragments import channels
from t1v3_model import T1B, compact, match_peaks, collate, inst_token, ce_token

RDLogger.DisableLog('rdApp.*'); MH = '[M+H]+'


def _ch(s):
    try:
        c = channels(s)
        return s, (compact(c) if c is not None else None)
    except Exception:
        return s, None


def formula(s):
    m = Chem.MolFromSmiles(s or '')
    if m is None:
        return None
    Chem.RemoveStereochemistry(m)
    return CalcMolFormula(m)


def main():
    ap = argparse.ArgumentParser()
    for n in ('train', 't1', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--panels', type=Path, action='append', required=True)
    ap.add_argument('--k', type=int, default=50); ap.add_argument('--pool', type=int, default=4); ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--batch', type=int, default=96)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'; torch.set_num_threads(a.workers)

    files = sorted(f for d in a.panels for f in d.rglob('panels/*.parquet'))
    gfiles = sorted(f for d in a.panels for f in d.rglob('groups_*.parquet'))
    assert files and gfiles, (len(files), len(gfiles))
    want = ['mid', 'key', 'cand_key', 'cand_smiles', 'cls', 'cond'] + [c for c in ('fp_ens', 'fp_mlp') if c in pl.read_parquet_schema(files[0])]
    P = pl.concat([pl.read_parquet(f, columns=want) for f in files]).filter(pl.col('cond') == 'clean')
    score_col = 'fp_ens' if 'fp_ens' in P.columns else 'fp_mlp'
    # candidate set per query (mid): union over class views of the top-K by the label-free FPNet score
    top = (P.sort(score_col, descending=True).group_by(['mid', 'cls'], maintain_order=True).head(a.k)
           .select(['mid', 'key', 'cand_key', 'cand_smiles']).unique(['mid', 'cand_key']))
    G = pl.concat([pl.read_parquet(f) for f in gfiles]).unique('mid')
    cohort = set(G['key'].to_list())
    trk = set(json.loads((a.t1/'t1v3_train_keys.json').read_text()))
    assert not (cohort & trk), f'{len(cohort & trk)} panel identities were in the T1-v3 training set'
    log(stage='candidates', queries=top['mid'].n_unique(), pairs=top.height, cohort=len(cohort))

    sch = pl.read_parquet_schema(a.train)
    cols = ['inchikey14', 'adduct', 'ionization_mode', 'instrument_type', 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'molecular_formula']
    cols = [c for c in cols if c in sch]
    meta = pl.scan_parquet(a.train).with_row_index('rid').select(['rid'] + cols)
    qrows = sorted({int(r) for rs in G['rows'].to_list() for r in rs})
    Q = meta.filter(pl.col('rid').is_in(qrows)).collect()
    Q = Q.filter((pl.col('adduct') == MH) & (pl.col('ionization_mode').cast(pl.String).str.to_lowercase() == 'positive'))
    qby = {int(r['rid']): r for r in Q.iter_rows(named=True)}
    smiles = sorted(set(top['cand_smiles'].drop_nulls().to_list()))
    t1 = time.monotonic()
    with Pool(a.workers) as p:
        REC = {s: c for s, c in p.map(_ch, smiles, chunksize=8) if c is not None}
        FORM = dict(zip(smiles, p.map(formula, smiles, chunksize=32)))
    ch_sec = (time.monotonic()-t1)/max(1, len(smiles))
    log(stage='channels', structures=len(smiles), ok=len(REC), sec_per_structure=ch_sec)

    forms = {f for f in FORM.values() if f}
    pool_df = (meta.filter((pl.col('adduct') == MH) & (pl.col('ionization_mode').cast(pl.String).str.to_lowercase() == 'positive')
                           & pl.col('molecular_formula').is_in(list(forms)) & ~pl.col('inchikey14').is_in(list(cohort))).collect())
    pool_df = pool_df.with_columns(pl.struct(['inchikey14', 'rid']).map_elements(lambda s: hashlib.sha256(f"{s['inchikey14']}cc{s['rid']}".encode()).hexdigest(), return_dtype=pl.String).alias('_h'))
    pool_df = pool_df.sort('_h').group_by('inchikey14', maintain_order=True).head(1)
    by_form = {}
    for r in pool_df.iter_rows(named=True):
        by_form.setdefault(r['molecular_formula'], []).append(r)
    log(stage='pool', formulas=len(forms), pool_spectra=pool_df.height)

    models = []
    for kk in (0, 1):
        m = T1B().to(dev); m.load_state_dict(torch.load(a.t1/f't1v3_fold{kk}.pt', map_location=dev, weights_only=True)); models.append(m.eval())
    rows_of = dict(zip(G['mid'].to_list(), G['rows'].to_list())); key_of = dict(zip(G['mid'].to_list(), G['key'].to_list()))
    # requests: (pair index, kind 'q' or 'p', spectrum row)
    pairs = top.to_dicts(); reqs = []
    for i, pr_ in enumerate(pairs):
        s = pr_['cand_smiles']
        if s not in REC:
            continue
        for r in rows_of.get(pr_['mid'], []):
            if int(r) in qby:
                reqs.append((i, 'q', qby[int(r)]))
        ck = pr_['cand_key'][:14] if pr_['cand_key'] else ''
        pool = [x for x in by_form.get(FORM.get(s), []) if x['inchikey14'] not in (ck, key_of.get(pr_['mid']))][:a.pool]
        for x in pool:
            reqs.append((i, 'p', x))
    log(stage='requests', n=len(reqs))
    vals = {}; t2 = time.monotonic(); batch, idx = [], []

    def flush():
        with torch.no_grad():
            b = collate([x for x in batch], dev)
            v = np.mean([m.score_batch(b).cpu().numpy() for m in models], axis=0)
        for (i, kind), x in zip(idx, v):
            vals.setdefault((i, kind), []).append(float(x))
    for i, kind, r in reqs:
        rec = REC[pairs[i]['cand_smiles']]
        pk = match_peaks(rec, r['ms2_mzs'], r['ms2_normalized_intensities'], float(r['precursor_mz']))
        if pk is None:
            continue
        batch.append((rec, np.asarray([inst_token(r.get('instrument_type')), ce_token(r.get('collision_energy_ev'))]), pk)); idx.append((i, kind))
        if len(batch) == a.batch:
            flush(); batch, idx = [], []
    if batch:
        flush()
    sc_sec = (time.monotonic()-t2)/max(1, len(reqs))
    out = []
    for i, pr_ in enumerate(pairs):
        q = vals.get((i, 'q'), []); p = vals.get((i, 'p'), [])
        s_raw = float(np.mean(q)) if q else None
        out.append({'mid': pr_['mid'], 'cand_key': pr_['cand_key'], 's_raw': s_raw,
                    's_cc': (s_raw - float(np.mean(p))) if (s_raw is not None and len(p) >= 2) else None, 'n_q': len(q), 'n_pool': len(p)})
    T = pl.DataFrame(out, schema={'mid': pl.String, 'cand_key': pl.String, 's_raw': pl.Float64, 's_cc': pl.Float64, 'n_q': pl.Int32, 'n_pool': pl.Int32})
    T.write_parquet(a.out/'t1cc_scores.parquet')
    timing = {'device': dev, 'workers': a.workers, 'sec_per_structure_channels': ch_sec, 'sec_per_score_request': sc_sec,
              'pairs': len(pairs), 'requests': len(reqs), 'requests_per_pair': len(reqs)/max(1, len(pairs)),
              'coverage': {'s_raw': int(T['s_raw'].is_not_null().sum()), 's_cc': int(T['s_cc'].is_not_null().sum())},
              'projection_400_molecules_seconds': 400*a.k*(ch_sec + sc_sec*len(reqs)/max(1, len(pairs))), 'seconds': round(time.monotonic()-t0),
              'pandas_imported': 'pandas' in sys.modules}
    (a.out/'timing.json').write_text(json.dumps(timing, indent=1)); log(stage='done', **timing)


if __name__ == '__main__':
    main()
