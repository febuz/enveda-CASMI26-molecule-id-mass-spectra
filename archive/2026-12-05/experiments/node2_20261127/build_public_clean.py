"""Clean public spectral set from primary sources (Claude, 28-11; owner decision 14:40Z: public sets may be used when they are
commercially usable per record and NIST-free). Polars/numpy/RDKit only, no pandas.

Inputs (research_ext/primary, with SOURCES.txt and SHA256SUMS):
  - MassBank-data release 2026.11: MassBank.json (schema.org record metadata with the licence per accession) and
    MassBank_NISTformat.msp, saved as MassBank.msp (MSP *file format*; MassBank's own records, no NIST content);
  - GNPS MULTIPLEX-SYNTHESIS-LIBRARY partitions 1-6 (.mgf; GNPS deposited spectra, CC0).
Rules:
  - allowed licences: CC0, CC BY, CC BY-SA, dl-de/by-2-0; anything else (NC, NC-SA, unknown, missing) is excluded (V1/V4);
  - NIST guard: a record is dropped when any metadata text mentions NIST outside the MSP format name (V3);
  - MS2 only; a structure (SMILES or InChI) that RDKit can parse; identity = stereo-free InChIKey14 computed by RDKit;
  - flags, not drops, for evaluation hygiene: in_holdout (FRESHDEV + NP-DEV keys of L350F), in_excl (3,110 v7 exclusions),
    in_fpval (h64(ik14+'fpval') % 100 < 3); consumers must drop these rows for training;
  - per row: source, accession, licence, provenance file + sha256.
Outputs: ext_clean/spectra.parquet (peaks as list columns), ext_clean/manifest.json (sources, checksums, counts, exclusions).
Usage: python3 build_public_clean.py --workers 72"""
from __future__ import annotations
import argparse, hashlib, json, re, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
assert 'pandas' not in sys.modules
T0 = time.monotonic()
ALLOWED = {'CC0', 'CC BY', 'CC BY-SA', 'dl-de/by-2-0'}


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}), flush=True)


def lic_code(url):
    u = (url or '').lower()
    if not u:
        return 'missing'
    if 'publicdomain/zero' in u or u.endswith('cc0'):
        return 'CC0'
    if 'dl-de/by-2-0' in u or 'dl-de-by-2.0' in u:
        return 'dl-de/by-2-0'
    m = re.search(r'creativecommons\.org/licenses/([a-z-]+)/', u + '/')
    return {'by': 'CC BY', 'by-sa': 'CC BY-SA', 'by-nc': 'CC BY-NC', 'by-nc-sa': 'CC BY-NC-SA', 'by-nd': 'CC BY-ND', 'by-nc-nd': 'CC BY-NC-ND'}.get(m.group(1), 'other:'+u) if m else 'other:'+u


def fnum(v):
    try:
        x = float(str(v).split()[0]); return x if x > 0 else None
    except (ValueError, IndexError):
        return None


def h64(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')


def ident(job):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*'); out = []
    for smi, inchi in job:
        m = Chem.MolFromSmiles(smi) if smi else None
        if m is None and inchi:
            m = Chem.MolFromInchi(inchi)
        if m is None:
            out.append((None, None)); continue
        Chem.RemoveStereochemistry(m)
        try:
            out.append((Chem.MolToInchiKey(m)[:14], Chem.MolToSmiles(m, isomericSmiles=False)))
        except Exception:
            out.append((None, None))
    return out


def parse_msp(p):
    rec, peaks, inpk = {}, [], False
    for line in open(p, encoding='utf-8', errors='replace'):
        line = line.rstrip('\n')
        if not line.strip():
            if rec:
                rec['peaks'] = peaks; yield rec
            rec, peaks, inpk = {}, [], False; continue
        if inpk:
            parts = line.split()
            if len(parts) >= 2:
                peaks.append((float(parts[0]), float(parts[1])))
            continue
        k, _, v = line.partition(':'); k = k.strip(); v = v.strip()
        if k.lower() == 'num peaks':
            inpk = True
        elif k in rec and k == 'Synon':
            continue
        else:
            rec[k] = v
    if rec:
        rec['peaks'] = peaks; yield rec


def parse_mgf(p):
    rec, peaks = None, []
    for line in open(p, encoding='utf-8', errors='replace'):
        line = line.strip()
        if line == 'BEGIN IONS':
            rec, peaks = {}, []
        elif line == 'END IONS':
            if rec is not None:
                rec['peaks'] = peaks; yield rec
            rec = None
        elif rec is not None and line:
            if line[0].isdigit():
                parts = line.split()
                if len(parts) >= 2:
                    peaks.append((float(parts[0]), float(parts[1])))
            else:
                k, _, v = line.partition('='); rec[k.strip()] = v.strip()


def nist_hit(rec, keys):
    return any('nist' in str(rec.get(k, '')).lower() for k in keys)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--root', type=Path, default=Path('/mnt/pmem1/casmi26'))
    ap.add_argument('--workers', type=int, default=72); a = ap.parse_args()
    P = a.root/'research_ext/primary'; OUT = a.root/'ext_clean'; OUT.mkdir(exist_ok=True)
    sha = dict(reversed(l.split()) for l in (P/'SHA256SUMS').read_text().splitlines() if l.strip())
    excl_reason = Counter(); rows = []
    # MassBank: licence per accession from the JSON metadata, peaks from the MSP
    meta = json.loads((P/'MassBank.json').read_text())
    lic = {d['identifier']: d.get('license') for d in meta if d.get('@type') == 'Dataset' and d.get('identifier')}
    log(stage='massbank_json', datasets=len(lic), licences=dict(Counter(lic_code(v) for v in lic.values()).most_common()))
    for r in parse_msp(P/'MassBank.msp'):
        acc = r.get('DB#'); code = lic_code(lic.get(acc))
        if code not in ALLOWED:
            excl_reason['massbank_licence:'+code] += 1; continue
        if nist_hit(r, ('Name', 'Comments', 'Instrument', 'DB#')):
            excl_reason['massbank_nist_text'] += 1; continue
        if r.get('Spectrum_type', 'MS2') != 'MS2':
            excl_reason['massbank_not_ms2'] += 1; continue
        if not r['peaks'] or not (r.get('SMILES') or r.get('InChI')):
            excl_reason['massbank_no_peaks_or_structure'] += 1; continue
        mz, it = zip(*r['peaks'])
        rows.append({'source': 'MassBank', 'accession': acc, 'licence': code, 'file': 'MassBank.msp', 'file_sha256': sha.get('MassBank.msp'),
                     'smiles_in': r.get('SMILES', ''), 'inchi_in': r.get('InChI', ''), 'precursor_mz': fnum(r.get('PrecursorMZ')),
                     'adduct': r.get('Precursor_type'), 'ion_mode': (r.get('Ion_mode') or '').upper()[:3], 'instrument_type': r.get('Instrument_type'),
                     'instrument': r.get('Instrument'), 'collision_energy': r.get('Collision_energy'), 'isomers_known': None, 'library_quality': None,
                     'mz': list(mz), 'intensity': list(it)})
    log(stage='massbank_msp', kept=len(rows))
    # GNPS MULTIPLEX-SYNTHESIS (CC0 deposited spectra)
    nmb = len(rows)
    for i in range(1, 7):
        f = f'MULTIPLEX-{i}.mgf'
        for r in parse_mgf(P/f):
            if nist_hit(r, ('NAME', 'ORGANISM', 'PI', 'DATACOLLECTOR', 'FILENAME')):
                excl_reason['gnps_nist_text'] += 1; continue
            if r.get('MSLEVEL', '2') != '2':
                excl_reason['gnps_not_ms2'] += 1; continue
            if not r['peaks'] or not (r.get('SMILES') or r.get('INCHI')):
                excl_reason['gnps_no_peaks_or_structure'] += 1; continue
            name = r.get('NAME', ''); iso = re.search(r'known isomers:\s*(\d+)', name); add = name.rsplit(' ', 1)[-1] if ' ' in name else None
            mz, it = zip(*r['peaks'])
            rows.append({'source': 'GNPS-MULTIPLEX', 'accession': r.get('SPECTRUMID'), 'licence': 'CC0', 'file': f, 'file_sha256': sha.get(f),
                         'smiles_in': r.get('SMILES', ''), 'inchi_in': r.get('INCHI', '') if r.get('INCHI', '') not in ('N/A', '') else '',
                         'precursor_mz': fnum(r.get('PEPMASS')), 'adduct': add, 'ion_mode': (r.get('IONMODE') or '').upper()[:3],
                         'instrument_type': r.get('SOURCE_INSTRUMENT'), 'instrument': r.get('SOURCE_INSTRUMENT'), 'collision_energy': None,
                         'isomers_known': int(iso.group(1)) if iso else None, 'library_quality': r.get('LIBRARYQUALITY'),
                         'mz': list(mz), 'intensity': list(it)})
        log(stage='gnps', file=f, rows_total=len(rows)-nmb)
    # identities (RDKit, on unique structures)
    keys = sorted({(r['smiles_in'], r['inchi_in']) for r in rows}); log(stage='structures', unique=len(keys))
    with Pool(a.workers) as pool:
        res = [x for part in pool.map(ident, [keys[i:i+2000] for i in range(0, len(keys), 2000)]) for x in part]
    idmap = dict(zip(keys, res)); kept = []
    for r in rows:
        ik, can = idmap[(r['smiles_in'], r['inchi_in'])]
        if ik is None:
            excl_reason[r['source']+'_unparsable_structure'] += 1; continue
        r['inchikey14'] = ik; r['smiles'] = can; kept.append(r)
    hold = set(json.loads(Path('/mnt/pmem1/casmi26/src/holdout_freshdev_npdev.json').read_text()))
    excl = set(json.loads(Path('/home/knight2/casmi26/runs/fpnet_v7/out/fpnet_excluded_identities.json').read_text()))
    df = pl.DataFrame(kept, schema_overrides={'mz': pl.List(pl.Float32), 'intensity': pl.List(pl.Float32), 'isomers_known': pl.Int32, 'library_quality': pl.Utf8,
                                              'collision_energy': pl.Utf8, 'precursor_mz': pl.Float64}, infer_schema_length=None)   # MassBank rows first have nulls in GNPS-only fields
    df = df.with_columns(pl.col('inchikey14').is_in(list(hold)).alias('in_holdout'), pl.col('inchikey14').is_in(list(excl)).alias('in_excl'),
                         pl.col('inchikey14').map_elements(lambda k: h64(k+'fpval') % 100 < 3, return_dtype=pl.Boolean).alias('in_fpval'),
                         pl.col('mz').list.len().alias('n_peaks'))
    df.write_parquet(OUT/'spectra.parquet', compression='zstd')
    by = df.group_by('source', 'licence').agg(pl.len().alias('spectra'), pl.col('inchikey14').n_unique().alias('identities')).sort('source', 'licence')
    clean = df.filter(~pl.col('in_holdout') & ~pl.col('in_excl') & ~pl.col('in_fpval'))
    man = {'built_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'owner_decision': '28-11 14:40Z: commercially usable per record and NIST-free',
           'allowed_licences': sorted(ALLOWED), 'sources': (P/'SOURCES.txt').read_text().split(), 'sha256': sha,
           'rows': df.height, 'identities': df['inchikey14'].n_unique(), 'by_source_licence': by.to_dicts(),
           'flags': {'in_holdout': int(df['in_holdout'].sum()), 'in_excl': int(df['in_excl'].sum()), 'in_fpval': int(df['in_fpval'].sum())},
           'training_usable_rows': clean.height, 'training_usable_identities': clean['inchikey14'].n_unique(),
           'esi_rows': int(df['instrument_type'].fill_null('').str.contains('ESI|Orbitrap|QTOF|TOF').sum()),
           'excluded': dict(excl_reason.most_common()), 'seconds': round(time.monotonic()-T0)}
    (OUT/'manifest.json').write_text(json.dumps(man, indent=1)); log(stage='done', **{k: man[k] for k in ('rows', 'identities', 'training_usable_rows', 'training_usable_identities', 'flags', 'excluded')})


if __name__ == '__main__':
    main()
