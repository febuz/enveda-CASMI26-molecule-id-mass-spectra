"""Small primary-source metadata readback; never downloads MetaCyc.zip."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request
out = Path('/mnt/pmem1/casmi26/research_ext/metacyc_20261202')
rows = []
for url in ['https://api.figshare.com/v2/articles/27317163/versions/1',
            'https://bioinformatics.ai.sri.com/ptools/licensing/all-reg.shtml']:
    request = urllib.request.Request(url, headers={'User-Agent':'CASMI26-source-audit/1.0'})
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read()
        entry = {'url':url,'resolved_url':response.url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    if 'figshare' in url:
        article = json.loads(raw)
        entry.update({'doi':article.get('doi'),'license':article.get('license'),
                      'archive':[f for f in article['files'] if f['name']=='MetaCyc.zip']})
    rows.append(entry)
result={'utc':datetime.now(timezone.utc).isoformat(),'sources':rows,
        'paper_url':'https://link.springer.com/article/10.1186/s12859-025-06358-z',
        'paper_read_scope':'Web text read 2026-12-02; pathway aggregation and reported MCC are not CASMI MRR evidence',
        'rights':'Figshare item metadata does not establish inherited rights. Current SRI limited DB terms restrict redistribution; applicability unresolved. No form accepted.'}
(out/'source_snapshot.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
