"""Remote-only public ICEBERG atlas retrieval, retaining exact bytes and provenance.

No training or scoring. Use an isolated interpreter: python -I -S retrieve.py ...
Owner authorization: ICEBERG PubChem atlas permitted if retrieval code included.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


def atlas_retrieve_file(formula, adduct, output, max_bytes):
    if not re.fullmatch(r'(?:[A-Z][a-z]?[1-9]?[0-9]*)+', formula):
        raise ValueError('Expected an uncharged molecular formula')
    url='https://iceberg-ms.mit.edu/download_mgf?'+urlencode(
        {'formula':formula,'adduct':adduct,'model':'iceberg'})
    destination=output/(formula+'.mgf'); temporary=destination.with_suffix('.partial')
    started=datetime.now(timezone.utc).isoformat(); tick=time.monotonic()
    for attempt in range(3):
        try:
            request=Request(url,headers={'User-Agent':'CASMI26-reproducible-atlas/2026-12-04'})
            with urlopen(request,timeout=90) as response:
                final_url=response.geturl()
                if urlsplit(final_url).hostname!='iceberg-ms.mit.edu':
                    raise ValueError('Unexpected redirect host')
                headers={k:response.headers.get(k) for k in
                         ('Content-Type','Content-Length','ETag','Last-Modified')}
                digest=hashlib.sha256(); size=0
                with temporary.open('wb') as stream:
                    while True:
                        block=response.read(128*1024)
                        if not block: break
                        size+=len(block)
                        if size>max_bytes: raise ValueError('Response exceeds fixed byte budget')
                        digest.update(block); stream.write(block)
            break
        except (HTTPError,URLError,TimeoutError) as error:
            temporary.unlink(missing_ok=True)
            if isinstance(error,HTTPError) and error.code not in (429,500,502,503,504): raise
            if attempt==2: raise
            time.sleep(2**attempt)
    begin=end=peaks=0; active=False; metadata_keys=set(); collision_values=set()
    with temporary.open(encoding='utf-8',errors='strict') as stream:
        for line in stream:
            line=line.strip()
            if line=='BEGIN IONS':
                if active: raise ValueError('Nested spectrum')
                begin+=1; active=True
            elif line=='END IONS':
                if not active: raise ValueError('Unmatched spectrum end')
                end+=1; active=False
            elif active and '=' in line:
                key,value=line.split('=',1); metadata_keys.add(key)
                if 'COLLISION' in key.upper() or key.upper() in ('CE','NCE'):
                    if len(collision_values)<100: collision_values.add(value[:120])
            elif active and line and not line.startswith(('#',';')):
                fields=line.split()
                if len(fields)!=2: raise ValueError('Invalid peak row')
                mz,intensity=map(float,fields)
                if not (0<mz<float('inf') and 0<=intensity<float('inf')):
                    raise ValueError('Invalid peak values')
                peaks+=1
    if not begin or begin!=end or active or not peaks:
        raise ValueError('Expected complete nonempty MGF spectra')
    temporary.replace(destination)
    return {'formula':formula,'adduct':adduct,'requested_model':'iceberg',
            'request_url':url,'resolved_url':final_url,'requested_utc':started,
            'seconds':time.monotonic()-tick,'http_headers':headers,
            'file':destination.name,'bytes':size,'sha256':digest.hexdigest(),
            'spectra':begin,'peaks':peaks,'metadata_keys':sorted(metadata_keys),
            'collision_energy_metadata':sorted(collision_values)}


def atlas_retrieval_main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
    config=json.loads(args.config.read_text())
    assert config['model']=='iceberg' and config['adduct'] in ('[M+H]+','[M-H]-')
    assert len(config['formulas'])<=20 and config['max_bytes_per_file']<=32*1024**2
    report={'status':'RUNNING','scope':'retrieval contract only; no quality result',
            'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'config_sha256':hashlib.sha256(args.config.read_bytes()).hexdigest(),
            'server_checkpoint_hash':None,'server_atlas_snapshot_id':None,
            'reported_atlas_provenance':'Authors describe public ICEBERG atlas as ICEBERG 2.1, NIST23-trained predictions for PubChem structures; not independently checkpoint-verified.',
            'raw_files_location':'private remote notebook outputs only',
            'fresh_labels_opened':False,'official_submission':False,'files':[]}
    try:
        for formula in config['formulas']:
            report['files'].append(atlas_retrieve_file(formula,config['adduct'],args.out,
                                                     config['max_bytes_per_file']))
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=type(error).__name__+': '+str(error))
        raise
    finally:
        report['pandas_imported']='pandas' in sys.modules
        report['finished_utc']=datetime.now(timezone.utc).isoformat()
        (args.out/'retrieval_receipt.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report),flush=True)


if __name__=='__main__': atlas_retrieval_main()
