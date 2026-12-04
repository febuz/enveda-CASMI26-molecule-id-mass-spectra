"""Read-only Kaggle submission tracking plus exact-version DEV class evidence.

Never infer hidden test classes or fill a new model with a previous model's
measurements. All unavailable class cells stay null with a reason.
"""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import fcntl
import hashlib
import io
import json
import math
import os
from pathlib import Path
import tempfile
import time

CLASSES = ('class1','class2','class3')
COMPETITION = 'enveda-CASMI26-molecule-id-mass-spectra'


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def summarize(cell):
    """Validate disjoint count bins and derive coverage/ranking decomposition."""
    names = ('n','n_in_pool','n_top25','n_top1','pool_limit')
    if any(type(cell.get(k)) is not int for k in names):
        raise ValueError('Measured evidence requires integer denominators and counts')
    n,p,t,o,k = (cell[x] for x in names)
    if not (n>0 and k>=25 and 0<=o<=t<=p<=n):
        raise ValueError('Invalid count ordering')
    m = cell.get('mrr25')
    if type(m) not in (int,float) or not math.isfinite(m):
        raise ValueError('Measured MRR is required and must be finite')
    # Given the top1 count, every other scored truth is between ranks 2 and 25.
    if not (o/n+(t-o)/(25*n)-1e-10 <= m <= o/n+(t-o)/(2*n)+1e-10):
        raise ValueError('MRR inconsistent with rank bins')
    recall = p/n
    return {**cell,'n_absent':n-p,'n_rank26_to_pool':p-t,'n_rank2_to25':t-o,
            'pool_recall':recall,'recall25':t/n,'top1':o/n,
            'conditional_mrr25':m/recall if p else None,
            'retrieval_loss':1-recall,'ranking_loss':recall-m,
            'retrieval_share_of_gap':(1-recall)/(1-m) if m<1 else None,
            'ranking_share_of_gap':(recall-m)/(1-m) if m<1 else None}


def read_official_csv(path):
    return list(csv.DictReader(Path(path).read_text().splitlines()))


def live_official_rows(fetch_page=None):
    # The current API is cursor-based: page_number is ignored by its request.
    if fetch_page is None:
        from kaggle.api.kaggle_api_extended import KaggleApi
        from kagglesdk.competitions.types.competition_api_service import ApiListSubmissionsRequest
        api=KaggleApi();api.authenticate()
        def fetch_page(token):
            request=ApiListSubmissionsRequest()
            request.competition_name=COMPETITION;request.page_size=100;request.page_token=token or ''
            with api.build_kaggle_client() as client:
                response=client.competitions.competition_api_client.list_submissions(request)
                return response.submissions or [], response.next_page_token
    result=[];seen=set();tokens=set();token=None
    for _ in range(1000):
        batch,next_token=fetch_page(token)
        fresh=0
        for item in batch:
            if item is None:continue
            ref=str(getattr(item,'ref',''))
            if ref in seen:continue
            seen.add(ref);fresh+=1
            result.append({'ref':ref,'date':str(getattr(item,'date','')),
                'description':str(getattr(item,'description','')),'status':str(getattr(item,'status','')),
                'publicScore':getattr(item,'public_score',None)})
        if not next_token:return result
        if not fresh or next_token in tokens:raise ValueError('Kaggle cursor repeated; refusing truncated history')
        tokens.add(next_token);token=next_token
    raise ValueError('Kaggle pagination exceeded safety bound')


def atomic_json(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(dir=path.parent,prefix='.class-metrics-')
    try:
        with os.fdopen(fd,'w') as stream:
            json.dump(value,stream,indent=2,allow_nan=False)
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)


def sync(root, official_rows, bindings=None):
    root=Path(root);target=root/'reports/submission_class_metrics';target.mkdir(parents=True,exist_ok=True)
    with (target/'.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        evidence=[];errors=[]
        for path in sorted((target/'evidence').glob('*.json')):
            try:
                item=json.loads(path.read_text())
                if item['scope'] not in ('development_proxy','development_oof','holdout','independent_confirmation'):
                    raise ValueError('Evidence scope is not a labelled evaluation')
                if item.get('sample_execution_only') or not item.get('cohort_sha256'):
                    raise ValueError('Sample execution or missing cohort identity')
                model=item['model']
                if not model.get('kernel') or type(model.get('kernel_version')) is not int or len(model.get('notebook_sha256',''))!=64:
                    raise ValueError('Exact notebook binding missing')
                seen=set()
                for c in item['cells']:
                    if c['cls'] not in CLASSES or not c.get('stratum'):
                        raise ValueError('Class/stratum missing')
                    if (c['cls'],c['stratum']) in seen:raise ValueError('Duplicate class stratum')
                    seen.add((c['cls'],c['stratum']))
                    summarize(c)
                item['_artifact']=str(path.relative_to(root))
                item['_artifact_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
                evidence.append(item)
            except Exception as exc:
                errors.append({'file':str(path.relative_to(root)),'error':str(exc)})
        receipts=list(bindings or [])
        for path in sorted((root/'reports/official_submission').glob('*/v*_request_receipt.json')):
            try:
                receipts.append(json.loads(path.read_text()))
            except Exception as exc:
                errors.append({'file':str(path.relative_to(root)),'error':str(exc)})
        by_ref={}
        for receipt in receipts:
            ref=receipt.get('submission_ref')
            if ref is None:continue
            by_ref.setdefault(str(ref),[]).append(receipt)
        submissions=[];flat=[];refs=set()
        for row in official_rows:
            ref=str(row.get('ref',''))
            if not ref.isdecimal() or ref in refs:raise ValueError('Invalid/duplicated official reference')
            refs.add(ref)
            candidates=by_ref.get(ref,[])
            tuples={(x.get('kernel'),x.get('kernel_version'),x.get('notebook_sha256')) for x in candidates}
            binding=next(iter(tuples)) if len(tuples)==1 else (None,None,None)
            if len(tuples)>1:errors.append({'submission_ref':ref,'error':'Conflicting exact-version receipts; no evidence attached'})
            kernel,version,sha=binding
            score=row.get('publicScore')
            score=float(score) if score not in (None,'') else None
            if score is not None and (not math.isfinite(score) or not 0<=score<=1):raise ValueError('Invalid official score')
            classes={}
            for cls in CLASSES:
                matches=[]
                for item in evidence:
                    m=item['model']
                    if not sha or (m['kernel'],m['kernel_version'],m['notebook_sha256']) != binding:continue
                    for cell in item['cells']:
                        if cell['cls']!=cls:continue
                        matches.append({**summarize(cell),'scope':item['scope'],'cohort_id':item['cohort_id'],
                            'cohort_sha256':item['cohort_sha256'],'artifact':item['_artifact'],
                            'artifact_sha256':item['_artifact_sha256'],'limitations':item.get('limitations',[])})
                classes[cls]={'status':'measured_on_declared_panel' if matches else 'not_measured',
                    'reason':None if matches else 'No labelled evaluation bound to this exact kernel/version/source; hidden test class truth unavailable',
                    'evaluations':matches}
                for ev in matches or [{}]:
                    flat.append({'submission_ref':ref,'kernel':kernel,'kernel_version':version,'notebook_sha256':sha,
                        'official_public_mrr25':score,'cls':cls,'status':classes[cls]['status'],
                        **{k:ev.get(k) for k in ('scope','cohort_id','cohort_sha256','stratum','n','pool_limit','n_absent',
                        'n_rank26_to_pool','n_rank2_to25','n_top1','pool_recall','recall25','top1','mrr25','conditional_mrr25',
                        'retrieval_loss','ranking_loss','retrieval_share_of_gap','ranking_share_of_gap','artifact_sha256')}})
            submissions.append({'submission_ref':ref,'date':row.get('date'),'description':row.get('description'),
                'official_status':row.get('status'),'official_public_mrr25':score,'kernel':kernel,'kernel_version':version,
                'notebook_sha256':sha,'classes':classes})
        result={'schema_version':1,'updated_utc':utc(),'competition':COMPETITION,
            'scope':'Official totals plus separate exact-version labelled-panel diagnostics; no hidden class decomposition',
            'submissions':submissions,'evidence_errors':errors}
        atomic_json(target/'registry.json',result)
        if flat:
            stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(flat[0]),lineterminator='\n');writer.writeheader();writer.writerows(flat)
            # CSV is a view; registry.json is authoritative.
            atomic_json(target/'csv_manifest.json',{'rows':len(flat),'sha256':hashlib.sha256(stream.getvalue().encode()).hexdigest()})
            path=target/'registry.csv';tmp=path.with_suffix('.csv.tmp');tmp.write_text(stream.getvalue());os.replace(tmp,path)
        return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--official-csv',type=Path)
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--bindings',type=Path)
    parser.add_argument('--watch-seconds',type=int,default=0)
    args=parser.parse_args()
    if bool(args.official_csv)==args.live:parser.error('Choose official CSV or live read-only API')
    if args.watch_seconds and args.watch_seconds<60:parser.error('Watch interval must be >=60 seconds')
    process_lock=None
    if args.watch_seconds:
        args.root.mkdir(parents=True,exist_ok=True)
        process_lock=(args.root/'.class_metrics_worker.lock').open('a+')
        fcntl.flock(process_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    while True:
        try:
            rows=live_official_rows() if args.live else read_official_csv(args.official_csv)
            bindings=json.loads(args.bindings.read_text()) if args.bindings else []
            result=sync(args.root,rows,bindings)
            print(json.dumps({'utc':utc(),'submissions':len(result['submissions']),'evidence_errors':len(result['evidence_errors'])}),flush=True)
        except Exception as exc:
            print(json.dumps({'utc':utc(),'error':type(exc).__name__,'message':str(exc)[:300]}),flush=True)
            if not args.watch_seconds:raise
        if not args.watch_seconds:break
        time.sleep(args.watch_seconds)


if __name__=='__main__':main()
