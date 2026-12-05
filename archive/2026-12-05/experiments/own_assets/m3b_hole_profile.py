"""M3b: are the MassBank holes of M3 compatible with deliberate removal of hidden-test identities from train?

Metadata only: no peaks, no test spectra, no labels. Pre-registered in docs/AUDIT_2026-11-19.rst ("M3b").
Nulls: F = host ingestion filter (mass band / adduct / instrument strata with in-train share < 0.80),
N = records newer than the host snapshot (earliest record date > 2025-12-31; contributor fallback).
R = holes - F - N, profiled against the 250 enveda-np-examples and the in-train MassBank control.
"""
from pathlib import Path
import argparse, collections, json, re, sys, time
import ijson
import numpy as np
import polars as pl
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors
RDLogger.DisableLog('rdApp.*')

BANDS = [(0, 200), (200, 480), (480, 800), (800, 1200), (1200, 1e9)]
CUTOFF = '2025-12-31'
MIN_N, LOW = 30, 0.80
DATE_RE = re.compile(r'((?:19|20)\d\d)[-./](\d\d)[-./](\d\d)')


def band(m):
    if m is None:
        return None
    for lo, hi in BANDS:
        if lo <= m < hi:
            return f'{lo}-{int(hi) if hi < 1e8 else "inf"}'
    return None


def first_date(text):
    ds = ['-'.join(g) for g in DATE_RE.findall(str(text))]
    return min(ds) if ds else None


def contributor(acc):
    p = str(acc or '').split('-')
    return p[1] if len(p) >= 3 and p[0] == 'MSBNK' else 'other'


def mol_stats(smiles):
    m = Chem.MolFromSmiles(smiles) if smiles else None
    if m is None:
        return None, None
    return float(Descriptors.ExactMolWt(m)), any(a.GetSymbol() == 'N' for a in m.GetAtoms())


def msp_dates(path):
    """accession -> earliest date found in any key containing 'date' or in Comments (MassBank MSP export)."""
    out, acc, best = {}, None, None
    with path.open(errors='replace') as s:
        for raw in s:
            line = raw.strip()
            if not line:
                if acc and best:
                    out[acc] = best
                acc, best = None, None
                continue
            if ':' not in line:
                continue
            k, v = line.split(':', 1); kl = k.strip().lower()
            if kl == 'db#':
                acc = v.strip()
            elif 'date' in kl or (kl == 'comments' and 'date' in v.lower()):
                d = first_date(v)
                if d and (best is None or d < best):
                    best = d
    if acc and best:
        out[acc] = best
    return out


def stratum_shares(rows, key):
    """identity-level in-train share per stratum value; rows = (ik14, value, in_train)."""
    ids = collections.defaultdict(set); intr = {}
    for ik, v, t in rows:
        ids[v].add(ik); intr[ik] = t
    return {v: (len(s), round(sum(intr[i] for i in s)/len(s), 4)) for v, s in ids.items()}


def main():
    ap = argparse.ArgumentParser()
    for n in ['m3', 'massbank', 'train', 'coconut', 'out']:
        ap.add_argument('--'+n, type=Path, required=True)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=str), flush=True)
    ext = pl.read_parquet(a.m3/'external_records_meta.parquet')
    holes = pl.read_parquet(a.m3/'holes.parquet'); hole_ids = set(holes['ik14'].to_list())
    u = (ext.filter(pl.col('usable') & (pl.col('lib') == 'massbank2026.11'))
         .with_columns(in_train_id=~pl.col('ik14').is_in(list(hole_ids)),
                       contrib=pl.col('acc').map_elements(contributor, return_dtype=pl.String),
                       inst=pl.col('instrument').str.strip_chars().str.to_uppercase()))
    log(stage='inputs', usable_records=u.height, usable_ids=u['ik14'].n_unique(), holes=len(hole_ids))

    # record dates: JSON-LD Dataset fields containing 'date', then MSP
    dates, shown = {}, 0
    with (a.massbank/'MassBank_2026_11.json').open('rb') as s:
        for obj in ijson.items(s, 'item'):
            if obj.get('@type') != 'Dataset':
                continue
            if shown < 2:
                log(stage='json_dataset_keys', keys={k: str(v)[:80] for k, v in obj.items()}); shown += 1
            ds = [first_date(v) for k, v in obj.items() if 'date' in k.lower()]
            ds = [d for d in ds if d]
            if ds:
                dates[obj.get('identifier')] = min(ds)
    msp = msp_dates(a.massbank/'MassBank_2026_11.msp')
    for k, d in msp.items():
        if k not in dates or d < dates[k]:
            dates[k] = d
    u = u.with_columns(date=pl.col('acc').replace_strict(dates, default=None, return_dtype=pl.String))
    date_cov = float(u['date'].is_not_null().mean())
    log(stage='dates', json_or_msp_dated=len(dates), usable_record_coverage=round(date_cov, 4))

    # strata (identity level)
    idt = (u.group_by('ik14').agg(pl.col('mass').first(), pl.col('smiles').first(), pl.col('np').first(), pl.col('in_train_id').first(),
                                  pl.col('date').min().alias('first_date'), pl.col('contrib').unique().alias('contribs'),
                                  pl.col('adduct').unique().alias('adducts'), pl.col('inst').unique().alias('insts'))
           .with_columns(band=pl.col('mass').map_elements(band, return_dtype=pl.String)))
    recs = u.select('ik14', 'adduct', 'inst', 'contrib', 'in_train_id').rows()
    sh_band = stratum_shares(idt.select('ik14', 'band', 'in_train_id').rows(), 'band')
    sh_add = stratum_shares([(r[0], r[1], r[4]) for r in recs], 'adduct')
    sh_inst = stratum_shares([(r[0], r[2], r[4]) for r in recs], 'inst')
    sh_con = stratum_shares([(r[0], r[3], r[4]) for r in recs], 'contrib')
    low = lambda sh: {k for k, (n, s) in sh.items() if n >= MIN_N and s < LOW}
    f_band, f_add, f_inst, f_con = low(sh_band), low(sh_add), low(sh_inst), low(sh_con)
    rec_by_id = collections.defaultdict(list)
    for ik, ad, ins, con, t in recs:
        rec_by_id[ik].append((ad, ins, con))

    # guard (amendment before push): release/modification dates are not creation dates; if most in-train
    # identities look 'newer than the snapshot', the dates cannot separate new from old records -> contributor fallback
    intr_late = float((idt.filter(pl.col('in_train_id'))['first_date'].fill_null('0000') > CUTOFF).mean())
    use_dates = date_cov >= 0.90 and intr_late < 0.50
    log(stage='date_guard', in_train_share_after_cutoff=round(intr_late, 4), use_dates=use_dates)
    F, N = set(), set()
    for r in idt.filter(~pl.col('in_train_id')).iter_rows(named=True):
        ik = r['ik14']; rs = rec_by_id[ik]
        if r['band'] in f_band or all(ad in f_add or ins in f_inst for ad, ins, _ in rs):
            F.add(ik)
        if use_dates:
            if r['first_date'] is not None and r['first_date'] > CUTOFF:
                N.add(ik)
        elif all(con in f_con for _, _, con in rs):
            N.add(ik)
    H = set(idt.filter(~pl.col('in_train_id'))['ik14'].to_list()); R = H - F - N

    # profile: R vs 250 examples vs in-train control
    coconut = set(pl.read_parquet(a.coconut, columns=['raw_key'])['raw_key'].to_list())
    tr = pl.read_parquet(a.train, columns=['ingest_lib', 'inchikey14', 'normalized_smiles', 'precursor_mz'])
    ex = tr.filter(pl.col('ingest_lib') == 'enveda-np-examples').group_by('inchikey14').agg(pl.col('normalized_smiles').first())
    ex_stats = [(k, *mol_stats(s)) for k, s in ex.iter_rows()]

    def prof(rows):   # rows: (ik14, mass, hasN, np)
        ms = [m for _, m, _, _ in rows if m is not None]; hn = [x for _, _, x, _ in rows if x is not None]
        return {'n': len(rows), 'median_mass': round(float(np.median(ms)), 1) if ms else None,
                'coconut_share': round(float(np.mean([bool(x) for *_, x in rows])), 4) if rows else None,
                'n_share': round(float(np.mean(hn)), 4) if hn else None}
    def id_rows(ids_frame):
        out = []
        for r in ids_frame.iter_rows(named=True):
            _, hasn = mol_stats(r['smiles']); out.append((r['ik14'], r['mass'], hasn, r['np']))
        return out
    p_R = prof(id_rows(idt.filter(pl.col('ik14').is_in(list(R)))))
    p_H = prof(id_rows(idt.filter(pl.col('ik14').is_in(list(H)))))
    p_ex = prof([(k, m, n, k in coconut) for k, m, n in ex_stats])
    p_ctl = prof(id_rows(idt.filter(pl.col('in_train_id'))))
    closer = {s: (p_R[s] is not None and abs(p_R[s]-p_ex[s]) < abs(p_R[s]-p_ctl[s])) for s in ('median_mass', 'coconut_share', 'n_share')}
    n_closer = sum(closer.values())
    if len(R) >= 60 and n_closer >= 2:
        decision = 'removal-compatible: propose separate pre-registered LB test (V16 + open-licence hole spectra, strict cosine gate); owner + Codex'
    elif len(R) < 20:
        decision = 'removal not supported in MassBank: H3-MassBank stays closed (GNPS unmeasured)'
    else:
        decision = 'inconclusive: report only, no LB test without owner call'

    years = lambda fr: dict(sorted(collections.Counter((d or 'none')[:4] for d in fr['first_date'].to_list()).items()))
    pq = tr['precursor_mz'].drop_nulls().to_numpy()
    pq_mb = tr.filter(pl.col('ingest_lib') == 'massbank')['precursor_mz'].drop_nulls().to_numpy()
    rep = {'question': 'M3b: MassBank holes - removal vs newer-records vs ingestion-filter (metadata only)',
           'holes': len(H), 'F_filter': len(F), 'N_newer': len(N), 'F_and_N': len(F & N), 'R_removal_compatible': len(R),
           'date_source': 'record dates' if use_dates else 'contributor fallback (date coverage < 0.90 or release-date guard)', 'date_coverage': round(date_cov, 4), 'in_train_share_after_cutoff': round(intr_late, 4),
           'cutoff': CUTOFF, 'filtered_strata': {'band': sorted(f_band), 'adduct': sorted(f_add), 'instrument': sorted(f_inst), 'contributor_low': sorted(f_con)},
           'share_by_band': sh_band, 'share_by_adduct': sh_add,
           'share_by_instrument': dict(sorted(sh_inst.items(), key=lambda kv: -kv[1][0])[:30]),
           'share_by_contributor': dict(sorted(sh_con.items(), key=lambda kv: -kv[1][0])[:40]),
           'holes_by_contributor': dict(collections.Counter(c for r in idt.filter(~pl.col('in_train_id')).iter_rows(named=True) for c in r['contribs']).most_common(30)),
           'first_year_holes': years(idt.filter(~pl.col('in_train_id'))), 'first_year_in_train': years(idt.filter(pl.col('in_train_id'))),
           'R_by_band': dict(collections.Counter(idt.filter(pl.col('ik14').is_in(list(R)))['band'].to_list())),
           'profile': {'R': p_R, 'all_holes': p_H, 'enveda_examples': p_ex, 'in_train_control': p_ctl}, 'closer_to_examples': closer,
           'train_precursor_mz': {'p50': float(np.quantile(pq, .5)), 'p99': float(np.quantile(pq, .99)), 'max': float(pq.max())},
           'train_massbank_precursor_mz': {'p50': float(np.quantile(pq_mb, .5)), 'p99': float(np.quantile(pq_mb, .99)), 'max': float(pq_mb.max())} if len(pq_mb) else None,
           'decision_rule': 'R>=60 and closer on >=2/3 -> propose LB test; R<20 -> closed; else inconclusive (AUDIT M3b, 24-11 07:40 UTC)',
           'decision': decision, 'pandas_imported': 'pandas' in sys.modules, 'seconds': round(time.monotonic()-t0, 1)}
    idt.filter(pl.col('ik14').is_in(list(R))).write_parquet(a.out/'r_holes.parquet')
    (a.out/'m3b_report.json').write_text(json.dumps(rep, indent=2, default=str)); print(json.dumps(rep, indent=2, default=str), flush=True)
    assert not rep['pandas_imported']


if __name__ == '__main__':
    main()
