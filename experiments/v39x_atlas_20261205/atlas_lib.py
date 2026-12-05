"""ICEBERG / GLACIER PubChem-atlas retrieval and parsing (Claude, 05-12; owner 05-12: "Gebruik de ICEBERG en GLACIER en ATLAS op kaggle").

Owner exceptions: ICEBERG PubChem atlas permitted with retrieval code (host ruling relayed 04-12); GLACIER atlas (beta, training
data not stated) also allowed by the owner on 05-12, on the owner's responsibility. Atlas provenance (authors): ICEBERG 2.1
trained on NIST'23, predictions for PubChem structures; licensed NIST candidate structures excluded from the public download.
Retrieval: the public endpoint https://iceberg-ms.mit.edu/download_mgf?formula=F&adduct=A&model=M only (no WebDAV, no login),
one connection, sequential, fixed delay, generic user agent, at most 3 attempts on 429/5xx with backoff. Exact bytes are kept
gzip-compressed with sha256 of the raw bytes, UTC, response headers and counts. Standard library only (no pandas).
"""
from __future__ import annotations
import gzip, hashlib, json, re, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

HOST = 'iceberg-ms.mit.edu'
ADDUCTS = ('[M+H]+', '[M-H]-')
MODELS = ('iceberg', 'glacier')
USER_AGENT = 'CASMI26-reproducible-atlas/2026-12-05'
FORMULA = re.compile(r'(?:[A-Z][a-z]?\d*)+')


def atlas_url(formula: str, adduct: str, model: str) -> str:
    if not FORMULA.fullmatch(formula):
        raise ValueError(f'expected an uncharged molecular formula: {formula!r}')
    if adduct not in ADDUCTS or model not in MODELS:
        raise ValueError(f'unsupported adduct/model {adduct!r}/{model!r}')
    return f'https://{HOST}/download_mgf?' + urlencode({'formula': formula, 'adduct': adduct, 'model': model})


def file_name(formula: str, adduct: str, model: str) -> str:
    return f"{model}/{'pos' if adduct == '[M+H]+' else 'neg'}/{formula}.mgf.gz"


def retrieve(formula: str, adduct: str, model: str, out: Path, max_bytes: int, timeout: int = 180) -> dict:
    """Download one atlas file; keep raw bytes gzip-compressed. Never raises on a per-file problem: returns a status record."""
    url = atlas_url(formula, adduct, model); dest = out/file_name(formula, adduct, model); dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix('.partial'); rec = {'formula': formula, 'adduct': adduct, 'model': model, 'request_url': url,
                                              'requested_utc': datetime.now(timezone.utc).isoformat(), 'file': None}
    t0 = time.monotonic()
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent': USER_AGENT}), timeout=timeout) as r:
                if urlsplit(r.geturl()).hostname != HOST:
                    raise ValueError('unexpected redirect host')
                rec['http_status'] = r.status
                rec['http_headers'] = {k: r.headers.get(k) for k in ('Content-Type', 'Content-Length', 'ETag', 'Last-Modified')}
                digest, size = hashlib.sha256(), 0
                with gzip.open(tmp, 'wb', compresslevel=6) as fh:
                    while True:
                        block = r.read(256*1024)
                        if not block:
                            break
                        size += len(block)
                        if size > max_bytes:
                            raise OverflowError('response exceeds the fixed byte budget')
                        digest.update(block); fh.write(block)
            rec.update(bytes=size, sha256=digest.hexdigest()); break
        except OverflowError as e:
            tmp.unlink(missing_ok=True); rec.update(status='over_budget', error=str(e), bytes_seen=size); break
        except HTTPError as e:
            tmp.unlink(missing_ok=True); rec.update(http_status=e.code)
            if e.code not in (429, 500, 502, 503, 504) or attempt == 2:
                rec.update(status='http_error', error=f'HTTP {e.code}'); break
            time.sleep(5*2**attempt)
        except (URLError, TimeoutError, ConnectionError, ValueError) as e:
            tmp.unlink(missing_ok=True)
            if attempt == 2:
                rec.update(status='network_error', error=f'{type(e).__name__}: {str(e)[:200]}'); break
            time.sleep(5*2**attempt)
    rec['seconds'] = round(time.monotonic() - t0, 2)
    if 'sha256' in rec:
        try:
            stats = validate(tmp)
            tmp.replace(dest); rec.update(status='ok' if stats['spectra'] else 'empty', file=str(dest.relative_to(out)), **stats)
        except ValueError as e:
            tmp.unlink(missing_ok=True); rec.update(status='invalid_mgf', error=str(e)[:200])
    return rec


def parse_mgf(path: Path):
    """Yield (metadata dict, [(mz, intensity), ...]) per spectrum from a (gzipped) MGF; strict block structure."""
    with open(path, 'rb') as probe:
        opener = gzip.open if probe.read(2) == b'\x1f\x8b' else open   # magic bytes, not the suffix (pilot v1 bug)
    meta, peaks, active = {}, [], False
    with opener(path, 'rt', encoding='utf-8', errors='strict') as fh:
        for line in fh:
            line = line.strip()
            if line == 'BEGIN IONS':
                if active:
                    raise ValueError('nested spectrum')
                meta, peaks, active = {}, [], True
            elif line == 'END IONS':
                if not active:
                    raise ValueError('unmatched END IONS')
                active = False; yield meta, peaks
            elif active and line and not line.startswith(('#', ';')):
                if '=' in line and not line[0].isdigit():
                    k, v = line.split('=', 1); meta[k.upper()] = v
                else:
                    f = line.split()
                    if len(f) < 2:
                        raise ValueError('invalid peak row')
                    mz, it = float(f[0]), float(f[1])
                    if not (0 < mz < 1e5 and 0 <= it < float('inf')):
                        raise ValueError('invalid peak values')
                    peaks.append((mz, it))
    if active:
        raise ValueError('truncated MGF')


def validate(path: Path) -> dict:
    n = peaks = 0; keys = set(); ce = set(); structures = set()
    for meta, pk in parse_mgf(path):
        n += 1; peaks += len(pk); keys.update(meta)
        if len(ce) < 50 and 'COLLISION_ENERGY' in meta:
            ce.add(meta['COLLISION_ENERGY'][:40])
        structures.add(meta.get('INCHIKEY', '')[:14])
    return {'spectra': n, 'peaks': peaks, 'structures': len(structures - {''}), 'metadata_keys': sorted(keys), 'collision_energy_values': sorted(ce)}


def query_url(smiles: str, adduct: str, model: str) -> str:
    if adduct not in ADDUCTS or model not in MODELS:
        raise ValueError(f'unsupported adduct/model {adduct!r}/{model!r}')
    return f'https://{HOST}/api/query_smiles?' + urlencode({'smiles': smiles, 'adduct': adduct, 'model': model})


def query_structure(smiles: str, adduct: str, model: str, timeout: int = 60):
    """Per-structure atlas lookup (/api/query_smiles of the MIT-licensed iceberg-atlas-webui). The server canonicalises the
    SMILES via InChI, matches the InChIKey first block (stereo-agnostic) and returns every collision energy (eV).
    Returns (record, body_bytes_or_None). 404 = not in the public atlas; 403 = restricted NIST atlas (never requested further)."""
    url = query_url(smiles, adduct, model); rec = {'smiles': smiles, 'adduct': adduct, 'model': model, 'request_url': url,
                                                   'requested_utc': datetime.now(timezone.utc).isoformat()}
    t0 = time.monotonic(); body = None
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'}), timeout=timeout) as r:
                if urlsplit(r.geturl()).hostname != HOST:
                    raise ValueError('unexpected redirect host')
                body = r.read(16*1024**2 + 1); rec['http_status'] = r.status
                if len(body) > 16*1024**2:
                    rec.update(status='over_budget'); body = None
                break
        except HTTPError as e:
            rec['http_status'] = e.code
            if e.code in (400, 403, 404):
                rec['status'] = {400: 'bad_request', 403: 'restricted_nist', 404: 'not_in_atlas'}[e.code]
                try:
                    rec['server_error'] = json.loads(e.read(65536) or b'{}').get('error', '')[:200]
                except Exception:
                    pass
                break
            if e.code not in (429, 500, 502, 503, 504) or attempt == 2:
                rec['status'] = f'http_{e.code}'; break
            time.sleep(5*2**attempt)
        except (URLError, TimeoutError, ConnectionError, ValueError) as e:
            if attempt == 2:
                rec.update(status='network_error', error=f'{type(e).__name__}: {str(e)[:200]}'); break
            time.sleep(5*2**attempt)
    rec['seconds'] = round(time.monotonic() - t0, 3)
    if body is not None:
        rec['bytes'] = len(body); rec['sha256'] = hashlib.sha256(body).hexdigest()
        try:
            spectra = parse_query(body)
            rec.update(status='ok' if spectra else 'empty', spectra=len(spectra), peaks=sum(len(x[1]) for x in spectra),
                       collision_energies_ev=sorted({x[0] for x in spectra}))
        except (ValueError, KeyError, TypeError) as e:
            rec.update(status='invalid_json', error=str(e)[:200]); body = None
    return rec, body


def parse_query(body: bytes):
    """-> [(collision_energy_ev, [(mz, intensity), ...]), ...] from a /api/query_smiles JSON body; strict."""
    d = json.loads(body)
    out = []
    for spec in d['pred_spectra']:
        peaks = []
        for p in spec['peaks']:
            mz, it = (float(p['mz']), float(p['inten'])) if isinstance(p, dict) else (float(p[0]), float(p[1]))
            if not (0 < mz < 1e5 and 0 <= it < float('inf')):
                raise ValueError('invalid peak values')
            peaks.append((mz, it))
        out.append((float(spec.get('collision_energy_ev', 0.0)), peaks))
    return out
