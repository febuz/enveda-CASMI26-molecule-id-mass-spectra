"""M3: marginal identity coverage of public spectral libraries against the competition train.parquet.

Metadata only: no peaks are compared, no test spectra or hidden labels are read.
Question (pre-registered in docs/AUDIT_2026-11-19.rst, "M3"): which identities have a usable public
MS/MS record in MassBank 2026.11 (record-level open licence) or GNPS (ALL_GNPS_NO_PROPOGATED) but no
spectrum at all in train.parquet ("holes")? And how often does an instrument-matched NP proxy
(ingest_lib 'enveda-np-examples') have a public spectrum outside train's public libraries?
"""
from pathlib import Path
import argparse, collections, hashlib, json, math, re, sys, time, urllib.request
import ijson
import numpy as np
import polars as pl
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog('rdApp.*')
ALLOWED = {'[M+H]+', '[M-H]-', '[M+Na]+', '[M+NH4]+', '[M+K]+', '[M+CH2O2-H]-', '[M+Cl]-'}
ADDUCT_MAP = {'M+H': '[M+H]+', 'M-H': '[M-H]-', 'M+Na': '[M+Na]+', 'M+NH4': '[M+NH4]+', 'M+K': '[M+K]+',
              'M+Cl': '[M+Cl]-', 'M+FA-H': '[M+CH2O2-H]-', 'M+HCOO': '[M+CH2O2-H]-', 'M+CH2O2-H': '[M+CH2O2-H]-',
              'M+HCOO-': '[M+CH2O2-H]-', 'M-H+HCOOH': '[M+CH2O2-H]-'}
ENVEDA = ('enveda-np-examples', 'enveda-180')


def norm_adduct(text):
    if not text or not text.strip():
        return None
    t = text.strip().split()[-1]
    if t in ALLOWED:
        return t
    core = t[1:t.index(']')] if t.startswith('[') and ']' in t else t
    return ADDUCT_MAP.get(core)


KEYCACHE = {}


def identity(smiles=None, inchi=None):
    """(ik14, exact neutral mass, canonical SMILES) from SMILES, else InChI; first InChIKey block."""
    k = (smiles or '', inchi or '')
    if k in KEYCACHE:
        return KEYCACHE[k]
    out = (None, None, None)
    for src, fn in ((smiles, Chem.MolFromSmiles), (inchi, Chem.MolFromInchi)):
        if src and src not in ('N/A', 'NA', ' '):
            try:
                m = fn(src)
                if m is not None:
                    out = (Chem.MolToInchiKey(m)[:14], float(Descriptors.ExactMolWt(m)), Chem.MolToSmiles(m))
                    break
            except Exception:
                pass
    KEYCACHE[k] = out
    return out


TAUT = rdMolStandardize.TautomerEnumerator()


def metric_key(smiles):
    """Competition-style metric key (stereo removed, canonical tautomer), as in public_library_probe.key()."""
    try:
        m = Chem.MolFromSmiles(smiles)
        if m is None:
            return None
        Chem.RemoveStereochemistry(m); return Chem.MolToInchiKey(TAUT.Canonicalize(m))[:14]
    except Exception:
        return None


def parse_msp(path):
    meta = {}
    with path.open(errors='replace') as source:
        for raw in source:
            line = raw.strip()
            if not line:
                if meta:
                    yield meta
                meta = {}
                continue
            if ':' in line and not re.match(r'^[+\-\d.eE]+\s', line):
                name, value = line.split(':', 1); meta.setdefault(re.sub('[^a-z0-9]', '', name.casefold()), value.strip())
    if meta:
        yield meta


def download(url, target, log):
    h = hashlib.sha256(); n = 0
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r, target.open('wb') as f:
                while True:
                    b = r.read(1 << 22)
                    if not b:
                        break
                    h.update(b); f.write(b); n += len(b)
            return h.hexdigest(), n
        except Exception as e:  # retry from scratch
            log(stage='download_retry', attempt=attempt, error=str(e)[:200]); h = hashlib.sha256(); n = 0; time.sleep(20)
    return None, 0


def parse_mgf(path):
    meta = None
    with path.open(errors='replace') as source:
        for raw in source:
            if raw.startswith('BEGIN IONS'):
                meta = {}
            elif raw.startswith('END IONS'):
                if meta is not None:
                    yield meta
                meta = None
            elif meta is not None and '=' in raw and not raw[:1].isdigit():
                k, v = raw.rstrip('\n').split('=', 1); meta.setdefault(k.strip().upper(), v.strip())


def wilson(k, n, z=1.645):
    if n == 0:
        return [None, None]
    p = k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; w = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [round(c-w, 4), round(c+w, 4)]


def main():
    ap = argparse.ArgumentParser()
    for n in ['train', 'massbank', 'coconut', 'pop', 'out']:
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--gnps-url', default='https://external.gnps2.org/gnpslibrary/ALL_GNPS_NO_PROPOGATED.mgf')
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    import pyarrow.parquet as pq
    schema = pq.read_schema(a.train).names; log(stage='train_schema', columns=schema)
    tr = pl.read_parquet(a.train, columns=['ingest_lib', 'inchikey14', 'adduct'])
    libs_of = dict(tr.group_by('inchikey14').agg(pl.col('ingest_lib').unique()).iter_rows())
    train_all = set(libs_of); train_public = {k for k, v in libs_of.items() if set(v) - set(ENVEDA)}
    lib_counts = dict(tr.group_by('ingest_lib').agg(pl.col('inchikey14').n_unique()).iter_rows())
    log(stage='train', identities=len(train_all), public_identities=len(train_public), per_lib=lib_counts)
    coconut = pl.read_parquet(a.coconut, columns=['raw_key']); np_set = set(coconut['raw_key'].to_list())
    popdf = pl.read_parquet(a.pop); pk = 'inchikey14' if 'inchikey14' in popdf.columns else popdf.columns[0]
    pop = dict(popdf.group_by(pk).agg(pl.col('pop').max()).iter_rows()); log(stage='np_pop', coconut=len(np_set), pop=len(pop))

    rows = []   # one row per usable external record
    # MassBank 2026.11, record-level open licence (same filter as public_library_probe.py)
    permitted = {}
    with (a.massbank/'MassBank_2026_11.json').open('rb') as s:
        for obj in ijson.items(s, 'item'):
            if obj.get('@type') == 'Dataset':
                lic = str(obj.get('license', ''))
                permitted[obj['identifier']] = bool(re.search(r'creativecommons.org/(?:licenses/(?:by|by-sa)/|publicdomain/zero/)', lic))
    for m in parse_msp(a.massbank/'MassBank_2026_11.msp'):
        acc = m.get('db'); ik, mass, smi = identity(m.get('smiles'), m.get('inchi'))
        rows.append({'lib': 'massbank2026.11', 'sublib': 'massbank', 'acc': acc, 'ik14': ik, 'mass': mass, 'smiles': smi,
                     'adduct': norm_adduct(m.get('precursortype')), 'ms2': m.get('spectrumtype') == 'MS2',
                     'esi': 'ESI' in m.get('instrumenttype', ''), 'instrument': m.get('instrumenttype', ''),
                     'open_licence': permitted.get(acc, False), 'quality': None})
    log(stage='massbank', records=sum(r['lib'] == 'massbank2026.11' for r in rows))
    gpath = Path('/tmp/gnps_all_no_propagated.mgf'); sha, size = download(a.gnps_url, gpath, log)
    log(stage='gnps_downloaded', sha256=sha, bytes=size)
    for m in (parse_mgf(gpath) if sha else ()):
        ik, mass, smi = identity(m.get('SMILES'), m.get('INCHI'))
        add = norm_adduct(m.get('ADDUCT') or m.get('NAME', ''))
        inst = m.get('SOURCE_INSTRUMENT', '')
        rows.append({'lib': 'gnps', 'sublib': m.get('ORGANISM', ''), 'acc': m.get('SPECTRUMID'), 'ik14': ik, 'mass': mass, 'smiles': smi,
                     'adduct': add, 'ms2': m.get('MSLEVEL', '2') == '2', 'esi': ('ESI' in inst.upper()) or ('ESI' in m.get('IONSOURCE', '').upper()) or inst.upper() in ('', 'N/A', 'NA', 'UNKNOWN'),
                     'instrument': inst, 'open_licence': None, 'quality': m.get('LIBRARYQUALITY')})
    gpath.unlink(missing_ok=True)
    ext = pl.DataFrame(rows, infer_schema_length=None); del rows
    log(stage='external', records=ext.height, parsed_identity=int(ext['ik14'].is_not_null().sum()))
    ext = ext.with_columns(
        usable=pl.col('ik14').is_not_null() & pl.col('ms2') & pl.col('esi') & pl.col('adduct').is_in(list(ALLOWED))
        & (pl.col('open_licence').is_null() | pl.col('open_licence')),
        in_train=pl.col('ik14').is_in(list(train_all)), in_train_public=pl.col('ik14').is_in(list(train_public)),
        np=pl.col('ik14').is_in(list(np_set)))
    ext.write_parquet(a.out/'external_records_meta.parquet')
    u = ext.filter(pl.col('usable'))
    ids = (u.group_by('ik14').agg(pl.col('mass').first(), pl.col('smiles').first(), pl.col('np').first(), pl.col('in_train').first(), pl.col('in_train_public').first(),
                                  pl.col('lib').unique().alias('libs'), pl.col('sublib').unique().alias('sublibs'),
                                  pl.col('adduct').unique().alias('adducts'), pl.len().alias('n_records'))
           .with_columns(pop=pl.col('ik14').replace_strict(pop, default=None, return_dtype=pl.Float64)))
    # second chance for hole candidates: competition-style metric key (tautomer-canonical); only computed for candidates
    cand = ids.filter(~pl.col('in_train'))
    mk = {k: metric_key(s) for k, s in cand.select('ik14', 'smiles').iter_rows()}
    rescued = {k for k, v in mk.items() if v is not None and v in train_all}
    rescued_pub = {k for k, v in mk.items() if v is not None and v in train_public}
    log(stage='metric_key_recheck', candidates=cand.height, rescued=len(rescued))
    ids = ids.with_columns(in_train=pl.col('in_train') | pl.col('ik14').is_in(list(rescued)),
                           in_train_public=pl.col('in_train_public') | pl.col('ik14').is_in(list(rescued_pub)),
                           np=pl.col('np') | pl.col('ik14').replace_strict(mk, default=None, return_dtype=pl.String).is_in(list(np_set)))
    holes = ids.filter(~pl.col('in_train')); holes.write_parquet(a.out/'holes.parquet')
    rep = {'question': 'marginal identity coverage of public MS/MS libraries vs train.parquet (metadata only)',
           'train_identities': len(train_all), 'train_public_identities': len(train_public), 'train_per_lib_identities': lib_counts,
           'gnps': {'url': a.gnps_url, 'sha256': sha, 'bytes': size},
           'massbank_sha256': {f: hashlib.sha256((a.massbank/f).read_bytes()).hexdigest() for f in ('MassBank_2026_11.json', 'MassBank_2026_11.msp')},
           'massbank_permitted_records': int(sum(permitted.values())),
           'external_records': ext.height, 'usable_records': u.height, 'usable_identities': ids.height,
           'usable_identities_in_train': int(ids['in_train'].sum()), 'holes': holes.height, 'holes_np': int(holes['np'].sum()),
           'metric_key_rescued': len(rescued)}
    np_ids = ids.filter(pl.col('np'))
    np_any = len({k for k in train_public if k in np_set}) + int((np_ids['in_train_public'] == False).sum())  # noqa: E712
    rep['np_public_universe'] = np_any
    rep['Q2_np_holes'] = int(holes['np'].sum()); rep['Q2_share'] = round(rep['Q2_np_holes']/max(np_any, 1), 4)
    bands = [(0, 200), (200, 480), (480, 800), (800, 5000)]
    rep['holes_by_mass_np'] = {f'{lo}-{hi}': int(holes.filter(pl.col('np') & (pl.col('mass') >= lo) & (pl.col('mass') < hi)).height) for lo, hi in bands}
    q = holes.filter(pl.col('np') & pl.col('pop').is_not_null())['pop']
    rep['holes_np_pop_quantiles'] = [float(x) for x in np.quantile(q.to_numpy(), [.25, .5, .75])] if q.len() else None
    rep['holes_by_sublib'] = dict(collections.Counter(s for v in holes['sublibs'].to_list() for s in v).most_common(30))
    # sanity: identities of sub-libraries that train ingested should mostly be present
    rep['in_train_by_sublib'] = {s: [int(g['in_train'].sum()), g.height] for (s,), g in
                                 u.unique(['sublib', 'ik14']).group_by(['sublib']) if g.height >= 200}
    # Q1: instrument-matched NP proxy
    env = {k for k, v in libs_of.items() if 'enveda-np-examples' in v}
    env_pub_train = env & train_public; ext_ids = set(ids['ik14'].to_list())
    # host keys vs plain RDKit keys: also map each enveda NP identity's own SMILES to a plain key
    env_smi = dict(pl.read_parquet(a.train, columns=['ingest_lib', 'inchikey14', 'normalized_smiles'])
                   .filter(pl.col('ingest_lib') == 'enveda-np-examples').group_by('inchikey14')
                   .agg(pl.col('normalized_smiles').first()).iter_rows())
    env_plain = {k: identity(s)[0] for k, s in env_smi.items()}
    in_ext = {k for k in env if k in ext_ids or env_plain.get(k) in ext_ids}
    gain = (env - train_public) & in_ext
    rep['Q1'] = {'enveda_np_identities': len(env), 'in_train_public': len(env_pub_train),
                 'in_external_usable': len(in_ext), 'external_not_train_public': len(gain),
                 'Q1_share': round(len(gain)/max(len(env), 1), 4), 'Q1_wilson90': wilson(len(gain), len(env)),
                 'train_public_share': round(len(env_pub_train)/max(len(env), 1), 4)}
    rep['sources_used'] = ['massbank2026.11'] + (['gnps'] if sha else [])
    rep['decision_rule'] = 'H3 build if Q1_share >= 0.02 or Q2_share >= 0.08; else H3 closed (pre-registered, AUDIT M3)'
    rep['decision'] = 'build' if (rep['Q1']['Q1_share'] >= 0.02 or rep['Q2_share'] >= 0.08) else 'close'
    rep['pandas_imported'] = 'pandas' in sys.modules; rep['seconds'] = round(time.monotonic()-t0, 1)
    rep['limits'] = ['identity keys from RDKit InChIKey first block; train keys from the host; small key mismatches inflate holes (see in_train_by_sublib)',
                     'GNPS sub-library licences are not checked here; required before any production use',
                     'MoNA not included in this phase', 'no spectral similarity computed; a hole is availability, not a correct match']
    (a.out/'m3_report.json').write_text(json.dumps(rep, indent=2)); print(json.dumps(rep, indent=2), flush=True)
    assert not rep['pandas_imported']


if __name__ == '__main__':
    main()
