"""Refresh primary-source metadata only; never download weights or training data."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'reports/research/improvements_20261117'
OUT.mkdir(parents=True, exist_ok=True)
session = requests.Session()


def fetch(url):
    response = session.get(url, timeout=40)
    response.raise_for_status()
    return response


sources = []
for repo, paths in [
    ('coleygroup/MIST', ['README.md', 'docs/data.md', 'docs/glacier.md']),
    ('coleygroup/ms-pred', ['README.md']),
    ('pluskal-lab/DreaMS', ['README.md']),
]:
    commit = fetch(f'https://api.github.com/repos/{repo}/commits/main').json()['sha']
    for path in paths:
        url = f'https://raw.githubusercontent.com/{repo}/{commit}/{path}'
        response = fetch(url)
        sources.append({'repo': repo, 'commit': commit, 'path': path, 'url': url,
                        'bytes': len(response.content), 'sha256': hashlib.sha256(response.content).hexdigest()})
for identifier in ('2601.17204', '2603.10950', '2604.16648', '2602.07709'):
    url = f'https://arxiv.org/abs/{identifier}'
    response = fetch(url)
    sources.append({'url': url, 'arxiv_id': identifier,
                    'withdrawn_banner_present': 'This paper has been withdrawn' in response.text,
                    'sha256': hashlib.sha256(response.content).hexdigest()})
model = fetch('https://huggingface.co/api/models/roman-bushuiev/DreaMS?blobs=true').json()
sources.append({'url': 'https://huggingface.co/roman-bushuiev/DreaMS', 'revision': model['sha'],
                'checkpoint_files': [{'path': f['rfilename'], 'size': f.get('size'),
                                      'sha256': f.get('lfs', {}).get('sha256')}
                                     for f in model['siblings'] if f['rfilename'].endswith(('.pt', '.ckpt'))]})
report = {'captured_utc': datetime.now(timezone.utc).isoformat(), 'sources': sources,
          'downloads': 'Primary-source text and metadata only; no weights, spectra or datasets downloaded.'}
(OUT/'primary_sources.json').write_text(json.dumps(report, indent=2))
print(json.dumps({'path': str(OUT/'primary_sources.json'), 'source_count': len(sources)}))
