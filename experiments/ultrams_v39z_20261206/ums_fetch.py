"""Generator for the UltraMS-Unsupervised Kaggle input (Claude 06-12; PREREGISTRATION.md). Downloads the pinned public files,
verifies sha256, keeps them byte-identical and writes a receipt. Stdlib only, one connection, resume on dropped connections.
Usage: python ums_fetch.py OUTDIR"""
import hashlib, json, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = {'User-Agent': 'casmi26-dataset-generator'}
SOURCES = [
    {'name': 'model.pt', 'licence': 'Apache-2.0', 'size': 834498963,
     'url': 'https://huggingface.co/dsadd4/UltraMS-Unsupervised/resolve/ecf8d5280f63cf068f8bd938761ab45d860b4e99/model.pt',
     'sha256': '33fee6cde5e9847b011cb0ff1ca7c3c621db95990c0b2730597f6f434e795d36', 'note': 'HF dsadd4/UltraMS-Unsupervised, revision ecf8d528 (LFS oid)'},
    {'name': 'ultrams-0.3.2.post1-py3-none-any.whl', 'licence': 'Apache-2.0', 'size': None,
     'url': 'https://files.pythonhosted.org/packages/c3/3b/eaaa996a0010f6c51d5b367009fccac88478658e20ee4c4a5e0d20405789/ultrams-0.3.2.post1-py3-none-any.whl',
     'sha256': 'ae28da50427bf805ae6327742cc1ca8fdd0f2fc75c6ace1d08b070ff2712640e', 'note': 'PyPI ultrams 0.3.2.post1 (sha256 from the PyPI JSON API)'},
]


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def fetch(src, out, tries=8):
    dest = out / src['name']; part = dest.with_suffix(dest.suffix + '.part')
    for k in range(tries):
        have = part.stat().st_size if part.exists() else 0
        try:
            req = urllib.request.Request(src['url'], headers={**UA, **({'Range': f'bytes={have}-'} if have else {})})
            with urllib.request.urlopen(req, timeout=120) as r, part.open('ab' if have and r.status == 206 else 'wb') as f:
                for b in iter(lambda: r.read(1 << 22), b''):
                    f.write(b)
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
    receipt = {'scope': 'UltraMS-Unsupervised weights + inference package, byte-identical public files; nothing converted',
               'files': rows, 'seconds': round(time.time() - t0, 1),
               'lineage': 'Pretraining: 160,641,162 MS/MS spectra from GNPS-labelled MassIVE open-format files (snapshot 2025-08-10), '
                          'masked-peak + RT/polarity from file metadata; no structures, no library or NIST files listed (Zenodo 10.5281/zenodo.23966050)',
               'gaps': ['raw-file-to-shard code not released', 'no published corpus/test overlap check'],
               'decision': "owner 06-12: 'ga voor de 4 hybride incl UltraMS voor inzending v39z'"}
    (out / 'ultrams_receipt.json').write_text(json.dumps(receipt, indent=1)); print(json.dumps({k: v for k, v in receipt.items() if k != 'files'}), flush=True)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/kaggle/working/ultrams')
