#!/usr/bin/env python3
"""Fetch one Kaggle input of Safe v3 as a single zip plus manifest, for the Colab Drive store (Claude, 9 December 2026).

Step 1 of seeding CASMI26_colab/inputs (step 2 = drive_put.py, run in the multimail environment). Writes
OUT/<slug>.zip and OUT/<slug>.manifest.json with {'files': {relative path: {'bytes': n}}, 'zip_sha256': ...}, the format
that Colab-B checks after unzipping. Kernel outputs are listed with page size 200 and every page is fetched; HTTP 429 and
dropped connections wait and retry (never skip).
Usage: python3 seed_inputs.py {competitions|datasets|notebooks} SLUG OUT_DIR
"""
import hashlib, json, shutil, sys, time, zipfile
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

COMPETITION = 'enveda-CASMI26-molecule-id-mass-spectra'


def retry(fn, what):
    for i in range(8):
        try:
            return fn()
        except Exception as e:
            if i < 7 and any(s in str(e) for s in ('429', 'Too Many', 'RemoteDisconnected', 'Connection')):
                print(f'{what}: {type(e).__name__}, retry in {90 * (i + 1)} s', flush=True); time.sleep(90 * (i + 1)); continue
            raise


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def main():
    kind, slug, out = sys.argv[1], sys.argv[2], Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
    api = KaggleApi(); api.authenticate(); z = out / f'{slug}.zip'; t0 = time.monotonic()
    if kind == 'datasets':
        retry(lambda: api.dataset_download_files(f'develuse/{slug}', path=str(out), unzip=False, quiet=True), slug)
    elif kind == 'competitions':
        retry(lambda: api.competition_download_files(COMPETITION, path=str(out), quiet=True), slug)
    else:
        tmp = out / f'{slug}_files'; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
        tok = None
        while True:
            _, tok = retry(lambda: api.kernels_output(f'develuse/{slug}', str(tmp), force=True, quiet=True, page_token=tok, page_size=200), slug)
            if not tok:
                break
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
            for p in sorted(tmp.rglob('*')):
                if p.is_file():
                    zf.write(p, str(p.relative_to(tmp)))
        shutil.rmtree(tmp)
    assert z.exists(), f'no zip for {slug}: {sorted(x.name for x in out.iterdir())}'
    with zipfile.ZipFile(z) as zf:
        files = {i.filename: {'bytes': i.file_size} for i in zf.infolist() if not i.is_dir()}
    man = {'source': f'{kind}:{slug}', 'utc': time.strftime('%FT%TZ', time.gmtime()), 'zip_bytes': z.stat().st_size, 'zip_sha256': sha(z), 'files': files}
    (out / f'{slug}.manifest.json').write_text(json.dumps(man, indent=1))
    print(json.dumps({'slug': slug, 'files': len(files), 'zip_mb': round(z.stat().st_size / 1e6, 1), 'seconds': round(time.monotonic() - t0)}), flush=True)


if __name__ == '__main__':
    main()
