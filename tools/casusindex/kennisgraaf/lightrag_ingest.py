#!/usr/bin/env python3
"""Load the paper ↔ theory ↔ code graph into a local LightRAG store and query it (Claude, 02-12; issues #27/#15).

The graph is NOT extracted by an LLM: kg_export.py builds entities and relations deterministically from the definition
register, the receipts and the chapters, and this script inserts them with LightRAG's `insert_custom_kg` (lightrag-hku 1.4.x).
Embeddings: offline feature-hashing embedder (deterministic, no network, no model download). Swap in a real embedder by
passing --embed sentence-transformers:<model> when that package is installed; the graph itself does not change.
No LLM is called: queries use mode 'naive' with only_need_context, or a direct graph walk (--neighbours).

Usage:
  python3 lightrag_ingest.py --rebuild                      # (re)create metadata/kg/lightrag_store from lightrag_custom_kg.json
  python3 lightrag_ingest.py --query "R_F end-to-end"       # vector context over chapter sections
  python3 lightrag_ingest.py --neighbours R_F               # graph neighbours of an entity (chapters, code, theory, versions)"""
from __future__ import annotations
import argparse, asyncio, hashlib, json, re, shutil
from pathlib import Path
import numpy as np

PAPER = Path.home()/'Kaggle/CASMI/graaf/docs/monografie_20261119'; KG = Path(__file__).resolve().parent; STORE = KG/'lightrag_store'; DIM = 512  # #129


def hash_embed_sync(texts):
    out = np.zeros((len(texts), DIM), dtype=np.float32)
    for i, t in enumerate(texts):
        for tok in re.findall(r'\w+', t.lower()):
            h = int.from_bytes(hashlib.blake2b(tok.encode(), digest_size=8).digest(), 'little')
            out[i, h % DIM] += 1.0 if (h >> 63) & 1 else -1.0
        n = np.linalg.norm(out[i]); out[i] /= n if n else 1.0
    return out


async def hash_embed(texts, **_):
    return hash_embed_sync(texts)


async def no_llm(*_, **__):
    raise RuntimeError('lightrag_ingest.py runs without an LLM; use --query (naive, context only) or --neighbours')


async def make_rag(embed):
    from lightrag import LightRAG
    from lightrag.utils import EmbeddingFunc
    func, dim = hash_embed, DIM
    if embed and embed.startswith('sentence-transformers:'):
        from sentence_transformers import SentenceTransformer
        m = SentenceTransformer(embed.split(':', 1)[1]); dim = m.get_sentence_embedding_dimension()
        async def func(texts, **_):
            return m.encode(texts, normalize_embeddings=True)
    rag = LightRAG(working_dir=str(STORE), embedding_func=EmbeddingFunc(embedding_dim=dim, max_token_size=8192, func=func), llm_model_func=no_llm)
    await rag.initialize_storages()
    try:
        from lightrag.kg.shared_storage import initialize_pipeline_status
        await initialize_pipeline_status()
    except ImportError:
        pass
    return rag


async def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--rebuild', action='store_true'); ap.add_argument('--query'); ap.add_argument('--neighbours')
    ap.add_argument('--embed', default=None); ap.add_argument('--top', type=int, default=5); a = ap.parse_args()
    if a.rebuild:
        shutil.rmtree(STORE, ignore_errors=True); STORE.mkdir(parents=True)
        rag = await make_rag(a.embed); kg = json.loads((KG/'lightrag_custom_kg.json').read_text())
        await rag.ainsert_custom_kg(kg); await rag.finalize_storages()
        (STORE/'build.json').write_text(json.dumps({'chunks': len(kg['chunks']), 'entities': len(kg['entities']), 'relationships': len(kg['relationships']),
                                                    'embedder': a.embed or f'feature-hash-{DIM}', 'source_sha256': hashlib.sha256((KG/'lightrag_custom_kg.json').read_bytes()).hexdigest()}, indent=1))
        print((STORE/'build.json').read_text())
    if a.neighbours:
        import networkx as nx
        g = nx.read_graphml(next(STORE.glob('graph_chunk_entity_relation.graphml')))
        node = a.neighbours if a.neighbours in g else next((n for n in g if n.lower() == a.neighbours.lower()), None)
        if node is None:
            print(f'{a.neighbours!r} not in graph'); return
        for nb in g.neighbors(node):
            e = g.get_edge_data(node, nb) or {}
            print(f"{e.get('keywords', ''):14} {nb}  — {str(e.get('description', ''))[:140]}")
    if a.query:
        from lightrag import QueryParam
        rag = await make_rag(a.embed)
        ctx = await rag.aquery(a.query, param=QueryParam(mode='naive', only_need_context=True, top_k=a.top, chunk_top_k=a.top, enable_rerank=False))
        print(ctx if isinstance(ctx, str) else json.dumps(ctx, ensure_ascii=False)[:4000])
        await rag.finalize_storages()


if __name__ == '__main__':
    asyncio.run(main())
