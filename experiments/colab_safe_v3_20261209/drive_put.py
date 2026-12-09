#!/usr/bin/env python3
"""Upload one input zip + manifest to CASMI26_colab/inputs/<kind>/ on the ehhauwert Drive (Claude, 9 December 2026).

Step 2 of seeding (step 1 = seed_inputs.py). Run in the multimail environment (Drive token in the keychain):
  uv run --project ~/repo/multimail python drive_put.py KIND SLUG DIR [FOLDER_PATH]
FOLDER_PATH defaults to inputs/KIND under CASMI26_colab. Existing files with the same name are replaced. Resumable
upload in 64 MB chunks. The local zip is deleted after a verified upload (Drive md5 equals the local md5).
"""
import hashlib, json, sys, time
from pathlib import Path

from googleapiclient.http import MediaFileUpload
from multimail import gdrive as d

ROOT = '1461xfqZhElg_o6jV6xOu1OpYzE7V8e5Z'   # CASMI26_colab (ehhauwert), shared with develuse


def folder(svc, path):
    parent = ROOT
    for name in path.split('/'):
        q = f"name = '{name}' and '{parent}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        hit = svc.files().list(q=q, fields='files(id)').execute().get('files', [])
        parent = hit[0]['id'] if hit else svc.files().create(body={'name': name, 'mimeType': 'application/vnd.google-apps.folder', 'parents': [parent]}, fields='id').execute()['id']
    return parent


def put(svc, parent, path, mime):
    q = f"name = '{path.name}' and '{parent}' in parents and trashed = false"
    for f in svc.files().list(q=q, fields='files(id)').execute().get('files', []):
        svc.files().delete(fileId=f['id']).execute()
    media = MediaFileUpload(str(path), mimetype=mime, resumable=True, chunksize=64 * 1024 * 1024)
    req = svc.files().create(body={'name': path.name, 'parents': [parent]}, media_body=media, fields='id,md5Checksum,size')
    resp = None
    while resp is None:
        _, resp = req.next_chunk(num_retries=5)
    return resp


def main():
    kind, slug, src = sys.argv[1], sys.argv[2], Path(sys.argv[3]); fpath = sys.argv[4] if len(sys.argv) > 4 else f'inputs/{kind}'
    svc = d.svc('ehhauwert@gmail.com'); parent = folder(svc, fpath); t0 = time.monotonic()
    z, m = src / f'{slug}.zip', src / f'{slug}.manifest.json'
    md5 = hashlib.md5()
    with z.open('rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            md5.update(b)
    r = put(svc, parent, z, 'application/zip')
    assert r['md5Checksum'] == md5.hexdigest(), f'md5 mismatch for {z.name}'
    put(svc, parent, m, 'application/json')
    z.unlink()
    print(json.dumps({'slug': slug, 'drive_id': r['id'], 'mb': round(int(r['size']) / 1e6, 1), 'seconds': round(time.monotonic() - t0)}), flush=True)


if __name__ == '__main__':
    main()
