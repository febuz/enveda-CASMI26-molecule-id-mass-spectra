"""Build CAS9 training files with extra public spectra for NEW identities only (Claude 2-12, owner: dose-response on data breadth, class 3).

Sources: GNPS ALL_GNPS_NO_PROPOGATED (parsed by parse_gnps_all.py) and MassSpecGym (MIT compilation).
Policy (ASSET_PROVENANCE, owner 1-12): NIST and NC sources excluded; unlicensed public records allowed; manifest required.
Leakage guards, all applied before dose selection:
  - drop identities in the competition train set (only breadth is added, so the effect is attributable to new identities);
  - drop the 3,110 FPNet exclusions, every FRESHDEV / NP-DEV / BLIND group key and the inchikey14 of their rows;
  - drop identities whose fpval hash falls in dev_sel (0) or blind (1, 2), so dev_sel and blind stay exactly as in C0.
Dose subsets are nested: identity in dose p  <=>  h64(key+'dose') % 100 < p.
Output: <OUT>/train_plus_d<p>.parquet (train rows first, unchanged order, then extra rows) + manifest.json.
"""
import hashlib, json, os, sys, time
from multiprocessing import Pool
import numpy as np
import pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc

R = '/mnt/pmem1/casmi26'
TRAIN = '/home/knight2/casmi26/data/train.parquet'
EXCL = '/home/knight2/casmi26/data/v6/out/fpnet_excluded_identities.json'
GNPS = os.environ.get('GNPS_PQS', f'{R}/research_ext/cas9_extra/gnps_all.parquet,{R}/research_ext/cas9_extra/gnps_extra.parquet')
MSG = f'{R}/research_ext/cas9_data/msg/MassSpecGym.tsv'
OUT = os.environ.get('EXTRA_OUT', f'{R}/research_ext/cas9_extra')
DOSES = [int(x) for x in os.environ.get('DOSES', '25,50,100').split(',')]
# GNPS libraries that are imported third-party collections (NIST / NC / per-record licences, or already in train via massbank/mona)
BAD_LIB = ('NIST', 'HMDB', 'MASSBANK', 'MONA', 'RESPECT', 'DRUGS-OF-ABUSE', 'CASMI', 'DEREPLICATOR')   # substring match on GNPS library name
# BMDMS-NP: Zenodo 8295963 states no licence (access 'restricted'); public on GNPS -> allowed under owner rule 1-12 (no licence OK; NC/NIST not). Flagged in manifest.
FLAG_LIB = {'BMDMS-NP': 'no stated licence (Zenodo 8295963 restricted); public via GNPS; owner rule 1-12'}
MAX_PREC = 1500.0
t0 = time.time()


def h64(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')


def norm_adduct(a, mode):
    a = (a or '').strip().replace(' ', '')
    if not a:
        return '[M+H]+' if mode == 'positive' else '[M-H]-'
    if a.startswith('['):
        return a
    sign = '+' if mode == 'positive' else '-'
    if a.endswith('+') or a.endswith('-'):
        return '[' + a[:-1] + ']' + a[-1]
    return '[' + a + ']' + sign


def norm_instr(s):
    s = (s or '').lower()
    if 'tims' in s:
        return 'timsTOF'
    if 'orbitrap' in s or 'exactive' in s or 'q-exactive' in s or 'hcd' in s:
        return 'Orbitrap'
    if 'qtof' in s or 'q-tof' in s or 'qq-tof' in s or 'q tof' in s or 'maxis' in s or 'impact' in s:
        return 'qTof'
    if 'ft' in s:
        return 'Hybrid FT'
    if 'tof' in s:
        return 'ToF'
    if 'trap' in s or s.startswith('it') or 'lcq' in s or 'ltq' in s:
        return 'Ion Trap'
    return None


def canon(smi):
    """RDKit sanitize -> canonical tautomer SMILES, inchikey14, formula, heavy-atom check. None if invalid."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    try:
        m = Chem.MolFromSmiles(smi)
        if m is None or m.GetNumHeavyAtoms() < 3:
            return None
        if len(Chem.GetMolFrags(m)) > 1:   # salts / mixtures: keep the largest fragment
            m = rdMolStandardize.LargestFragmentChooser().choose(m)
        te = rdMolStandardize.TautomerEnumerator(); te.SetMaxTautomers(200); te.SetMaxTransforms(200)
        mt = te.Canonicalize(m)
        ik = Chem.MolToInchiKey(m)
        if not ik:
            return None
        return Chem.MolToSmiles(mt), ik[:14], rdMolDescriptors.CalcMolFormula(m)
    except Exception:
        return None


def main():
    excl = set(json.load(open(EXCL)))
    tr = pq.read_table(TRAIN, columns=['inchikey14'])
    train_ids = set(pc.unique(tr['inchikey14']).to_pylist())
    oos = set()
    oos_rows = []
    for g in ('groups_eval0.parquet', 'groups_eval1.parquet', 'groups_npdev.parquet', 'groups_blind.parquet'):
        t = pq.read_table(f'{R}/src/{g}').to_pylist()
        for r in t:
            oos.add(str(r['key'])[:14]); oos_rows += [int(x) for x in r['rows']]
    ik_all = tr['inchikey14'].to_numpy(zero_copy_only=False)
    oos |= set(ik_all[np.array(sorted(set(oos_rows)))].tolist())
    print(f'train ids {len(train_ids):,} excl {len(excl):,} oos keys {len(oos):,}', flush=True)

    recs = []   # (source, lib, smiles, mode, adduct, instr, prec, mzs, ints, ce)
    g = pa.concat_tables([pq.read_table(f) for f in GNPS.split(',')], promote_options='default')
    libs = g['library'].to_pylist(); n_bad = 0
    for i, row in enumerate(g.to_pylist()):
        lib = (row['library'] or '').upper()
        if any(b in lib for b in BAD_LIB) or 'PROPOGATED' in lib or 'PROPAGATED' in lib:
            n_bad += 1; continue
        if str(row['ms_level']).strip() not in ('2', '2.0', ''):
            continue
        mode = (row['ion_mode'] or '').strip().lower()
        mode = 'positive' if mode.startswith('pos') else 'negative' if mode.startswith('neg') else None
        smi = (row['smiles'] or '').strip()
        if mode is None or len(smi) < 3 or smi.upper() in ('N/A', 'NA', ' '):
            continue
        recs.append(('gnps', row['library'], smi, mode, norm_adduct(row['adduct'], mode), norm_instr(row['instrument']), row['precursor_mz'], row['mzs'], row['ints'], None))
    print(f'gnps kept {len(recs):,} (library-excluded {n_bad:,})', flush=True)
    del g
    import csv
    csv.field_size_limit(1 << 30)
    n_msg = 0
    with open(MSG) as fh:
        for row in csv.DictReader(fh, delimiter='\t'):
            mode = 'positive' if row['adduct'].endswith('+') else 'negative'
            try:
                mz = [float(x) for x in row['mzs'].split(',')]; it = [float(x) for x in row['intensities'].split(',')]
                ce = float(row['collision_energy']) if row['collision_energy'] not in ('', 'nan', 'None') else None
            except ValueError:
                continue
            recs.append(('massspecgym', 'MSG', row['smiles'], mode, row['adduct'], norm_instr(row['instrument_type']), float(row['precursor_mz']), mz, it, ce)); n_msg += 1
    print(f'msg kept {n_msg:,} | total {len(recs):,} ({time.time()-t0:.0f}s)', flush=True)

    uniq = sorted({r[2] for r in recs})
    with Pool(int(os.environ.get('NPROC', '24'))) as p:
        can = dict(zip(uniq, p.map(canon, uniq, chunksize=500)))
    print(f'canonicalised {len(uniq):,} smiles, valid {sum(v is not None for v in can.values()):,} ({time.time()-t0:.0f}s)', flush=True)

    cols = {k: [] for k in ('ingest_lib', 'normalized_smiles', 'inchikey14', 'molecular_formula', 'adduct', 'ionization_mode', 'precursor_mz', 'instrument_type', 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities', 'extra_lib')}
    drop = {'invalid': 0, 'in_train': 0, 'excluded_or_oos': 0, 'dev_or_blind_hash': 0, 'peaks_or_mass': 0}
    for src, lib, smi, mode, add, ins, prec, mz, it, ce in recs:
        c = can.get(smi)
        if c is None:
            drop['invalid'] += 1; continue
        s2, k, f = c
        if k in train_ids:
            drop['in_train'] += 1; continue
        if k in excl or k in oos:
            drop['excluded_or_oos'] += 1; continue
        if h64(k + 'fpval') % 100 in (0, 1, 2):
            drop['dev_or_blind_hash'] += 1; continue
        mz = np.asarray(mz, float); it = np.asarray(it, float)
        ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz > 0)
        if not (prec and 50 < prec <= MAX_PREC) or ok.sum() < 3:
            drop['peaks_or_mass'] += 1; continue
        mz, it = mz[ok], it[ok]; it = it / it.max()
        cols['ingest_lib'].append(src); cols['extra_lib'].append(str(lib)); cols['normalized_smiles'].append(s2); cols['inchikey14'].append(k)
        cols['molecular_formula'].append(f); cols['adduct'].append(add); cols['ionization_mode'].append(mode); cols['precursor_mz'].append(float(prec))
        cols['instrument_type'].append(ins); cols['collision_energy_ev'].append([ce] if ce is not None else []); cols['ms2_mzs'].append(mz.tolist()); cols['ms2_normalized_intensities'].append(it.tolist())
    ex = pa.table(cols)
    new_ids = sorted(set(cols['inchikey14']))
    print(f'extra rows {ex.num_rows:,} new identities {len(new_ids):,} drops {drop} ({time.time()-t0:.0f}s)', flush=True)
    pq.write_table(ex, f'{OUT}/extra_all.parquet', compression='zstd')

    base = pq.read_table(TRAIN, columns=[c for c in cols if c != 'extra_lib'])
    man = {'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'train': TRAIN, 'sources': {'gnps': GNPS, 'msg': MSG},
           'bad_lib_substrings': BAD_LIB, 'drops': drop, 'extra_rows': ex.num_rows, 'new_identities': len(new_ids), 'doses': {}}
    exk = ex.column('inchikey14').to_numpy(zero_copy_only=False)
    for p in DOSES:
        keep_ids = {k for k in new_ids if h64(k + 'dose') % 100 < p}
        mask = np.isin(exk, list(keep_ids))
        sub = ex.filter(pa.array(mask)).drop(['extra_lib']).cast(base.schema)
        merged = pa.concat_tables([base, sub])
        fn = f'{OUT}/train_plus_d{p}.parquet'
        pq.write_table(merged, fn, compression='zstd', row_group_size=131072)
        h = hashlib.sha256(open(fn, 'rb').read()).hexdigest()
        man['doses'][p] = {'file': fn, 'sha256': h, 'extra_rows': int(mask.sum()), 'extra_identities': len(keep_ids), 'total_rows': merged.num_rows}
        print(f'dose {p}: +{int(mask.sum()):,} rows / +{len(keep_ids):,} ids -> {fn} ({time.time()-t0:.0f}s)', flush=True)
    by_lib = pc.value_counts(ex['extra_lib']).to_pylist()
    man['extra_rows_by_library'] = {d['values']: d['counts'] for d in by_lib}
    man['flagged_libraries'] = FLAG_LIB
    json.dump(man, open(f'{OUT}/manifest.json', 'w'), indent=1)
    print('done', flush=True)


if __name__ == '__main__':
    main()
