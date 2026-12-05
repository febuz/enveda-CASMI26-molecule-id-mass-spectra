"""Read-only catalogue of public winning writeups/notebook sources; never execute them.

Full public prose and notebook source are held in /tmp for manual inspection only.
The repository records hashes, source links, API access status and search tags.
Tags are automated leads, not proof that a technique improved a winning model.
"""
from __future__ import annotations
import argparse, collections, concurrent.futures, csv, datetime, hashlib, json, fcntl
import re, threading, time
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi, ApiGetKernelRequest

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'reports/research/top3_solutions_2023_2026'
TEMP = Path('/tmp/casmi26_top3_public_review')
LOCAL = threading.local()
RATE_LOCK=threading.Lock()
NEXT_READ=0.0
READ_INTERVAL=2.5
PATTERNS = {
    'distillation': r'distill|teacher.{0,20}student|soft.?label|noisy.?student',
    'quantization': r'quantiz|\bGPTQ\b|\bAWQ\b|\bINT8\b|\bINT4\b|\bFP8\b|bitsandbytes',
    'precision': r'autocast|\bFP16\b|float16|\bBF16\b|bfloat16|mixed.precision|half\(\)',
    'precomputed_features': r'pre.?comput|cached?.{0,25}(?:embed|feature|template)|offline.{0,20}(?:embed|feature)',
    'disk_compression': r'\bnpz\b|packbits|unpackbits|zstd|snappy|lz4|memmap|mmap_mode|compresslevel|compression=',
    'compiled_inference': r'torch\.compile|TensorRT|OpenVINO|ONNX|torch\.jit|tensorrt_llm',
    'attention_efficiency': r'flash.?attention|scaled_dot_product_attention|\bSDPA\b|xformers|attn_implementation',
    'dynamic_batching': r'dynamic.batch|bucket|pad_to|length.{0,20}sort|sort.{0,20}length|token.budget',
    'adaptive_compute': r'early.stop|time.budget|adaptive|confidence|uncertain|cascade',
    'model_averaging': r'model.soup|weight.averag|averag.{0,15}(?:weight|adapter)|merge.{0,15}(?:LoRA|adapter)',
    'ensemble': r'ensemble|blend|stacking|rank.average',
    'graph_or_retrieval': r'retriev|nearest.neigh|\bFAISS\b|\bHNSW\b|\bAnnoy\b|graph.neural|template.match',
    'validation': r'out.of.fold|\bOOF\b|GroupKFold|StratifiedGroup|leakage|distribution.shift',
    'parallel_or_vectorized': r'vectoriz|multiprocess|ThreadPool|ProcessPool|joblib|torch\.cdist|numba|einsum',
}

def api():
    if not hasattr(LOCAL, 'api'):
        LOCAL.api = KaggleApi(); LOCAL.api.authenticate()
    return LOCAL.api

def retry_read(fn):
    global NEXT_READ
    for attempt in range(4):
        try:
            # Leave API headroom for the production model campaign controller.
            with RATE_LOCK:
                delay=max(0,NEXT_READ-time.monotonic())
                if delay:time.sleep(delay)
                NEXT_READ=time.monotonic()+READ_INTERVAL
            return fn()
        except Exception as e:
            status = getattr(getattr(e, 'response', None), 'status_code', None)
            if status in (400,401,403,404): raise
            if attempt == 3: raise
            pause=max(float(getattr(getattr(e,'response',None),'headers',{}).get('Retry-After',0) or 0),30) if status==429 else 2**attempt
            time.sleep(min(pause,60))

def scan(text):
    return {name: len(re.findall(pattern, text, re.I)) for name,pattern in PATTERNS.items()
            if re.search(pattern, text, re.I)}

def bodytext(obj):
    v=getattr(obj, 'content', '')
    return v if isinstance(v,str) else json.dumps(v,ensure_ascii=False)

def writeup(row):
    result={k:row[k] for k in ('CompetitionId','Slug','Title','FinalRank','TeamId','TeamName','TopicId','source_url')}
    try:
        topic,_,_=retry_read(lambda: api().forums_topic_show(int(row['TopicId']),page_size=1))
        content=bodytext(topic)
        if not content.strip(): raise ValueError('empty public writeup content')
        (TEMP/'writeups').mkdir(parents=True,exist_ok=True)
        (TEMP/'writeups'/(row['TopicId']+'.txt')).write_text(content)
        links=sorted(set(re.findall(r'https?://[^\s<>\)\]\"\\]+',content)))
        result.update(status='public_body_scanned',title=topic.title,author=topic.author_name,
                      post_date=str(topic.post_date),sha256=hashlib.sha256(content.encode()).hexdigest(),
                      body_characters=len(content),tags=scan(content),links=links,
                      interpretation='Automated keyword scan. Detailed review status is separate.')
    except Exception as e:
        result.update(status='unavailable',error_type=type(e).__name__,error=str(e).split('?')[0][:250])
    return result

def notebook(row):
    result=dict(row)
    try:
        request=ApiGetKernelRequest();request.user_name=row['owner'];request.kernel_slug=row['slug']
        if row.get('version_number'): request.version_label='v'+str(row['version_number'])
        def read():
            with api().build_kaggle_client() as c:return c.kernels.kernels_api_client.get_kernel(request)
        response=retry_read(read);blob=response.blob;source=blob.source
        if blob.kernel_type.lower()=='notebook':
            obj=json.loads(source)
            parts=[''.join(c.get('source',[])) if isinstance(c.get('source',[]),list) else c.get('source','') for c in obj.get('cells',[]) if c.get('cell_type') in ('code','markdown')]
            text='\n\n'.join(parts)
        else: text=source
        if not text.strip():raise ValueError('empty source')
        p=TEMP/'notebooks';p.mkdir(parents=True,exist_ok=True)
        filename=str(row['kernel_version_id'])+'.txt';(p/filename).write_text(text)
        meta=response.metadata
        result.update(status='public_source_scanned',source_sha256=hashlib.sha256(source.encode()).hexdigest(),
                      code_markdown_sha256=hashlib.sha256(text.encode()).hexdigest(),source_bytes=len(source.encode()),
                      code_markdown_characters=len(text),tags=scan(text),api_ref=meta.ref,
                      api_current_version_number=meta.current_version_number,
                      requested_version_label=request.version_label,
                      source_scope='historical_version_requested' if row.get('version_number') else 'current_public_source_only',
                      interpretation='Source inspection only, not executed. Tags need contextual review.')
    except Exception as e:
        result.update(status='unavailable',error_type=type(e).__name__,error=str(e).split('?')[0][:250])
    return result

def run(items,fn,path,workers=2):
    done={}
    if path.exists():
        for row in json.loads(path.read_text()):
            if row['status']=='unavailable' and '429 ' in row.get('error',''):continue
            done[row['TopicId'] if fn==writeup else row['review_id']]=row
    todo=[r for r in items if (r['TopicId'] if fn==writeup else r['review_id']) not in done]
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for item in pool.map(fn,todo):
            done[item['TopicId'] if fn==writeup else item['review_id']]=item
            path.write_text(json.dumps(list(done.values()),indent=2,ensure_ascii=False))
            if len(done)%20==0:print(json.dumps({'stage':fn.__name__,'reviewed':len(done),'total':len(items)}),flush=True)
    return list(done.values())

def main():
    global READ_INTERVAL
    p=argparse.ArgumentParser();p.add_argument('--inventory',type=Path,required=True);p.add_argument('--mode',choices=['writeups','notebooks','all'],default='all');p.add_argument('--notebook-scope',choices=['exact','all'],default='exact');a=p.parse_args()
    OUT.mkdir(parents=True,exist_ok=True);TEMP.mkdir(exist_ok=True)
    if a.mode in ('writeups','all'):
        READ_INTERVAL=2.5
        rows=list(csv.DictReader((a.inventory/'top3_writeup_candidates.csv').open()))
        results=run(rows,writeup,OUT/'writeup_content_inventory.json')
        print(json.dumps({'writeup_access':dict(collections.Counter(r['status'] for r in results))}),flush=True)
    if a.mode in ('notebooks','all'):
        READ_INTERVAL=1.25
        rows=list(csv.DictReader((a.inventory/'exact_top3_submitted_notebooks.csv').open()));items={}
        for row in rows:
            if not row['exact_submitted_notebook_url']:continue
            assert row['VersionNumber'], 'Need official notebook VersionNumber from remote inventory v3'
            key=row['UserName']+'/'+row['CurrentUrlSlug']+'/v'+row['VersionNumber']
            if key in items:items[key]['top3_teams'].append(row['TeamId']);continue
            items[key]=dict(review_id=key,owner=row['UserName'],slug=row['CurrentUrlSlug'],version_number=row['VersionNumber'],kernel_version_id=row['KernelVersionId'],
                            url=row['exact_submitted_notebook_url'],competition=row['Slug'],competition_title=row['Title'],rank=int(row['FinalRank']),
                            top3_teams=[row['TeamId']],lineage='official_private_final_submission_version')
        # Inspect all linked current public notebooks by top3 authors as a separate, weaker pool.
        rows=list(csv.DictReader((a.inventory/'notebook_review_queue.csv').open())) if a.notebook_scope=='all' else []
        for row in rows:
            key=row['UserName']+'/'+row['CurrentUrlSlug']+'/current'
            if key in items:continue
            items[key]=dict(review_id=key,owner=row['UserName'],slug=row['CurrentUrlSlug'],version_number='',kernel_version_id=row['KernelVersionId'],
                            url=row['notebook_url'],competition=row['Slug'],competition_title=row['Title'],rank=int(row['FinalRank']),
                            top3_teams=[row['TeamId']],lineage='top3_author_only_not_proven_final_solution')
        results=run(list(items.values()),notebook,OUT/'notebook_content_inventory.json')
        print(json.dumps({'notebook_access':dict(collections.Counter(r['status'] for r in results))}),flush=True)
    summary={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Official verified final private ranks 1..3; 2023-11-18 <= metadata DeadlineDate < 2026-11-18',
             'full_public_texts_or_notebook_outputs_committed':False,'models_executed_locally':False,
             'keyword_scan_not_detailed_quality_review':True,'no_guarantee_every_public_solution_has_a_MetaKaggle_link':True}
    for name in ['writeup','notebook']:
        f=OUT/(name+'_content_inventory.json')
        if f.exists():
            rows=json.loads(f.read_text());summary[name]={'total':len(rows),'access':dict(collections.Counter(r['status'] for r in rows)),
                'tag_counts':dict(collections.Counter(t for r in rows for t in r.get('tags',{})))}
    (OUT/'content_review_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':
    with (ROOT/'.top3_source_review.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main()
