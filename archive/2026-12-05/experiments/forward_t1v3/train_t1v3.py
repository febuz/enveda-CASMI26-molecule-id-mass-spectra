"""T1-v3 (owner 24-11, chapter 115): generative forward fragmentation model, scaled and fold-safe. Kaggle GPU (or CPU smoke), no pandas.
Training pool: [M+H]+ spectra of train.parquet outside the 3,110 fold-safe v5 exclusions (DEV-1000 + CONFIRM-200 + v4 harness).
Two identity folds by generic Murcko scaffold; model k trains on fold k, so every pool identity has an out-of-fold model.
Evaluation (CONFIRM keys are filtered out and never scored): fresh DEV truth vs <= 5 same-formula pool structures under the truth spectrum
(fold-average score); comparator = fold-safe v5 FPNet on the same rows; structure-disjoint subset (nearest pool Tanimoto < .70);
chance-corrected S_cc reported on the subset with a pool; swap consistency on the v4-excluded identities (decides) and on DEV (reported);
90% bootstrap intervals; error correlation; train-vs-validation gap (owner rule 24-11).
Amendment 24-11 (zcode #350/#352, before any T1-v3 result was read): (A) swap decided on the 1,910 v4-excluded identities, DEV swaps
reported; (B) under the raw score a truth needs no S_cc pool; (D) --plan-only counts; (E) per-identity / per-formula-group bootstrap;
T1 and FPNet compared on the same rows; --eval-only re-evaluates saved fold models (keys and folds asserted equal to the saved ones).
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


def sha256(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def boot_diff(t, f, B, seed=20261124):   # paired per identity: 90% percentile interval of mean(t) - mean(f)
    t, f = np.asarray(t, float), np.asarray(f, float)
    if len(t) < 2:
        return None
    idx = np.random.default_rng(seed).integers(0, len(t), (B, len(t))); d = t[idx].mean(1) - f[idx].mean(1)
    return [float(np.quantile(d, .05)), float(np.quantile(d, .95))]


def boot_cluster(v, g, B, seed=20261124):   # swap consistency, resampling whole formula groups (pairs in a group share identities)
    grp = {}
    for x, k in zip(v, g):
        grp.setdefault(k, []).append(x)
    if len(grp) < 2:
        return None
    sums = np.array([sum(x) for x in grp.values()], float); cnt = np.array([len(x) for x in grp.values()], float)
    idx = np.random.default_rng(seed).integers(0, len(grp), (B, len(grp))); m = sums[idx].sum(1) / cnt[idx].sum(1)
    return [float(np.quantile(m, .05)), float(np.quantile(m, .95))]


def main():
    ap = argparse.ArgumentParser()
    for n in ('train', 'fpnet', 'fresh', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--max-structures', type=int, default=150000); ap.add_argument('--spectra-per', type=int, default=3)
    ap.add_argument('--epochs', type=int, default=6); ap.add_argument('--batch', type=int, default=48); ap.add_argument('--lr', type=float, default=1e-3)
    ap.add_argument('--budget', type=float, default=36000); ap.add_argument('--workers', type=int, default=4); ap.add_argument('--smoke', type=int, default=0)
    ap.add_argument('--score', choices=['raw', 'cc'], required=True, help='decision score, fixed before the run by the T1-cc result')
    ap.add_argument('--pool', type=int, default=8); ap.add_argument('--gap-n', type=int, default=300)
    ap.add_argument('--plan-only', action='store_true', help='counts only (zcode D): no channels, no training, no scoring')
    ap.add_argument('--eval-only', action='store_true', help='re-evaluate saved fold models from --ckpt-dir with this evaluation')
    ap.add_argument('--ckpt-dir', type=Path, default=None); ap.add_argument('--ckpt-sha', default='{}', help='JSON {file name: sha256} to assert')
    ap.add_argument('--boot', type=int, default=2000); ap.add_argument('--min-swaps', type=int, default=30)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    assert not (a.eval_only and a.ckpt_dir is None), '--eval-only needs --ckpt-dir'
    lean = a.plan_only or a.eval_only
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    dev = 'cuda' if torch.cuda.is_available() and not a.smoke else 'cpu'; torch.manual_seed(20261124); random.seed(20261124); np.random.seed(20261124)
    if a.smoke:
        a.max_structures, a.epochs, a.gap_n = a.smoke, 1, 40
    # ---------- data ----------
    excl = set(json.loads((a.fpnet/'fpnet_excluded_identities.json').read_text()))
    man = pl.read_parquet(next(a.fresh.rglob('fresh_np_manifest.parquet')))
    dev_keys = set(man.filter(pl.col('cohort') == 'DEV')['key'].to_list()); conf_keys = set(man.filter(pl.col('cohort') == 'CONFIRM')['key'].to_list())
    assert len(dev_keys) == 1000 and len(conf_keys) == 200 and (dev_keys | conf_keys) <= excl, 'fresh cohorts must be inside the v5 exclusions'
    v4_keys = excl - dev_keys - conf_keys; assert len(v4_keys) == 1910, len(v4_keys)   # v4 harness identities: excluded from training, not CONFIRM
    # two-pass loading (24-11, Colab 12.7 GB): pass 1 reads metadata with the parquet row index; pass 2 reads peaks only for the rows used.
    # Selection is identical to a full read sorted by inchikey14 with the file order kept inside each identity.
    sch = pl.read_parquet_schema(a.train)
    meta = (pl.scan_parquet(a.train).with_row_index('rid').select(['rid', 'inchikey14', 'normalized_smiles', 'molecular_formula', 'adduct'])
            .filter(pl.col('adduct') == MH).filter(~pl.col('inchikey14').is_in(list(conf_keys))).collect().sort(['inchikey14', 'rid']))   # CONFIRM never loaded further
    pool_m = meta.filter(~pl.col('inchikey14').is_in(list(excl))); dev_m = meta.filter(pl.col('inchikey14').is_in(list(dev_keys)))
    v4_m = meta.filter(pl.col('inchikey14').is_in(list(v4_keys)))
    firsts = pool_m.group_by('inchikey14', maintain_order=True).agg(pl.col('normalized_smiles').first(), pl.col('molecular_formula').first())
    smi_of = dict(zip(firsts['inchikey14'].to_list(), firsts['normalized_smiles'].to_list())); form_of = dict(zip(firsts['inchikey14'].to_list(), firsts['molecular_formula'].to_list()))
    keys = sorted(smi_of, key=lambda k: H(k+'t1v3'))[:a.max_structures]
    fold = {k: H(scaffold_key(smi_of[k], k)) % 2 for k in keys}
    (a.out/'t1v3_train_keys.json').write_text(json.dumps(sorted(keys))); (a.out/'t1v3_folds.json').write_text(json.dumps(fold))
    if a.eval_only:   # the population must be the one the saved models were trained on
        assert json.loads((a.ckpt_dir/'t1v3_train_keys.json').read_text()) == sorted(keys), 'training keys differ from the saved run'
        assert json.loads((a.ckpt_dir/'t1v3_folds.json').read_text()) == fold, 'fold map differs from the saved run'
    by_f = {}
    for k in sorted(smi_of):
        by_f.setdefault(form_of[k], []).append(k)
    gap_keys = {kk: [k for k in keys if fold[k] == kk and len(by_f.get(form_of[k], [])) > 1][:a.gap_n] for kk in (0, 1)}
    tr_m = pool_m.filter(pl.col('inchikey14').is_in(keys)).group_by('inchikey14', maintain_order=True).head(a.spectra_per)
    if lean:   # only the first spectrum of each gap identity (the same rows the training-mode gap uses)
        tr_m = tr_m.filter(pl.col('inchikey14').is_in([k for v in gap_keys.values() for k in v])).group_by('inchikey14', maintain_order=True).head(1)
    dev1_m = dev_m.group_by('inchikey14', maintain_order=True).head(1); v41_m = v4_m.group_by('inchikey14', maintain_order=True).head(1)
    if a.smoke:
        dev1_m, v41_m = dev1_m.head(60), v41_m.head(200)
    eval_forms = set(dev1_m['molecular_formula'].to_list()) | set(v41_m['molecular_formula'].to_list())
    pool1_m = pool_m.filter(pl.col('molecular_formula').is_in(list(eval_forms))).group_by('inchikey14', maintain_order=True).head(1)
    rids = sorted(set(tr_m['rid'].to_list()) | set(dev1_m['rid'].to_list()) | set(v41_m['rid'].to_list()) | set(pool1_m['rid'].to_list()))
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
    tr, dev_df, v4_df, pool1_df = J(tr_m), J(dev1_m), J(v41_m), J(pool1_m); del peaks, meta
    log(stage='data', pool_identities=len(smi_of), train_identities=len(keys), fold1_share=float(np.mean(list(fold.values()))), train_spectra=tr.height,
        lean=lean, dev_identities_mh=dev_m['inchikey14'].n_unique(), v4_identities_mh=v4_m['inchikey14'].n_unique(), rows_with_peaks=len(rids),
        device=dev, gpu=torch.cuda.get_device_name(0) if dev == 'cuda' else None)
    # ---------- evaluation design: DEV pairs (decide accuracy), v4 swaps (decide swap), DEV swaps (reported) ----------
    dev1 = {r['inchikey14']: r for r in dev_df.iter_rows(named=True)}; v41 = {r['inchikey14']: r for r in v4_df.iter_rows(named=True)}
    row_of = {**dev1, **v41}
    dev_by_f, v4_by_f = {}, {}
    for k, r in sorted(dev1.items()):
        dev_by_f.setdefault(r['molecular_formula'], []).append(k)
    for k, r in sorted(v41.items()):
        v4_by_f.setdefault(r['molecular_formula'], []).append(k)
    pool1 = {r['inchikey14']: r for r in pool1_df.iter_rows(named=True)}
    allrow = {**pool1, **dev1, **v41}
    pairs = []
    for k, r in sorted(dev1.items()):
        f = r['molecular_formula']; dec = [d for d in by_f.get(f, []) if smi_of[d] != r['normalized_smiles']][:5]
        if dec:
            ex = {k, *dec}; pool = [x for x in sorted(set(by_f.get(f, [])) | set(dev_by_f.get(f, []))) if x not in ex and x in allrow][:a.pool]
            pairs.append((k, dec, pool))

    def make_swaps(grp):   # same formula, at most 3 partners each, distinct structures; S_cc pool = same-formula pool + cohort spectra
        out = []
        for f, ks in grp.items():
            for i in range(len(ks)):
                for j in range(i+1, min(len(ks), i+4)):
                    if row_of[ks[i]]['normalized_smiles'] == row_of[ks[j]]['normalized_smiles']:
                        continue
                    pool = [x for x in sorted(set(by_f.get(f, [])) | set(ks)) if x not in (ks[i], ks[j]) and x in allrow][:a.pool]
                    out.append((ks[i], ks[j], pool, f))
        return out
    swaps_dev, swaps_v4 = make_swaps(dev_by_f), make_swaps(v4_by_f)
    gap_rows = {r['inchikey14']: r for r in tr.filter(pl.col('inchikey14').is_in([k for v in gap_keys.values() for k in v])).group_by('inchikey14', maintain_order=True).head(1).iter_rows(named=True)}
    need = {dev1[k]['normalized_smiles'] for k, _, _ in pairs} | {smi_of[d] for _, dec, _ in pairs for d in dec} \
        | {row_of[x]['normalized_smiles'] for A_, B_, _, _ in swaps_dev + swaps_v4 for x in (A_, B_)} \
        | {r['normalized_smiles'] for r in gap_rows.values()} | {smi_of[d] for k in gap_rows for d in by_f.get(form_of[k], [])[:6]}
    if not lean:
        need |= set(tr['normalized_smiles'].unique().to_list())
    plan = {'dev_identities_mh': len(dev1), 'dev_truths_with_decoy': len(pairs), 'dev_decoy_pairs': sum(len(d) for _, d, _ in pairs),
            'dev_truths_with_cc_pool_ge2': sum(len(p) >= 2 for _, _, p in pairs), 'swaps_dev': len(swaps_dev),
            'v4_identities_mh': len(v41), 'swaps_v4': len(swaps_v4), 'swaps_v4_formula_groups': len({f for *_, f in swaps_v4}),
            'gap_identities': {k: len(v) for k, v in gap_keys.items()}, 'structures': len(need), 'pool_structures': len(set(smi_of.values()))}
    log(stage='plan', **plan)
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    if a.plan_only:   # zcode D: expected structure-disjoint count (nearest pool Tanimoto < .70) before any scoring
        pfps = [gen.GetFingerprint(m) for m in (Chem.MolFromSmiles(s) for s in sorted(set(smi_of.values()))) if m is not None]
        nn = [max(DataStructs.BulkTanimotoSimilarity(gen.GetFingerprint(m), pfps)) for m in (Chem.MolFromSmiles(dev1[k]['normalized_smiles']) for k, _, _ in pairs) if m is not None]
        plan['dev_truths_disjoint_lt07'] = int(sum(x < .7 for x in nn)); plan['seconds'] = round(time.monotonic()-t0)
        (a.out/'t1v3_plan.json').write_text(json.dumps(plan, indent=1)); log(stage='done', plan_only=True, **plan)
        return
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
    for r in ([] if lean else tr.iter_rows(named=True)):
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
    # ---------- training (two fold models), or the saved fold models (--eval-only) ----------
    models, hist, ckpt = [], {0: [], 1: []}, {}
    tr_rows = lambda kk: {k: gap_rows[k] for k in gap_keys[kk] if k in gap_rows}
    va_rows = dict(list(dev_pairs.items())[:a.gap_n])
    for kk in (0, 1):
        if a.eval_only:
            f = a.ckpt_dir/f't1v3_fold{kk}.pt'; exp = json.loads(a.ckpt_sha); ckpt[f.name] = sha256(f)
            if exp:
                assert exp[f.name] == ckpt[f.name], ('checkpoint differs from the recorded hash', f.name)
            model = T1B().to(dev); model.load_state_dict(torch.load(f, map_location=dev, weights_only=True)); models.append(model.eval())
            continue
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
            tr_acc, ntr = pair_acc([model], tr_rows(kk), gap_dec)
            va_acc, nva = pair_acc([model], va_rows, lambda k, r: dev_dec[k])
            hist[kk].append({'epoch': ep, 'mean_negS': tot/max(1, n), 'items': n, 'seconds': round(time.monotonic()-te),
                             'train_pair_acc': tr_acc, 'val_pair_acc': va_acc, 'gap_rel_pct': 100*(tr_acc-va_acc)/tr_acc if tr_acc and va_acc is not None else None})
            log(stage='epoch', fold=kk, **hist[kk][-1])
        torch.save(model.state_dict(), a.out/f't1v3_fold{kk}.pt'); models.append(model.eval())
    gap_ck = {}   # owner rule: in-fold TRAIN pair accuracy vs DEV pair accuracy at the evaluated checkpoint, per fold model
    for kk in (0, 1):
        tr_acc, ntr = pair_acc([models[kk]], tr_rows(kk), gap_dec); va_acc, nva = pair_acc([models[kk]], va_rows, lambda k, r: dev_dec[k])
        gap_ck[kk] = {'train_pair_acc': tr_acc, 'train_identities': ntr, 'val_pair_acc': va_acc, 'val_identities': nva,
                      'gap_rel_pct': 100*(tr_acc-va_acc)/tr_acc if tr_acc and va_acc is not None else None}
    log(stage='gap_at_checkpoint', **{str(k): v for k, v in gap_ck.items()})
    # ---------- evaluation ----------
    pfps = [gen.GetFingerprint(m) for m in (Chem.MolFromSmiles(s) for s in sorted(set(smi_of.values()))) if m is not None]
    fpm = load_fpnet(a.fpnet, dev)

    def both(s, r, prs):   # fold-average S, and S_cc when at least two pool spectra score
        reqs = [(s, r)] + [(s, pr) for pr in prs]; vals = [S_of(m, reqs) for m in models]
        if any(v[0] is None for v in vals):
            return None, None
        st = float(np.mean([v[0] for v in vals])); nb = [float(np.mean([v[i] for v in vals])) for i in range(1, len(reqs)) if all(v[i] is not None for v in vals)]
        return st, (st - float(np.mean(nb)) if len(nb) >= 2 else None)
    res = []
    for n_, (k, dec, pool) in enumerate(pairs):
        r = dev1[k]; prs = [allrow[x] for x in pool]; st, stc = both(r['normalized_smiles'], r, prs)
        if st is None:   # amendment B: a missing S_cc pool no longer drops the truth
            continue
        m = Chem.MolFromSmiles(r['normalized_smiles']); nn = max(DataStructs.BulkTanimotoSimilarity(gen.GetFingerprint(m), pfps)) if m is not None else 1.
        fpt = fpnet_scores(fpm, r, [r['normalized_smiles']]+[smi_of[d] for d in dec], dev)
        for j, d in enumerate(dec):
            sd, sdc = both(smi_of[d], r, prs)
            if sd is None:
                continue
            cc = stc is not None and sdc is not None
            res.append({'key': k, 'raw': float(st > sd), 'cc': float(stc > sdc) if cc else None, 'm_raw': st-sd, 'm_cc': stc-sdc if cc else None,
                        'fp': None if fpt is None else float(fpt[0] > fpt[j+1]), 'm_fp': None if fpt is None else float(fpt[0]-fpt[j+1]), 'nn': float(nn)})
        if n_ % 100 == 0:
            log(stage='eval_pairs', done=n_, of=len(pairs))
    R = pl.DataFrame(res, schema={'key': pl.String, 'raw': pl.Float64, 'cc': pl.Float64, 'm_raw': pl.Float64, 'm_cc': pl.Float64,
                                  'fp': pl.Float64, 'm_fp': pl.Float64, 'nn': pl.Float64})

    def paired(c, disjoint):   # T1 (score c) and FPNet v5 on the same rows, averaged per identity, then over identities
        d = R.filter(pl.col(c).is_not_null() & pl.col('fp').is_not_null())
        if disjoint:
            d = d.filter(pl.col('nn') < .7)
        g = d.group_by('key').agg(pl.col(c).mean().alias('t'), pl.col('fp').mean().alias('f')).sort('key')
        t, f = g['t'].to_numpy(), g['f'].to_numpy()
        if not len(t):
            return {'identities': 0, 'rows': 0, 't1': None, 'fpnet_v5': None, 'diff': None, 'ci90': None}
        return {'identities': len(t), 'rows': d.height, 't1': float(t.mean()), 'fpnet_v5': float(f.mean()), 'diff': float(t.mean()-f.mean()), 'ci90': boot_diff(t, f, a.boot)}

    def swap_eval(sws):
        out = []
        for A_, B_, pool, f in sws:
            rA, rB = row_of[A_], row_of[B_]; prs = [allrow[x] for x in pool]
            v = [both(s, r, prs) for s, r in ((rA['normalized_smiles'], rA), (rB['normalized_smiles'], rA), (rA['normalized_smiles'], rB), (rB['normalized_smiles'], rB))]
            if any(x[0] is None for x in v):
                continue
            cc = None if any(x[1] is None for x in v) else float(v[0][1] > v[1][1] and v[3][1] > v[2][1])
            out.append({'f': f, 'raw': float(v[0][0] > v[1][0] and v[3][0] > v[2][0]), 'cc': cc})
        return out

    def swap_sum(out, c):
        d = [(o[c], o['f']) for o in out if o[c] is not None]
        return {'pairs': len(d), 'formula_groups': len({x[1] for x in d}), 'acc': float(np.mean([x[0] for x in d])) if d else None,
                'ci90': boot_cluster([x[0] for x in d], [x[1] for x in d], a.boot) if d else None}
    SWD, SWV = swap_eval(swaps_dev), swap_eval(swaps_v4); log(stage='swaps', dev=len(SWD), v4=len(SWV))
    sc = a.score
    corr = {}
    for c in ('raw', 'cc'):
        d = R.filter(pl.col('m_'+c).is_not_null() & pl.col('m_fp').is_not_null())
        corr[c] = {'rows': d.height, 'pearson_margin': float(np.corrcoef(d['m_'+c].to_numpy(), d['m_fp'].to_numpy())[0, 1]) if d.height > 2 else None,
                   'agreement_counts': {f'{t}_{f}': int(((d[c] == float(t)) & (d['fp'] == float(f))).sum()) for t in (True, False) for f in (True, False)}}
    ident_n = R['key'].n_unique()
    rep = {'score': sc, 'eval_only': a.eval_only, 'checkpoints_sha256': ckpt, 'plan': plan, 'pairs': R.height, 'identities': ident_n,
           'paired_vs_fpnet_v5': {c: {'all': paired(c, False), 'disjoint_lt07': paired(c, True)} for c in ('raw', 'cc')},
           'swap': {'v4_decides': {c: swap_sum(SWV, c) for c in ('raw', 'cc')}, 'dev_reported': {c: swap_sum(SWD, c) for c in ('raw', 'cc')}},
           'error_correlation_with_fpnet': corr, 'train_val_gap_per_epoch': hist, 'train_val_gap_at_checkpoint': gap_ck,
           'bootstrap': {'B': a.boot, 'seed': 20261124, 'interval': '90% percentile', 'unit_accuracy': 'identity (paired T1-FPNet)', 'unit_swap': 'formula group'},
           'smoke': a.smoke, 'train_identities': len(keys), 'items': {k: len(v) for k, v in items.items()}}

    def rule(c):
        A_, D_, S_ = rep['paired_vs_fpnet_v5'][c]['all'], rep['paired_vs_fpnet_v5'][c]['disjoint_lt07'], rep['swap']['v4_decides'][c]
        ok = None not in (A_['diff'], D_['diff'], S_['acc']) and S_['pairs'] >= a.min_swaps
        go = bool(ok and D_['diff'] >= .04 and S_['acc'] >= .65 and A_['diff'] >= -.01)
        return {'proceed': go, 'stop': bool(D_['diff'] is not None and D_['diff'] < 0), 'decidable': bool(ok),
                'weak_evidence': bool(go and (D_['ci90'] is None or D_['ci90'][0] <= 0))}
    rep['rule_by_score'] = {c: rule(c) for c in ('raw', 'cc')}
    rep['rule'] = {**rep['rule_by_score'][sc], 'score': sc,
                   'definition': 'paired on the same rows: disjoint (nn<0.70) DEV pair acc T1 - FPNet v5 >= 0.04; swap consistency on the v4-excluded '
                                 f'identities >= 0.65 with >= {a.min_swaps} pairs; all-pairs T1 - FPNet >= -0.01; stop if disjoint T1 < FPNet. '
                                 'weak_evidence = proceed whose disjoint 90% interval includes 0. Decision score fixed by T1-cc (S).'}
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = 'pandas' in sys.modules
    name = 't1v3_eval' if a.eval_only else 't1v3'
    (a.out/f'{name}_config.json').write_text(json.dumps({k: str(v) for k, v in vars(a).items()}, indent=1))
    (a.out/f'{name}_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', rule=rep['rule'], seconds=rep['seconds'])

if __name__ == '__main__':
    sys.exit(main())
