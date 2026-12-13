"""CAT27 v2 step 2a: training identities, exclusions, labels and spectrum features. PREREG_CAT27_V2.md section 3.
Claude, 10-12-2026. Polars + numpy + scipy only (no pandas).

Stages (run in order):
  ids       identity table from train.parquet with exclusion reasons; split_v4 self-check; writes to_label.parquet
            (column cand_smiles) for cat27_label_candidates.py
  features  after labelling: sample <= 20 spectra per training identity, build sparse features for training and for the
            R3DEV / R3TRAIN frames (all spectra of every view)
Usage: cat27_build.py ids --work DIR
       cat27_build.py features --work DIR --cats DIR/cand_categories_cat27v2.parquet [--smoke 20000]"""
import argparse, hashlib, json, sys, time
from pathlib import Path
import numpy as np
import polars as pl
import pyarrow as pa
import scipy.sparse as sp

TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
FRAMES = {'r3dev': Path('/media/knight2/claude-data/knight1/finalist_replay_20261209/inputs'),
          'r3train': Path('/media/knight2/claude-data/knight1/five_mart_20261210/frame_r3train')}
E5FULL = Path('/media/knight2/claude-data/knight1/joint_matrix_20261206/e5full')
FRESH = Path('/mnt/pmem1/casmi26/submit_repo/reports/fresh_np_manifest/fresh_np_manifest.parquet')   # key column only
VALMAN = Path('/mnt/pmem1/casmi26/data/ensemble_assets/validation_manifest.parquet')
AUDIT = Path('/mnt/pmem1/casmi26/runs/r3/audit_keys.json')
SEED, MAX_SPEC = 20261210, 20

# ---- fixed feature definitions (written before any fit) ----
NB_FRAG, NB_LOSS = 1001, 501                      # 1-Da fragment bins 0..1000, neutral-loss bins 0..500
ADDUCTS = ['[M+H]+', '[M-H]-', '[2M+Na]+', '[M+Na]+', '[2M+H]+', '[M+NH4]+', '[M+Cl]-', '[M-H2O+H]+', '[M+K]+', '[M]+',
           '[M+HCOO]-', '[M-H2O-H]-', '[2M-H]-']
ADDUCT_SHIFT = {'[M+H]+': (1, 1.007276), '[M-H]-': (1, -1.007276), '[2M+Na]+': (2, 22.989218), '[M+Na]+': (1, 22.989218),
                '[2M+H]+': (2, 1.007276), '[M+NH4]+': (1, 18.033823), '[M+Cl]-': (1, 34.969402),
                '[M-H2O+H]+': (1, 1.007276 - 18.010565), '[M+K]+': (1, 38.963158), '[M]+': (1, -0.000549),
                '[M+HCOO]-': (1, 44.998201), '[M+FA-H]-': (1, 44.998201), '[M-H2O-H]-': (1, -1.007276 - 18.010565),
                '[2M-H]-': (2, -1.007276)}
INSTR = ['tims', 'orbi', 'qtof', 'other']
DIAG_IONS = sorted([184.0733, 104.1070, 86.0964, 98.9842, 136.0618, 152.0567, 112.0505, 113.0346, 127.0502, 91.0542,
                    77.0386, 105.0335, 121.0284, 147.0441, 163.0390, 153.0182, 137.0233, 85.0284, 127.0390, 145.0495,
                    163.0601, 204.0867, 138.0550, 72.0808, 70.0651, 120.0808, 136.0757, 159.0917, 110.0713, 30.0338,
                    44.0495, 58.0651, 69.0699, 81.0699, 95.0855, 109.1012, 119.0855, 133.1012, 145.1012, 159.1168,
                    96.9696, 78.9591, 79.9574, 96.9601, 152.9958, 140.0118, 241.0119, 255.2330, 281.2486, 283.2643,
                    279.2330, 303.2330, 59.0139, 71.0139, 89.0244, 101.0244, 113.0244, 119.0350, 161.0455, 179.0561])
DIAG_LOSSES = sorted([18.0106, 17.0265, 27.9949, 43.9898, 46.0055, 15.0235, 162.0528, 146.0579, 132.0423, 176.0321,
                      79.9568, 97.9769, 183.0660, 141.0191, 59.0735, 42.0106, 60.0211, 56.0626, 30.0106, 28.0313,
                      35.9767, 79.9262, 63.9619, 44.0262, 74.0368, 120.0423, 308.1107, 324.1056, 204.0899, 87.0320])
TOL = 0.01
SCALARS = ['pmz', 'neutral_mass', 'mass_frac', 'kmd', 'pos_mode', 'ce_ev', 'log_npeaks', 'entropy', 'bp_loss',
           'prec_remaining', 'frag_md_mean', 'frag_md_max', 'frag_md_min', 'max_frag_ratio', 'n_above_prec']
COLS = (SCALARS + [f'add={a}' for a in ADDUCTS] + ['add=other'] + [f'inst={i}' for i in INSTR]
        + [f'frag{i}' for i in range(NB_FRAG)] + [f'loss{i}' for i in range(NB_LOSS)]
        + [f'ion{x:.4f}' for x in DIAG_IONS] + [f'nl{x:.4f}' for x in DIAG_LOSSES])


def h(t):
    return int.from_bytes(hashlib.sha256(t.encode()).digest()[:8], 'big')


def split_v4(k):      # copied from /mnt/pmem1/casmi26/runs/r3/code/r3_manifest.py
    r = h(k + 'np-v4') % 100
    return 'DEV' if r < 15 else 'HOLDOUT' if r < 30 else 'TRAIN'


def inst_group(s):
    s = (s or '').lower()
    return 'tims' if 'tims' in s else 'orbi' if ('orbitrap' in s or 'qft' in s or 'itft' in s or s.endswith('ft')) else 'qtof' if 'tof' in s else 'other'


def listcol(tbl, name):
    arr = tbl.column(name).combine_chunks()
    if isinstance(arr, pa.ChunkedArray):
        arr = pa.concat_arrays(arr.chunks)
    off = arr.offsets.to_numpy().astype(np.int64)
    return arr.flatten().to_numpy(zero_copy_only=False).astype(np.float64), off - off[0]


def features(tbl):
    """Sparse feature matrix (CSR, float32) for a pyarrow table in the train/test spectrum layout."""
    n = tbl.num_rows
    pmz = np.asarray(tbl.column('precursor_mz').to_numpy(zero_copy_only=False), dtype=np.float64)
    add = tbl.column('adduct').to_pylist(); mode = tbl.column('ionization_mode').to_pylist(); inst = tbl.column('instrument_type').to_pylist()
    ce_col = tbl.column('collision_energy_ev')
    if pa.types.is_list(ce_col.type) or pa.types.is_large_list(ce_col.type):
        cev, ceo = listcol(tbl, 'collision_energy_ev'); cnt = np.diff(ceo)
        cev = np.nan_to_num(cev, nan=0.0); sums = np.bincount(np.repeat(np.arange(n), cnt), weights=cev, minlength=n)
        ce = np.where(cnt > 0, sums / np.maximum(cnt, 1), np.nan)
    else:
        ce = np.asarray(ce_col.to_numpy(zero_copy_only=False), dtype=np.float64)
    mz, off = listcol(tbl, 'ms2_mzs'); it, off2 = listcol(tbl, 'ms2_normalized_intensities')
    assert np.array_equal(off, off2), 'mz/intensity list lengths differ'
    npk = np.diff(off); rid = np.repeat(np.arange(n), npk)
    it = np.clip(np.nan_to_num(it, nan=0.0), 0, None)
    tot = np.bincount(rid, weights=it, minlength=n)
    w = np.sqrt(it)
    # scalars
    mult = np.array([ADDUCT_SHIFT.get(a, (np.nan, np.nan))[0] for a in add], dtype=float)
    shift = np.array([ADDUCT_SHIFT.get(a, (np.nan, np.nan))[1] for a in add], dtype=float)
    M = (pmz - shift) / mult
    kmd = np.round(M * 14 / 14.01565) - M * 14 / 14.01565
    p = np.where(tot[rid] > 0, it / np.maximum(tot[rid], 1e-12), 0)
    ent = -np.bincount(rid, weights=np.where(p > 0, p * np.log(np.maximum(p, 1e-12)), 0), minlength=n)
    bp_loss = np.full(n, np.nan); prem = np.zeros(n)
    if mz.size:
        o = np.lexsort((-it, rid)); first = np.r_[True, rid[o][1:] != rid[o][:-1]]
        bp_loss[rid[o][first]] = pmz[rid[o][first]] - mz[o][first]
        near = np.abs(mz - pmz[rid]) <= 0.02
        np.maximum.at(prem, rid[near], it[near])
    md = mz - np.rint(mz); wsum = np.bincount(rid, weights=w, minlength=n)
    md_mean = np.where(wsum > 0, np.bincount(rid, weights=w * md, minlength=n) / np.maximum(wsum, 1e-12), np.nan)
    md_max = np.full(n, np.nan); md_min = np.full(n, np.nan); mx = np.zeros(n)
    if mz.size:
        md_max = np.full(n, -np.inf); np.maximum.at(md_max, rid, md); md_max[npk == 0] = np.nan
        md_min = np.full(n, np.inf); np.minimum.at(md_min, rid, md); md_min[npk == 0] = np.nan
        np.maximum.at(mx, rid, mz)
    n_above = np.bincount(rid, weights=(mz > pmz[rid] + 0.5).astype(float), minlength=n)
    sc = np.column_stack([pmz, M, M - np.floor(M), kmd, np.array([1.0 if (m or '').lower().startswith('pos') else 0.0 for m in mode]),
                          ce, np.log1p(npk), ent, bp_loss, prem, md_mean, md_max, md_min, np.where(pmz > 0, mx / pmz, np.nan), n_above])
    ai = np.array([ADDUCTS.index(a) if a in ADDUCTS else len(ADDUCTS) for a in add])
    ii = np.array([INSTR.index(inst_group(s)) for s in inst])
    base = len(SCALARS)
    # sparse parts: (row, col, value) triples, max-deduplicated
    r_l, c_l, v_l = [], [], []
    sr, scc = np.nonzero(~np.isnan(sc) & (sc != 0))
    r_l.append(sr); c_l.append(scc); v_l.append(sc[sr, scc])
    r_l.append(np.arange(n)); c_l.append(base + ai); v_l.append(np.ones(n))
    r_l.append(np.arange(n)); c_l.append(base + len(ADDUCTS) + 1 + ii); v_l.append(np.ones(n))
    c0 = base + len(ADDUCTS) + 1 + len(INSTR)
    fb = np.rint(mz).astype(np.int64); keep = (fb >= 0) & (fb < NB_FRAG)
    r_l.append(rid[keep]); c_l.append(c0 + fb[keep]); v_l.append(w[keep])
    loss = pmz[rid] - mz; lb = np.rint(loss).astype(np.int64); keep = (loss > 0.5) & (lb < NB_LOSS)
    r_l.append(rid[keep]); c_l.append(c0 + NB_FRAG + lb[keep]); v_l.append(w[keep])
    c1 = c0 + NB_FRAG + NB_LOSS
    for vals, ref, cbase in ((mz, np.array(DIAG_IONS), c1), (loss, np.array(DIAG_LOSSES), c1 + len(DIAG_IONS))):
        j = np.clip(np.searchsorted(ref, vals), 1, len(ref) - 1)
        j = np.where(np.abs(vals - ref[j - 1]) <= np.abs(vals - ref[j]), j - 1, j)
        hit = np.abs(vals - ref[j]) <= TOL
        r_l.append(rid[hit]); c_l.append(cbase + j[hit]); v_l.append(w[hit])
    r = np.concatenate(r_l); c = np.concatenate(c_l); v = np.concatenate(v_l).astype(np.float64)
    key = r.astype(np.int64) * len(COLS) + c
    o = np.lexsort((-v, key)); key, v = key[o], v[o]; first = np.r_[True, key[1:] != key[:-1]] if key.size else np.zeros(0, bool)
    key, v = key[first], v[first]
    X = sp.csr_matrix((v.astype(np.float32), (key // len(COLS), key % len(COLS))), shape=(n, len(COLS)))
    return X


def stage_ids(a):
    t0 = time.time(); W = a.work; W.mkdir(parents=True, exist_ok=True)
    tr = pl.scan_parquet(TRAIN).select('inchikey14', 'normalized_smiles').collect()
    ids = (tr.group_by('inchikey14', 'normalized_smiles').len().sort(['inchikey14', 'len'], descending=[False, True])
             .group_by('inchikey14', maintain_order=True).agg(pl.col('normalized_smiles').first().alias('smiles'), pl.col('len').sum().alias('n_spectra')))
    r3 = set()
    for p in sorted(E5FULL.glob('r3_p*_universe.parquet')):
        r3 |= set(pl.read_parquet(p, columns=['key'])['key'].to_list())
    fresh_e5 = set()
    for p in sorted(E5FULL.glob('FRESHDEV_*_universe.parquet')):
        fresh_e5 |= set(pl.read_parquet(p, columns=['key'])['key'].to_list())
    frame_keys = {t: set(pl.read_parquet(d / 'views.parquet', columns=['key'])['key'].to_list()) for t, d in FRAMES.items()}
    fresh_all = set(pl.read_parquet(FRESH, columns=['key'])['key'].to_list())          # FRESHDEV + CONFIRM, key column only
    val = set(pl.read_parquet(VALMAN, columns=['inchikey14'])['inchikey14'].to_list()); aud = set(json.loads(AUDIT.read_text()))
    # self-check of the R3 hash without opening R3HOLD
    chk = {t: {s: sum(split_v4(k) == s for k in ks) for s in ('DEV', 'HOLDOUT', 'TRAIN')} for t, ks in frame_keys.items()}
    ok = chk['r3dev']['DEV'] == len(frame_keys['r3dev']) and chk['r3train']['TRAIN'] == len(frame_keys['r3train'])
    print('split_v4 self-check', chk, 'ok' if ok else 'FAILED')
    if not ok:
        sys.exit('split_v4 self-check failed: salt or key mismatch; stop (PREREG section 1)')
    keys = ids['inchikey14'].to_list(); spl = [split_v4(k) for k in keys]
    reason = []
    for k, s in zip(keys, spl):
        reason.append('hash_' + s.lower() if s != 'TRAIN' else 'r3_cohort' if k in r3 or k in frame_keys['r3dev'] or k in frame_keys['r3train']
                      else 'fresh_or_confirm' if k in fresh_all or k in fresh_e5 else 'validation_or_audit' if k in val or k in aud else 'train')
    ids = ids.with_columns(pl.Series('split_v4', spl), pl.Series('reason', reason))
    ids.write_parquet(W / 'train_ids.parquet')
    truth = pl.concat([pl.read_parquet(d / 'acquisitions.parquet', columns=['normalized_smiles']) for d in FRAMES.values()])
    to_label = pl.concat([ids.filter(pl.col('reason') == 'train').select(pl.col('smiles').alias('cand_smiles')),
                          truth.select(pl.col('normalized_smiles').alias('cand_smiles'))]).unique()
    to_label.write_parquet(W / 'to_label.parquet')
    rec = {'identities': ids.height, 'by_reason': dict(ids.group_by('reason').len().rows()), 'split_v4_selfcheck': chk,
           'r3_universe_keys': len(r3), 'freshdev_e5_keys': len(fresh_e5), 'fresh_manifest_keys_read_key_column_only': len(fresh_all),
           'validation_keys': len(val), 'audit_keys': len(aud), 'smiles_to_label': to_label.height,
           'note': 'R3HOLD never read: excluded through the split_v4 hash. CONFIRM: only the key column of the fresh manifest was read, for exclusion.',
           'seconds': round(time.time() - t0, 1)}
    (W / 'ids_receipt.json').write_text(json.dumps(rec, indent=1)); print(json.dumps(rec))


def stage_features(a):
    t0 = time.time(); W = a.work
    cats = pl.read_parquet(a.cats, columns=['smiles', 'cat27_id']).unique('smiles')
    ids = pl.read_parquet(W / 'train_ids.parquet').filter(pl.col('reason') == 'train').join(cats, on='smiles', how='left')
    ids = ids.filter(pl.col('cat27_id').is_not_null() & (pl.col('cat27_id') >= 0))
    rng = np.random.default_rng(SEED)
    inner_val = {k for k in ids['inchikey14'].to_list() if h(k + 'cat27v2-inner') % 10 == 0}
    tr = pl.scan_parquet(TRAIN).with_row_index('row').select('row', 'inchikey14').collect()
    tr = tr.join(ids.select('inchikey14', 'cat27_id'), on='inchikey14', how='inner')
    tr = tr.with_columns(pl.Series('u', rng.random(tr.height))).with_columns(pl.col('u').rank('ordinal').over('inchikey14').alias('k'))
    tr = tr.filter(pl.col('k') <= MAX_SPEC)
    if a.smoke:
        tr = tr.sample(n=min(a.smoke, tr.height), seed=SEED)
    tr = tr.with_columns(pl.len().over('inchikey14').alias('n_id')).sort('row')
    cols = ['precursor_mz', 'adduct', 'ionization_mode', 'instrument_type', 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities']
    spec = (pl.scan_parquet(TRAIN).with_row_index('row').select(['row'] + cols)
              .join(tr.lazy().select('row'), on='row', how='semi').collect().sort('row'))
    assert spec['row'].to_list() == tr['row'].to_list()
    X = features(spec.to_arrow())
    meta = tr.select('row', 'inchikey14', 'cat27_id', (1.0 / pl.col('n_id')).alias('weight'),
                     pl.col('inchikey14').is_in(list(inner_val)).alias('inner_val'))
    sp.save_npz(W / 'X_train.npz', X); meta.write_parquet(W / 'meta_train.parquet')
    for t, d in FRAMES.items():
        dt = pl.read_parquet(d / 'dev_test.parquet')
        Xe = features(dt.to_arrow()); sp.save_npz(W / f'X_{t}.npz', Xe)
        dt.select('molecule_id', 'spectrum_id').write_parquet(W / f'meta_{t}.parquet')
    rec = {'train_spectra': X.shape[0], 'train_identities': meta['inchikey14'].n_unique(), 'inner_val_identities': int(meta.filter('inner_val')['inchikey14'].n_unique()),
           'n_features': X.shape[1], 'nnz_per_row': round(X.nnz / max(X.shape[0], 1), 1), 'smoke': a.smoke,
           'category_counts_identities': dict(sorted(meta.unique('inchikey14').group_by('cat27_id').len().rows())), 'seconds': round(time.time() - t0, 1)}
    (W / 'features_receipt.json').write_text(json.dumps(rec, indent=1, default=str)); (W / 'feature_names.json').write_text(json.dumps(COLS))
    print(json.dumps({k: v for k, v in rec.items() if k != 'category_counts_identities'}))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('stage', choices=['ids', 'features']); ap.add_argument('--work', type=Path, required=True)
    ap.add_argument('--cats', type=Path); ap.add_argument('--smoke', type=int, default=0)
    a = ap.parse_args()
    assert 'pandas' not in sys.modules
    {'ids': stage_ids, 'features': stage_features}[a.stage](a)
