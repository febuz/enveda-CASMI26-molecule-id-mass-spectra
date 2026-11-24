"""T1-v3 (owner 24-11, chapter 115): generative forward fragmentation model, scaled and fold-safe. Kaggle GPU (or CPU smoke), no pandas.
Training pool: [M+H]+ spectra of train.parquet outside the 3,110 fold-safe v5 exclusions (DEV-1000 + CONFIRM-200 + v4 harness).
Two identity folds by generic Murcko scaffold; model k trains on fold k, so every pool identity has an out-of-fold model.
Evaluation only on the fresh DEV cohort (CONFIRM keys are filtered out and never scored): truth vs <= 5 same-formula pool structures under
the truth spectrum (fold-average score), swap consistency among DEV identities, chance-corrected score S_cc (pool of same-formula
spectra from pool + DEV only), comparator = fold-safe v5 FPNet on the same pairs, structure-disjoint subset (nearest pool Tanimoto < .70),
error correlation with FPNet, and the train-vs-validation gap per fold model (owner rule 24-11). Saves models, keys, folds, report.
Attribution: Claude (Opus 5.5), 24-11."""
from pathlib import Path
import argparse, hashlib, json, random, sys, time, importlib.util
from multiprocessing import Pool
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import rdFingerprintGenerator
from rdkit.Chem.Scaffolds import MurckoScaffold
from t1_fragments import channels
from t1v3_model import T1B, compact, match_peaks, collate, inst_token, ce_token, parity
from train_t1_v2 import load_fpnet, fpnet_scores

RDLogger.DisableLog('rdApp.*'); MH = '[M+H]+'
H = lambda s: int(hashlib.sha256(s.encode()).hexdigest(), 16)


def _ch(s):
    try:
        c = channels(s)
        return s, (compact(c) if c is not None else None)
    except Exception:
        return s, None


def _ch_raw(s):
    try:
        return channels(s)
    except Exception:
        return None


def scaffold_key(smi, key):
    try:
        m = Chem.MolFromSmiles(smi); g = MurckoScaffold.MakeScaffoldGeneric(MurckoScaffold.GetScaffoldForMol(m)); s = Chem.MolToSmiles(g)
        return s if s else 'acyclic:'+key
    except Exception:
        return 'err:'+key


def main():
    ap = argparse.ArgumentParser()
    for n in ('train', 'fpnet', 'fresh', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--max-structures', type=int, default=150000); ap.add_argument('--spectra-per', type=int, default=3)
    ap.add_argument('--epochs', type=int, default=6); ap.add_argument('--batch', type=int, default=48); ap.add_argument('--lr', type=float, default=1e-3)
    ap.add_argument('--budget', type=float, default=36000); ap.add_argument('--workers', type=int, default=4); ap.add_argument('--smoke', type=int, default=0)
    ap.add_argument('--score', choices=['raw', 'cc'], required=True, help='decision score, fixed before the run by the T1-cc result')
    ap.add_argument('--pool', type=int, default=8); ap.add_argument('--gap-n', type=int, default=300)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    dev = 'cuda' if torch.cuda.is_available() and not a.smoke else 'cpu'; torch.manual_seed(20261124); random.seed(20261124); np.random.seed(20261124)
    if a.smoke:
        a.max_structures, a.epochs, a.gap_n = a.smoke, 1, 40
    # ---------- data ----------
    excl = set(json.loads((a.fpnet/'fpnet_excluded_identities.json').read_text()))
    man = pl.read_parquet(next(a.fresh.rglob('fresh_np_manifest.parquet')))
    dev_keys = set(man.filter(pl.col('cohort') == 'DEV')['key'].to_list()); conf_keys = set(man.filter(pl.col('cohort') == 'CONFIRM')['key'].to_list())
    assert len(dev_keys) == 1000 and len(conf_keys) == 200 and (dev_keys | conf_keys) <= excl, 'fresh cohorts must be inside the v5 exclusions'
    # two-pass loading (24-11, Colab 12.7 GB): pass 1 reads metadata with the parquet row index; pass 2 reads peaks only for the rows used.
    # Selection is identical to a full read sorted by inchikey14 with the file order kept inside each identity.
    sch = pl.read_parquet_schema(a.train)
    meta = (pl.scan_parquet(a.train).with_row_index('rid').select(['rid', 'inchikey14', 'normalized_smiles', 'molecular_formula', 'adduct'])
            .filter(pl.col('adduct') == MH).filter(~pl.col('inchikey14').is_in(list(conf_keys))).collect().sort(['inchikey14', 'rid']))   # CONFIRM never loaded further
    pool_m = meta.filter(~pl.col('inchikey14').is_in(list(excl))); dev_m = meta.filter(pl.col('inchikey14').is_in(list(dev_keys)))
    firsts = pool_m.group_by('inchikey14', maintain_order=True).agg(pl.col('normalized_smiles').first(), pl.col('molecular_formula').first())
    smi_of = dict(zip(firsts['inchikey14'].to_list(), firsts['normalized_smiles'].to_list())); form_of = dict(zip(firsts['inchikey14'].to_list(), firsts['molecular_formula'].to_list()))
    keys = sorted(smi_of, key=lambda k: H(k+'t1v3'))[:a.max_structures]
    fold = {k: H(scaffold_key(smi_of[k], k)) % 2 for k in keys}
    (a.out/'t1v3_train_keys.json').write_text(json.dumps(sorted(keys))); (a.out/'t1v3_folds.json').write_text(json.dumps(fold))
    tr_m = pool_m.filter(pl.col('inchikey14').is_in(keys)).group_by('inchikey14', maintain_order=True).head(a.spectra_per)
    dev1_m = dev_m.group_by('inchikey14', maintain_order=True).head(1)
    if a.smoke:
        dev1_m = dev1_m.head(60)
    dev_forms = set(dev1_m['molecular_formula'].to_list())
    pool1_m = pool_m.filter(pl.col('molecular_formula').is_in(list(dev_forms))).group_by('inchikey14', maintain_order=True).head(1)
    rids = sorted(set(tr_m['rid'].to_list()) | set(dev1_m['rid'].to_list()) | set(pool1_m['rid'].to_list()))
    pcols = [c for c in ['instrument_type', 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz'] if c in sch]
    q = pl.scan_parquet(a.train).with_row_index('rid').select(['rid', *pcols]).filter(pl.col('rid').is_in(rids))
    try:
        peaks = q.collect(engine='streaming')
    except TypeError:
        peaks = q.collect(streaming=True)
    if 'instrument_type' not in peaks.columns:
        peaks = peaks.with_columns(pl.lit('unknown').alias('instrument_type'))
    if 'collision_energy_ev' not in peaks.columns:
        peaks = peaks.with_columns(pl.lit(None, pl.Float64).alias('collision_energy_ev'))
    peaks = peaks.with_columns(pl.col('instrument_type').cast(pl.String).fill_null('unknown'))
    J = lambda m: m.join(peaks, on='rid', how='left').sort(['inchikey14', 'rid'])
    tr, dev_df, pool1_df = J(tr_m), J(dev1_m), J(pool1_m); del peaks, meta
    log(stage='data', pool_identities=len(smi_of), train_identities=len(keys), fold1_share=float(np.mean(list(fold.values()))), train_spectra=tr.height,
        dev_identities_mh=dev_m['inchikey14'].n_unique(), rows_with_peaks=len(rids), device=dev, gpu=torch.cuda.get_device_name(0) if dev == 'cuda' else None)
    # ---------- evaluation design (DEV only) ----------
    by_f = {}
    for k in sorted(smi_of):
        by_f.setdefault(form_of[k], []).append(k)
    dev1 = {r['inchikey14']: r for r in dev_df.iter_rows(named=True)}
    dev_by_f = {}
    for k, r in sorted(dev1.items()):
        dev_by_f.setdefault(r['molecular_formula'], []).append(k)
    pool1 = {r['inchikey14']: r for r in pool1_df.iter_rows(named=True)}
    allrow = {**pool1, **dev1}
    pairs, swaps = [], []
    for k, r in sorted(dev1.items()):
        f = r['molecular_formula']; dec = [d for d in by_f.get(f, []) if smi_of[d] != r['normalized_smiles']][:5]
        if dec:
            ex = {k, *dec}; pool = [x for x in sorted(set(by_f.get(f, [])) | set(dev_by_f.get(f, []))) if x not in ex and x in allrow][:a.pool]
            pairs.append((k, dec, pool))
    for f, ks in dev_by_f.items():
        for i in range(len(ks)):
            for j in range(i+1, min(len(ks), i+4)):
                pool = [x for x in sorted(set(by_f.get(f, [])) | set(ks)) if x not in (ks[i], ks[j]) and x in allrow][:a.pool]
                swaps.append((ks[i], ks[j], pool))
    gap_keys = {kk: [k for k in keys if fold[k] == kk and len(by_f.get(form_of[k], [])) > 1][:a.gap_n] for kk in (0, 1)}
    gap_rows = {r['inchikey14']: r for r in tr.filter(pl.col('inchikey14').is_in([k for v in gap_keys.values() for k in v])).group_by('inchikey14', maintain_order=True).head(1).iter_rows(named=True)}
    need = set(tr['normalized_smiles'].unique().to_list()) | {dev1[k]['normalized_smiles'] for k, _, _ in pairs} \
        | {smi_of[d] for _, dec, _ in pairs for d in dec} | {dev1[x]['normalized_smiles'] for A_, B_, _ in swaps for x in (A_, B_)} \
        | {smi_of[d] for k in gap_rows for d in by_f.get(form_of[k], [])[:6]}
    log(stage='plan', pairs=len(pairs), swaps=len(swaps), gap_identities={k: len(v) for k, v in gap_keys.items()}, structures=len(need))
    with Pool(a.workers) as p_:
        REC = dict(p_.imap_unordered(_ch, sorted(need), chunksize=64))
    log(stage='channels', ok=sum(v is not None for v in REC.values()), of=len(REC))
    # ---------- parity (batched == reference T1.logq) ----------
    probe = sorted(s for s, v in REC.items() if v is not None)[:16]
    with Pool(min(4, a.workers)) as p_:
        raw = [c for c in p_.map(_ch_raw, probe) if c is not None]
    m0 = T1B().to(dev); worst = parity(m0, raw, dev); log(stage='parity', molecules=len(raw), max_abs_diff=worst)
    assert worst < 1e-4, f'batched logq differs from reference: {worst}'
    # ---------- training items ----------
    items = {0: [], 1: []}
    for r in tr.iter_rows(named=True):
        rec = REC.get(r['normalized_smiles'])
        if rec is None:
            continue
        pk = match_peaks(rec, r['ms2_mzs'], r['ms2_normalized_intensities'], float(r['precursor_mz']))
        if pk is None or len(pk['pidx']) == 0:
            continue
        items[fold[r['inchikey14']]].append((r['normalized_smiles'], (inst_token(r['instrument_type']), ce_token(r['collision_energy_ev'])), pk))
    log(stage='items', fold0=len(items[0]), fold1=len(items[1]))

    def S_of(model, reqs, bs=96):
        """reqs: list of (smiles, row) -> S per request (None when no channels/peaks)."""
        out = [None]*len(reqs); batch, idx = [], []
        for i, (s, r) in enumerate(reqs):
            rec = REC.get(s)
            if rec is None:
                continue
            pk = match_peaks(rec, r['ms2_mzs'], r['ms2_normalized_intensities'], float(r['precursor_mz']))
            if pk is None:
                continue
            batch.append((rec, np.asarray([inst_token(r['instrument_type']), ce_token(r['collision_energy_ev'])]), pk)); idx.append(i)
            if len(batch) == bs:
                with torch.no_grad():
                    v = model.score_batch(collate(batch, dev)).cpu().numpy()
                for j, x in zip(idx, v):
                    out[j] = float(x)
                batch, idx = [], []
        if batch:
            with torch.no_grad():
                v = model.score_batch(collate(batch, dev)).cpu().numpy()
            for j, x in zip(idx, v):
                out[j] = float(x)
        return out

    def pair_acc(models, truth_rows, decoy_of):
        reqs, meta = [], []
        for k, r in truth_rows.items():
            for d in decoy_of(k, r):
                reqs += [(r['normalized_smiles'], r), (smi_of[d], r)]; meta.append(k)
        sc = [S_of(m, reqs) for m in models]; wins = {}
        for i, k in enumerate(meta):
            vals = [(s[2*i], s[2*i+1]) for s in sc]
            if all(v[0] is not None and v[1] is not None for v in vals):
                wins.setdefault(k, []).append(float(np.mean([v[0] for v in vals]) > np.mean([v[1] for v in vals])))
        return float(np.mean([np.mean(v) for v in wins.values()])) if wins else None, len(wins)

    gap_dec = lambda k, r: [d for d in by_f.get(form_of[k], []) if smi_of[d] != r['normalized_smiles']][:5]
    dev_pairs = {k: dev1[k] for k, _, _ in pairs}; dev_dec = {k: dec for k, dec, _ in pairs}
    # ---------- training (two fold models) ----------
    models, hist = [], {0: [], 1: []}
    for kk in (0, 1):
        model = T1B().to(dev); opt = torch.optim.Adam(model.parameters(), lr=a.lr); rows = items[kk]
        for ep in range(a.epochs):
            if time.monotonic()-t0 > a.budget*(0.35 if kk == 0 else 0.7):
                log(stage='budget_stop', fold=kk, epoch=ep); break
            random.Random(1000*kk+ep).shuffle(rows); model.train(); tot, n, te = 0., 0, time.monotonic()
            for i in range(0, len(rows), a.batch):
                chunk = [(REC[s], np.asarray(t), pk) for s, t, pk in rows[i:i+a.batch]]
                loss = -model.score_batch(collate(chunk, dev)).mean(); opt.zero_grad(); loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 5.); opt.step(); tot += float(loss.detach())*len(chunk); n += len(chunk)
                if time.monotonic()-t0 > a.budget*(0.35 if kk == 0 else 0.7):
                    break
            model.eval()
            tr_acc, ntr = pair_acc([model], {k: gap_rows[k] for k in gap_keys[kk] if k in gap_rows}, gap_dec)
            va_acc, nva = pair_acc([model], dict(list(dev_pairs.items())[:a.gap_n]), lambda k, r: dev_dec[k])
            hist[kk].append({'epoch': ep, 'mean_negS': tot/max(1, n), 'items': n, 'seconds': round(time.monotonic()-te),
                             'train_pair_acc': tr_acc, 'val_pair_acc': va_acc, 'gap_rel_pct': 100*(tr_acc-va_acc)/tr_acc if tr_acc and va_acc is not None else None})
            log(stage='epoch', fold=kk, **hist[kk][-1])
        torch.save(model.state_dict(), a.out/f't1v3_fold{kk}.pt'); models.append(model.eval())
    # ---------- evaluation on DEV ----------
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    pfps = [gen.GetFingerprint(m) for m in (Chem.MolFromSmiles(s) for s in sorted(set(smi_of.values()))) if m is not None]
    fpm = load_fpnet(a.fpnet, dev)

    def both(s, r, prs):   # fold-average S and S_cc
        reqs = [(s, r)] + [(s, pr) for pr in prs]; vals = [S_of(m, reqs) for m in models]
        if any(v[0] is None for v in vals):
            return None, None
        st = float(np.mean([v[0] for v in vals])); nb = [float(np.mean([v[i] for v in vals])) for i in range(1, len(reqs)) if all(v[i] is not None for v in vals)]
        return st, (st - float(np.mean(nb)) if len(nb) >= 2 else None)
    res = []
    for n_, (k, dec, pool) in enumerate(pairs):
        r = dev1[k]; prs = [allrow[x] for x in pool]; st, stc = both(r['normalized_smiles'], r, prs)
        if st is None or stc is None:
            continue
        m = Chem.MolFromSmiles(r['normalized_smiles']); nn = max(DataStructs.BulkTanimotoSimilarity(gen.GetFingerprint(m), pfps)) if m is not None else 1.
        fpt = fpnet_scores(fpm, r, [r['normalized_smiles']]+[smi_of[d] for d in dec], dev)
        for j, d in enumerate(dec):
            sd, sdc = both(smi_of[d], r, prs)
            if sd is None or sdc is None:
                continue
            res.append({'key': k, 'raw': st > sd, 'cc': stc > sdc, 'm_raw': st-sd, 'm_cc': stc-sdc,
                        'fp': None if fpt is None else fpt[0] > fpt[j+1], 'm_fp': None if fpt is None else fpt[0]-fpt[j+1], 'nn': nn})
        if n_ % 100 == 0:
            log(stage='eval_pairs', done=n_, of=len(pairs))
    R = pl.DataFrame(res)
    ident = R.group_by('key').agg(pl.col('raw').cast(pl.Float64).mean(), pl.col('cc').cast(pl.Float64).mean(), pl.col('fp').cast(pl.Float64).mean(), pl.col('nn').first())
    acc = lambda d, c: float(d[c].mean()) if d.height else None
    dis = ident.filter(pl.col('nn') < .7); sc = a.score
    sw = []
    for A_, B_, pool in swaps:
        rA, rB = dev1[A_], dev1[B_]; prs = [allrow[x] for x in pool]
        v = [both(s, r, prs) for s, r in ((rA['normalized_smiles'], rA), (rB['normalized_smiles'], rA), (rA['normalized_smiles'], rB), (rB['normalized_smiles'], rB))]
        if any(x[0] is None or x[1] is None for x in v):
            continue
        sw.append({'raw': float(v[0][0] > v[1][0] and v[3][0] > v[2][0]), 'cc': float(v[0][1] > v[1][1] and v[3][1] > v[2][1])})
    W = pl.DataFrame(sw) if sw else pl.DataFrame({'raw': [], 'cc': []})
    Rf = R.filter(pl.col('m_fp').is_not_null())
    corr = {c: (float(np.corrcoef(Rf['m_'+c].to_numpy(), Rf['m_fp'].to_numpy())[0, 1]) if Rf.height > 2 else None) for c in ('raw', 'cc')}
    agree = {c: ({f'{t}_{f}': int(((Rf[c] == t) & (Rf['fp'] == f)).sum()) for t in (True, False) for f in (True, False)} if Rf.height else {}) for c in ('raw', 'cc')}
    rep = {'score': sc, 'pairs': R.height, 'identities': ident.height,
           'pair_acc': {'raw': acc(ident, 'raw'), 'cc': acc(ident, 'cc'), 'fpnet_v5': acc(ident, 'fp')},
           'disjoint_lt07': {'identities': dis.height, 'raw': acc(dis, 'raw'), 'cc': acc(dis, 'cc'), 'fpnet_v5': acc(dis, 'fp')},
           'swap': {'pairs': W.height, 'raw': acc(W, 'raw'), 'cc': acc(W, 'cc')},
           'error_correlation_with_fpnet': {'pearson_margin': corr, 'agreement_counts': agree},
           'train_val_gap': hist, 'smoke': a.smoke, 'train_identities': len(keys), 'items': {k: len(v) for k, v in items.items()}}

    def rule(c):
        t_all, t_dis, f_all, f_dis, swp = acc(ident, c), acc(dis, c), acc(ident, 'fp'), acc(dis, 'fp'), acc(W, c)
        ok = None not in (t_all, t_dis, f_all, f_dis, swp)
        return {'proceed': bool(ok and t_dis - f_dis >= .04 and swp >= .65 and t_all >= f_all - .01), 'stop': bool(ok and t_dis < f_dis)}
    rep['rule_by_score'] = {c: rule(c) for c in ('raw', 'cc')}
    rep['rule'] = {**rep['rule_by_score'][sc], 'score': sc,
                   'definition': 'disjoint (nn<0.70) DEV pair acc T1 - FPNet v5 >= 0.04; swap >= 0.65; all-pairs T1 >= FPNet - 0.01; stop if disjoint T1 < FPNet. '
                                 'The decision score is the one fixed by T1-cc (AUDIT), recorded before this report is read.'}
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'t1v3_config.json').write_text(json.dumps({k: str(v) for k, v in vars(a).items()}, indent=1))
    (a.out/'t1v3_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **{k: v for k, v in rep.items() if k != 'train_val_gap'})


if __name__ == '__main__':
    sys.exit(main())
