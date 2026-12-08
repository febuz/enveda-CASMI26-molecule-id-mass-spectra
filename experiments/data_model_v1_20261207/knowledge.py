"""Shared node2 LightRAG evidence graph, CPU only, no generative assertions.

Build immutable graph snapshots; publish CURRENT only after success. This
isolates custom-KG partial failures from the previously published graph.
"""
import argparse
import asyncio
import fcntl
import hashlib
import importlib.metadata
import json
import os
import uuid
from pathlib import Path

os.environ['CUDA_VISIBLE_DEVICES']=''
os.environ['USE_TF']='0'
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ.setdefault('OMP_NUM_THREADS','2')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')


def knowledge_digest(path):
    with Path(path).open('rb') as handle:return hashlib.file_digest(handle,'sha256').hexdigest()


def knowledge_atomic(path,value):
    temp=Path(str(path)+'.tmp');temp.write_text(json.dumps(value,indent=2,allow_nan=False));os.replace(temp,path)


async def knowledge_open(storage,model_dir):
    import torch
    from sentence_transformers import SentenceTransformer
    from lightrag import LightRAG
    from lightrag.utils import EmbeddingFunc
    torch.set_num_threads(2)
    model=SentenceTransformer(str(model_dir),device='cpu',local_files_only=True,trust_remote_code=False)
    if model.get_sentence_embedding_dimension()!=384:raise ValueError('Expected cached MiniLM 384-d CPU encoder')
    gate=asyncio.Lock()
    async def embed(texts):
        async with gate:
            return await asyncio.to_thread(model.encode,list(texts),batch_size=16,show_progress_bar=False,
                                           convert_to_numpy=True,normalize_embeddings=True)
    async def no_llm(*args,**kwargs):
        raise RuntimeError('LLM generation/extraction disabled: evidence graph only')
    rag=LightRAG(working_dir=str(storage),workspace='casmi26',
                 embedding_func=EmbeddingFunc(embedding_dim=384,max_token_size=256,func=embed),
                 llm_model_func=no_llm,llm_model_name='disabled-evidence-only')
    await rag.initialize_storages()
    return rag


async def evidence_graph_sync(root,bundle,model_dir):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    model_dir=Path(model_dir)
    model_files={str(p.relative_to(model_dir)):knowledge_digest(p) for p in sorted(model_dir.rglob('*')) if p.is_file()}
    if not any(n.endswith('.safetensors') for n in model_files):raise ValueError('Missing cached CPU model weights')
    payload=json.loads(Path(bundle).read_text());entities=payload['entities'];relationships=payload['relationships']
    names={e['entity_name'] for e in entities}
    if len(names)!=len(entities):raise ValueError('Duplicate graph entity')
    if any(r['src_id'] not in names or r['tgt_id'] not in names or r['src_id']==r['tgt_id'] for r in relationships):
        raise ValueError('Invalid graph relation')
    chunks={c['source_id'] for c in payload['chunks']}
    if any(e.get('source_id') not in chunks for e in entities) or any(r.get('source_id') not in chunks for r in relationships):
        raise ValueError('Unbound graph evidence')
    snapshot={'bundle_sha256':knowledge_digest(bundle),'embedding_files':model_files,
              'lightrag_version':importlib.metadata.version('lightrag-hku'),'knowledge_code_sha256':knowledge_digest(__file__)}
    fingerprint=hashlib.sha256(json.dumps(snapshot,sort_keys=True).encode()).hexdigest()
    with (root/'write.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        current=root/'CURRENT.json'
        if current.exists() and json.loads(current.read_text()).get('fingerprint')==fingerprint:
            print(json.dumps({'unchanged':True,'current':json.loads(current.read_text())}));return
        stage=root/'snapshots'/(fingerprint[:16]+'-'+uuid.uuid4().hex[:8]);stage.mkdir(parents=True)
        (stage/'bundle.json').write_text(json.dumps(payload,indent=2))
        rag=await knowledge_open(stage/'storage',model_dir)
        try:
            await rag.ainsert_custom_kg(payload,full_doc_id='casmi26-'+snapshot['bundle_sha256'])
            checked=0
            for name in sorted(names):
                if await rag.chunk_entity_relation_graph.get_node(name) is None:raise ValueError('Graph node missing: '+name)
                checked+=1
            matches=await rag.entities_vdb.query('CASMI molecule stereochemistry structure source lineage',top_k=5)
            if not matches:raise ValueError('CPU semantic retrieval failed')
        finally:
            await rag.finalize_storages()
        report={'fingerprint':fingerprint,'snapshot':str(stage),'model_dir':str(model_dir),'binding':snapshot,
                'entities':checked,'relationships':len(relationships),'chunks':len(payload['chunks']),
                'embedding_device':'cpu','embedding_dimension':384,'llm_calls':0,
                'scope':'retrieval of source-bound claims and schema; not model predictions or release authority',
                'semantic_probe_matches':len(matches),'passed':True}
        knowledge_atomic(stage/'SUCCESS.json',report)
        knowledge_atomic(current,report)
        print(json.dumps(report,indent=2),flush=True)


async def knowledge_query(root,text,top_k=8):
    current=json.loads((Path(root)/'CURRENT.json').read_text());stage=Path(current['snapshot'])
    if not (stage/'SUCCESS.json').is_file():raise ValueError('Unpublished graph snapshot')
    # Snapshot binding prevents using a different CPU encoder for existing vectors.
    for name,digest in current['binding']['embedding_files'].items():
        if knowledge_digest(Path(current['model_dir'])/name)!=digest:raise ValueError('Embedding model changed')
    rag=await knowledge_open(stage/'storage',current['model_dir'])
    try:
        matches=await rag.entities_vdb.query(text,top_k=top_k)
        results=[]
        for item in matches:
            name=item.get('entity_name')
            node=await rag.chunk_entity_relation_graph.get_node(name)
            value=item.get('distance')
            results.append({'entity_name':name,'retrieval_score':float(value) if value is not None else None,
                            'description':node.get('description') if node else None,
                            'source_ids':node.get('source_id') if node else None,
                            'file_path':node.get('file_path') if node else None})
    finally:await rag.finalize_storages()
    print(json.dumps({'query':text,'fingerprint':current['fingerprint'],'results':results,
                      'query_code_sha256':knowledge_digest(__file__),
                      'llm_calls':0,'scope':'retrieved claims; inspect evidence_level and original artefacts'},indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('sync');s.add_argument('--bundle',required=True);s.add_argument('--model-dir',required=True)
    q=sub.add_parser('query');q.add_argument('--text',required=True);q.add_argument('--top-k',type=int,default=8)
    a=p.parse_args()
    if a.command=='sync':asyncio.run(evidence_graph_sync(a.root,a.bundle,a.model_dir))
    else:asyncio.run(knowledge_query(a.root,a.text,a.top_k))
