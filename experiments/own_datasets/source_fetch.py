"""Source manifest + fetcher for our dataset generator notebooks (Claude, 28-11; owner: "reproduceernotebook geeft alle links
waarmee de bestanden gedownload worden, i.p.v. een dataset met alle bronbestanden").

Principle: raw primary sources are never uploaded as Kaggle datasets. A generator notebook carries SOURCES (url, licence,
version, expected checksum) and downloads at run time; only the derived product becomes a dataset. Node2 production runs use
the same code and the same links.

Immutable sources (versioned releases: MassBank 2026.11, LOTUS/NPAtlas DOIs, COCONUT monthly) are pinned by sha256 and must
match exactly. Mutable sources (NCBI PubChem Extras, GNPS library files) are verified against the md5 the host publishes next
to the file at run time; the md5/size recorded at our build is kept in the manifest, so a later reproduction that differs is
explained ("source updated since build") rather than silently accepted. Stdlib only.

Usage (notebook or node2):
    from source_fetch import fetch, write_manifest
    rows = [fetch(s, Path('src')) for s in SOURCES]
    write_manifest(rows, Path('out/source_manifest.json'))
"""
from __future__ import annotations
import hashlib, json, time, urllib.request
from pathlib import Path

UA = {'User-Agent': 'casmi26-dataset-generator'}


def _hash(path: Path, algo: str) -> str:
    h = hashlib.new(algo)
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def _download(url: str, dest: Path, retries: int = 3):
    dest.parent.mkdir(parents=True, exist_ok=True); part = dest.with_suffix(dest.suffix + '.part')
    for attempt in range(retries):
        try:
            have = part.stat().st_size if part.exists() else 0
            req = urllib.request.Request(url, headers={**UA, **({'Range': f'bytes={have}-'} if have else {})})
            with urllib.request.urlopen(req, timeout=120) as r, part.open('ab' if have and r.status == 206 else 'wb') as out:
                for b in iter(lambda: r.read(1 << 22), b''):
                    out.write(b)
            part.replace(dest); return
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(10 * (attempt + 1))


def fetch(src: dict, root: Path) -> dict:
    """src: {name, url, licence, version, kind: 'immutable'|'mutable', sha256?: str, md5_url?: str, build_md5?: str, build_bytes?: int}"""
    dest = root / src['name']
    if not dest.exists():
        _download(src['url'], dest)
    row = {**src, 'bytes': dest.stat().st_size, 'retrieved_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    if src.get('kind') == 'immutable':
        sha = _hash(dest, 'sha256'); row['sha256_run'] = sha
        assert sha == src['sha256'], f"{src['name']}: sha256 {sha} != pinned {src['sha256']}"
        row['status'] = 'exact'
    else:
        md5 = _hash(dest, 'md5'); row['md5_run'] = md5
        if src.get('md5_url'):
            with urllib.request.urlopen(urllib.request.Request(src['md5_url'], headers=UA), timeout=60) as r:
                pub = r.read().decode().split()[0]
            assert md5 == pub, f"{src['name']}: download md5 {md5} != host-published {pub}"
        row['status'] = 'same_as_build' if md5 == src.get('build_md5') else 'source_updated_since_build'
    return row


def write_manifest(rows: list[dict], path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'written_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'sources': rows}, indent=1))
