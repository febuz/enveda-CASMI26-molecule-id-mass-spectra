"""Remote public-source audit. Download once, verify bytes, inspect without executing code."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path, PurePosixPath
import urllib.request
import zipfile


def inspect_metacyc():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    assert str(args.out).startswith('/mnt/'), 'Large external datasets stay on node2'
    args.out.mkdir(parents=True, exist_ok=True)
    url = 'https://api.figshare.com/v2/articles/27317163'
    metadata_bytes = urllib.request.urlopen(url, timeout=60).read()
    metadata = json.loads(metadata_bytes)
    source = next(f for f in metadata['files'] if f['id'] == 50042001)
    archive = args.out/'MetaCyc.zip'
    if not archive.exists():
        part = archive.with_suffix('.partial')
        assert source['download_url'].startswith('https://ndownloader.figshare.com/files/')
        subprocess.run(['curl', '--fail', '--location', '--retry', '4', '--retry-all-errors',
                        '--connect-timeout', '30', '--max-time', '1800', '--continue-at', '-',
                        '--output', str(part), source['download_url']], check=True)
        assert part.stat().st_size == source['size'], 'Incomplete download'
        part.rename(archive)
    md5, sha = hashlib.md5(), hashlib.sha256()
    with archive.open('rb') as stream:
        while chunk := stream.read(1024*1024):
            md5.update(chunk)
            sha.update(chunk)
    assert md5.hexdigest() == source['computed_md5'], 'Publisher checksum mismatch'
    records, previews = [], []
    with zipfile.ZipFile(archive) as bundle:
        for item in bundle.infolist():
            name = PurePosixPath(item.filename)
            assert not name.is_absolute() and '..' not in name.parts, 'Unsafe archive path'
            records.append({'name':item.filename, 'bytes':item.file_size, 'compressed':item.compress_size})
            if not item.is_dir() and item.file_size <= 2_000_000 and (name.suffix.lower() in ('.py','.md','.txt','.json') or 'readme' in name.name.lower()):
                raw = bundle.read(item)
                dest = args.out/'inspected_sources'/name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(raw)
                previews.append({'name':item.filename, 'sha256':hashlib.sha256(raw).hexdigest(),
                                 'bytes':len(raw), 'head':raw.decode('utf-8', errors='replace')[:1800]})
    (args.out/'figshare_article.json').write_bytes(metadata_bytes)
    root = Path('/mnt/pmem1/casmi26/runs/s1v7/data/casmi26-h2e-rkfix')
    feature_files = {}
    for model in ('E_bal', 'E_spec'):
        path = next(p for p in root.rglob('features.json') if p.parent.name == model)
        raw = path.read_bytes()
        feature_files[model] = {'path':str(path), 'sha256':hashlib.sha256(raw).hexdigest(),
                                'features':json.loads(raw)}
    balanced, spectral = (set(feature_files[k]['features']) for k in ('E_bal','E_spec'))
    report = {'article_url':url, 'doi':metadata['doi'], 'version':metadata['version'],
              'item_license':metadata['license'], 'archive':{'bytes':archive.stat().st_size,
              'md5':md5.hexdigest(), 'sha256':sha.hexdigest()}, 'files':records, 'inspected_text':previews,
              'ranker_feature_files':feature_files,
              'feature_overlap':{'E_bal':len(balanced), 'E_spec':len(spectral),
                  'intersection':len(balanced & spectral), 'union':len(balanced | spectral),
                  'balanced_only':sorted(balanced-spectral), 'spectral_only':sorted(spectral-balanced)},
              'authors_code_executed':False, 'model_fit':False, 'candidate_identity_overlap_computed':False,
              'competition_redistribution_allowed':False,
              'licence_scope':'Figshare item metadata says CC BY 4.0; underlying MetaCyc/source-data rights and inherited restrictions require separate verification before competition use.'}
    (args.out/'audit.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('ranker_feature_files','inspected_text','files')}, indent=2))
    print(json.dumps({'archive_entries':len(records), 'inspected_text_files':len(previews), 'sample_names':[x['name'] for x in records[:30]]}, indent=2))


if __name__ == '__main__':
    inspect_metacyc()
