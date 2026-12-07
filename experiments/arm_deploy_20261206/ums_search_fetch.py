"""Generator for the UltraMS-Search Kaggle input (Claude 06-12; PREREG_P1_P3.md, Search addendum + deploy addendum). Copy of
ultrams_v39z_20261206/ums_fetch.py with only the source list, receipt name and scope changed, plus a resume on a short read
(v1 on Kaggle got 670.7 of 836.5 MB after an HTTP 502 and failed its sha check, as it should). Downloads the pinned public files,
verifies sha256, keeps them byte-identical and writes a receipt. Stdlib only, one connection, resume on dropped connections.
Usage: python ums_fetch.py OUTDIR"""
import hashlib, json, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = {'User-Agent': 'casmi26-dataset-generator'}
SOURCES = [
    {'name': 'model.pt', 'licence': 'Apache-2.0', 'size': 836531103,
     'url': 'https://huggingface.co/dsadd4/UltraMS-Search/resolve/669ac09d77c10bc3971928f26b144bf2a2fbb024/model.pt',
     'sha256': 'b5975a2431a0a29e01930de8cf9250aa50876ee1bc877ae9806c112cb91d0c5c', 'note': 'HF dsadd4/UltraMS-Search, revision 669ac09d'},
]


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def fetch(src, out, tries=12):
    dest = out / src['name']; part = dest.with_suffix(dest.suffix + '.part')
    for k in range(tries):
        have = part.stat().st_size if part.exists() else 0
        try:
            req = urllib.request.Request(src['url'], headers={**UA, **({'Range': f'bytes={have}-'} if have else {})})
            with urllib.request.urlopen(req, timeout=120) as r, part.open('ab' if have and r.status == 206 else 'wb') as f:
                for b in iter(lambda: r.read(1 << 22), b''):
                    f.write(b)
            if src.get('size') and part.stat().st_size < src['size']:   # connection closed early without an error: resume
                print(json.dumps({'short_read': src['name'], 'attempt': k + 1, 'have': part.stat().st_size, 'want': src['size']}), flush=True)
                time.sleep(10); continue
            break
        except Exception as e:   # dropped connection: resume from the bytes already written
            print(json.dumps({'retry': src['name'], 'attempt': k + 1, 'have': part.stat().st_size if part.exists() else 0, 'error': str(e)[:120]}), flush=True)
            time.sleep(10)
    got = sha256(part)
    if got != src['sha256']:
        raise ValueError(f'{src["name"]}: sha256 {got} != pinned {src["sha256"]}')
    part.rename(dest)
    return {**src, 'bytes': dest.stat().st_size, 'sha256_verified': got, 'utc': datetime.now(timezone.utc).isoformat()}


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); t0 = time.time()
    rows = [fetch(s, out) for s in SOURCES]
    receipt = {'scope': 'UltraMS-Search weights, byte-identical public file; nothing converted (package wheel: casmi26-ultrams-unsup-fetch)',
               'files': rows, 'seconds': round(time.time() - t0, 1),
               'gaps': ['Search training set not stated by the authors (owner exception 06-12: in at most 1 of the 2 final selections)'],
               'decision': 'arm E1S passed the pre-registered S3 rule legs 1-3 (06-12 14:48 UTC, AUDIT a8cca4f)'}
    (out / 'ultrams_search_receipt.json').write_text(json.dumps(receipt, indent=1)); print(json.dumps({k: v for k, v in receipt.items() if k != 'files'}), flush=True)


main('/kaggle/working/ultrams_search')
